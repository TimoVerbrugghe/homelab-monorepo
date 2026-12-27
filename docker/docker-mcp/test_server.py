import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from docker_mcp.exceptions import ToolInputError
from starlette.testclient import TestClient

spec = importlib.util.spec_from_file_location("homelab_server", "/opt/homelab-docker-mcp/server.py")
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)


class RecreateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(server, "startup_preflight"), patch.object(server.mcp, "run") as run:
            server.main()
        assert run.call_args.kwargs["stateless_http"] is True
        assert run.call_args.kwargs["host"] == "127.0.0.1"

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project = self.root / "project"
        self.project.mkdir()
        self.file = self.project / "compose.yaml"
        self.file.write_text("services: {}\n")
        labels = {
            "com.docker.compose.project": "example",
            "com.docker.compose.project.working_dir": str(self.project),
            "com.docker.compose.project.config_files": str(self.file),
        }
        self.client = SimpleNamespace(
            containers=SimpleNamespace(list=lambda **kwargs: [SimpleNamespace(labels=labels)]),
            networks=SimpleNamespace(list=lambda **kwargs: []),
            volumes=SimpleNamespace(list=lambda **kwargs: []),
        )
        self.environment = patch.dict(os.environ, {"COMPOSE_PROJECT_ROOT": str(self.root)})
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def call(self, **kwargs):
        args = {"project_name": "example", "project_dir": str(self.project), "files": ["compose.yaml"]}
        args.update(kwargs)
        return server.compose_recreate(**args)

    def test_scoped_recreation_and_cli_failure_are_returned(self):
        result = SimpleNamespace(to_dict=lambda: {"returncode": 7, "stdout": "", "stderr": "failed", "truncated": False})
        with patch.object(server, "_get_client", return_value=self.client), patch.object(
            server, "_run_compose", return_value=result
        ) as run:
            self.assertEqual(self.call(services=["web"])["returncode"], 7)
        args = run.call_args.args[0]
        self.assertEqual(args, [
            "-f", str(self.file), "--project-name", "example",
            "--project-directory", str(self.project), "up", "-d", "--force-recreate", "web",
        ])
        self.assertEqual(run.call_args.kwargs["cwd"], str(self.project))
        self.assertNotIn("--renew-anon-volumes", args)
        self.assertNotIn("--remove-orphans", args)

    def test_invalid_inputs_and_unmanaged_project_are_rejected(self):
        bad_inputs = [
            {"project_name": "-other"},
            {"project_dir": "/"},
            {"files": []},
            {"files": ["../outside.yaml"]},
            {"files": ["https://user:pass@github.com/org/repo.git#main:compose.yaml"]},
            {"files": ["https://github.com/org/repo.git#main:compose.yaml"]},
        ]
        with patch.object(server, "_get_client", return_value=self.client):
            for args in bad_inputs:
                with self.subTest(args=args), self.assertRaises((ToolInputError, FileNotFoundError)):
                    self.call(**args)
            self.client.containers.list = lambda **kwargs: [SimpleNamespace(labels={})]
            with self.assertRaises(ToolInputError):
                self.call()
            self.client.containers.list = lambda **kwargs: []
            with self.assertRaises(ToolInputError):
                self.call()

    def test_tool_schema_and_destructive_annotation(self):
        registered = server.mcp._tool_manager.get_tool("compose_recreate")
        self.assertEqual(set(registered.parameters["required"]), {"project_name", "project_dir", "files"})
        self.assertTrue(registered.annotations.destructive_hint)
        self.assertFalse(registered.annotations.idempotent_hint)
        git = server.mcp._tool_manager.get_tool("compose_git_create")
        self.assertEqual(set(git.parameters["required"]), {"project_name", "repo_url", "ref", "compose_file"})

    def test_git_create_records_source_and_never_overwrites(self):
        self.client.containers.list = lambda **kwargs: []
        result = {"returncode": 0, "stdout": "", "stderr": "", "truncated": False}

        def fake_git(*args, cwd=None):
            if args[0] == "clone":
                checkout = Path(args[-1])
                checkout.mkdir()
                (checkout / "compose.yaml").write_text("services: {}\n")
                return ""
            return "abc123"

        with patch.object(server, "_get_client", return_value=self.client), patch.object(
            server, "_git", side_effect=fake_git
        ), patch.object(server, "_run_compose", return_value=SimpleNamespace(to_dict=lambda: result)) as run:
            args = ("newproject", "https://github.com/org/repo.git", "main", "compose.yaml")
            created = server.compose_git_create(*args)
            self.assertEqual(created["returncode"], 0)
            self.assertEqual(created["source"]["project_dir"], str(self.root / "newproject" / "checkout"))
            self.assertEqual(created["source"]["files"], ["compose.yaml"])
            source = json.loads((self.root / "newproject" / "source.json").read_text())
            self.assertEqual((source["state"], source["commit"]), ("active", "abc123"))
            self.assertEqual(run.call_args.args[0][-2:], ["up", "-d"])
            with self.assertRaises(ToolInputError):
                server.compose_git_create(*args)

    def test_git_failure_keeps_pending_and_locked_projects_refuse(self):
        self.client.containers.list = lambda **kwargs: []
        args = ("newproject", "https://github.com/org/repo.git", "main", "compose.yaml")
        with patch.object(server, "_get_client", return_value=self.client), patch.object(
            server, "_git", side_effect=ToolInputError("clone failed")
        ):
            with self.assertRaises(ToolInputError):
                server.compose_git_create(*args)
            self.assertEqual(json.loads((self.root / "newproject" / "source.json").read_text())["state"], "pending")
            with self.assertRaises(ToolInputError):
                server.compose_git_create(*args)
        with server._lock(self.root, "locked"):
            with self.assertRaises(ToolInputError):
                with server._lock(self.root, "locked"):
                    pass

    def test_git_create_rejects_bad_source_or_existing_project(self):
        self.client.containers.list = lambda **kwargs: [object()]
        with patch.object(server, "_get_client", return_value=self.client):
            for url, ref, file in [
                ("https://user:pass@github.com/org/repo.git", "main", "compose.yaml"),
                ("https://github.com/org/repo.git", "main#bad", "compose.yaml"),
                ("https://github.com/org/repo.git", "main", "../compose.yaml"),
                ("https://github.com/org/repo.git", "main", "compose.yaml"),
            ]:
                with self.subTest(url=url, ref=ref, file=file), self.assertRaises(ToolInputError):
                    server.compose_git_create("newproject", url, ref, file)
        self.assertFalse((self.root / "newproject").exists())
        self.client.containers.list = lambda **kwargs: []
        self.client.volumes.list = lambda **kwargs: [object()]
        with patch.object(server, "_get_client", return_value=self.client), self.assertRaises(ToolInputError):
            server.compose_git_create("newproject", "https://github.com/org/repo.git", "main", "compose.yaml")

    def test_managed_recreate_checks_commit_and_preserves_pending_on_failure(self):
        project = self.root / "managed"
        checkout = project / "checkout"
        checkout.mkdir(parents=True)
        source = checkout / "compose.yaml"
        source.write_text("services: {}\n")
        record = project / "source.json"
        record.write_text(json.dumps({
            "version": 1, "project_name": "managed", "compose_file": "compose.yaml",
            "state": "active", "commit": "abc123",
        }))
        labels = {
            "com.docker.compose.project": "managed",
            "com.docker.compose.project.working_dir": str(checkout),
            "com.docker.compose.project.config_files": str(source),
        }
        self.client.containers.list = lambda **kwargs: [SimpleNamespace(labels=labels)]
        result = SimpleNamespace(to_dict=lambda: {"returncode": 1, "stdout": "", "stderr": "failure", "truncated": False})
        args = ("managed", str(checkout), ["compose.yaml"])
        with patch.object(server, "_get_client", return_value=self.client), patch.object(
            server, "_git", side_effect=["abc123", ""]
        ), patch.object(server, "_run_compose", return_value=result):
            self.assertEqual(server.compose_recreate(*args)["returncode"], 1)
            self.assertEqual(json.loads(record.read_text())["state"], "pending")
            with self.assertRaises(ToolInputError):
                server.compose_recreate(*args)

    def test_native_stateless_http_contract(self):
        app = server.mcp.streamable_http_app(stateless_http=True, json_response=True)
        headers = {"Accept": "application/json, text/event-stream", "Host": "127.0.0.1:8000"}
        with TestClient(app) as client:
            def request(method, params=None):
                return client.post(
                    "/mcp",
                    headers=headers,
                    json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
                ).json()

            init = request("initialize", {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "contract-test", "version": "1"},
            })
            self.assertEqual(init["result"]["serverInfo"]["version"], "homelab-docker-mcp/1")
            listing = request("tools/list")
            found = next(tool for tool in listing["result"]["tools"] if tool["name"] == "compose_recreate")
            self.assertTrue(found["annotations"]["destructiveHint"])
            self.assertFalse(found["annotations"]["idempotentHint"])
            git_tool = next(tool for tool in listing["result"]["tools"] if tool["name"] == "compose_git_create")
            self.assertFalse(git_tool["annotations"]["readOnlyHint"])
            self.assertFalse(git_tool["annotations"]["idempotentHint"])
            error = request("tools/call", {
                "name": "compose_recreate",
                "arguments": {"project_name": "-invalid", "project_dir": "/", "files": ["x"]},
            })
            self.assertTrue(error["result"]["isError"])
            result = {"returncode": 0, "stdout": "", "stderr": "started", "truncated": False}
            with patch.object(server, "_get_client", return_value=self.client), patch.object(
                server, "_run_compose", return_value=SimpleNamespace(to_dict=lambda: result)
            ):
                success = request("tools/call", {
                    "name": "compose_recreate",
                    "arguments": {
                        "project_name": "example",
                        "project_dir": str(self.project),
                        "files": ["compose.yaml"],
                    },
                })
            self.assertFalse(success["result"].get("isError", False))
            self.assertEqual(json.loads(success["result"]["content"][0]["text"]), result)
            self.client.containers.list = lambda **kwargs: []

            def fake_git(*args, cwd=None):
                if args[0] == "clone":
                    checkout = Path(args[-1])
                    checkout.mkdir()
                    (checkout / "compose.yaml").write_text("services: {}\n")
                    return ""
                return "abc123"

            with patch.object(server, "_get_client", return_value=self.client), patch.object(
                server, "_git", side_effect=fake_git
            ), patch.object(server, "_run_compose", return_value=SimpleNamespace(to_dict=lambda: result)):
                created = request("tools/call", {
                    "name": "compose_git_create",
                    "arguments": {
                        "project_name": "gitproject",
                        "repo_url": "https://github.com/org/repo.git",
                        "ref": "main",
                        "compose_file": "compose.yaml",
                    },
                })
            payload = json.loads(created["result"]["content"][0]["text"])
            self.assertEqual(payload["returncode"], 0)
            self.assertEqual(payload["source"]["state"], "active")
            self.assertEqual(payload["source"]["files"], ["compose.yaml"])


if __name__ == "__main__":
    unittest.main()
