import copy
from datetime import datetime, timedelta, timezone
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import yaml


SCRIPT = Path(__file__).resolve().parents[1] / "verify_k8s.py"
SPEC = importlib.util.spec_from_file_location("verify_k8s", SCRIPT)
verify = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(verify)


def object_(kind="Deployment", namespace="alpha", name="web", **kwargs):
    api = "apps/v1" if kind in verify.CONTROLLERS else "v1"
    if kind in {"Job", "CronJob"}:
        api = "batch/v1"
    obj = {"apiVersion": api, "kind": kind,
           "metadata": {"name": name, "namespace": namespace, "generation": 2}}
    obj.update(kwargs)
    return obj


def ready_deployment():
    return object_(
        spec={"replicas": 1, "template": {"metadata": {"labels": {"app": "web"}}}},
        status={"observedGeneration": 2, "replicas": 1, "updatedReplicas": 1,
                "availableReplicas": 1},
    )


def service(namespace="alpha"):
    return object_("Service", namespace, spec={
        "selector": {"app": "web"}, "ports": [{"port": 80}],
    })


def endpoint(**kwargs):
    ep = {"name": "Web", "group": "Apps", "url": "http://web.alpha.svc.cluster.local/health",
          "conditions": ["[CONNECTED] == true", "[STATUS] < 400"]}
    ep.update(kwargs)
    return ep


def sample(success=True, timestamp=None, **kwargs):
    result = {
        "success": success, "hostname": "web.alpha.svc.cluster.local",
        "timestamp": (timestamp or datetime.now(timezone.utc)).isoformat(),
        "conditionResults": [
            {"condition": condition, "success": success}
            for condition in endpoint()["conditions"]
        ],
    }
    result.update(kwargs)
    return {"name": "Web", "group": "Apps", "results": [result]}


class Clock:
    def __init__(self):
        self.value = 0

    def monotonic(self):
        return self.value

    def sleep(self, seconds):
        self.value += seconds


class FakeCluster:
    def __init__(self, states, health=None):
        self.states, self.calls = states, []
        self.health_source, self.health_calls = health, 0

    def get(self, ref, index, full):
        self.calls.append((ref, index, full))
        value = self.states[index]
        if isinstance(value, list):
            return value.pop(0) if len(value) > 1 else value[0]
        return value

    def health(self):
        self.health_calls += 1
        if isinstance(self.health_source, Exception):
            raise self.health_source
        return self.health_source() if callable(self.health_source) else self.health_source


class MapTests(unittest.TestCase):
    def test_exact_service_dns_port_namespace_and_selector_not_display_name(self):
        alpha, beta = ready_deployment(), ready_deployment()
        beta["metadata"]["namespace"] = "beta"
        eps = [
            endpoint(),
            endpoint(name="wrong port", url="http://web.alpha.svc.cluster.local:81"),
            endpoint(name="wrong namespace", url="http://web.beta.svc.cluster.local"),
            endpoint(name="Web on host", url="http://external.example"),
            endpoint(name="DNS", url="10.10.10.35"),
        ]
        result = verify.verification_map([alpha, beta, service()], eps)
        self.assertEqual([c["name"] for c in result["health"]], ["Web"])
        self.assertEqual(result["services"][0]["workloads"], [verify.identity(alpha)])
        self.assertNotIn("url", json.dumps(result))

    def test_disabled_non_get_and_empty_conditions_are_explicit_gaps(self):
        for change in ({"enabled": False}, {"method": "POST"}, {"conditions": []}):
            with self.subTest(change=change):
                result = verify.verification_map([service()], [endpoint(**change)])
                self.assertEqual(result["health"][0]["status"], "skipped")
                self.assertTrue(result["health"][0]["reason"])

    def test_unmonitored_service_remains_gap_when_another_is_monitored(self):
        other = service()
        other["metadata"]["name"] = "unmonitored"
        cluster = FakeCluster({0: "uid", 1: "uid"}, lambda: [sample()])
        report = self.run_verify([service(), other], [endpoint()], cluster)
        self.assertEqual(report["outcome"], "verified-with-gaps")
        self.assertTrue(any(c.get("object") == verify.identity(other) and
                            c["status"] == "skipped" for c in report["checks"]))

    def test_map_never_contains_secret_or_workload_env_values(self):
        secret = object_("Secret", data={"password": "do-not-print"})
        deployment = ready_deployment()
        deployment["spec"]["template"]["spec"] = {
            "containers": [{"env": [{"name": "PASSWORD", "value": "do-not-print"}]}],
        }
        rendered = json.dumps(verify.verification_map([secret, deployment], []))
        self.assertNotIn("do-not-print", rendered)
        self.assertNotIn("PASSWORD", rendered)

    @staticmethod
    def run_verify(objs, endpoints, cluster, action="apply"):
        clock = Clock()
        with patch.object(verify.time, "monotonic", clock.monotonic), \
                patch.object(verify.time, "sleep", clock.sleep):
            return verify.verify(objs, endpoints, action, cluster, 2, 1)


class VerificationTests(unittest.TestCase):
    run_verify = staticmethod(MapTests.run_verify)

    def test_before_during_after_rollout_and_fresh_health(self):
        ready = ready_deployment()
        pending = copy.deepcopy(ready)
        pending["status"]["observedGeneration"] = 1
        cluster = FakeCluster({0: [pending, ready], 1: "uid"}, lambda: [sample()])
        report = self.run_verify([ready, service()], [endpoint()], cluster)
        self.assertEqual(report["outcome"], "verified")
        self.assertEqual(cluster.health_calls, 1)
        self.assertEqual([call[1] for call in cluster.calls], [0, 1, 0, 1])
        self.assertEqual({call[0]["metadata"]["namespace"] for call in cluster.calls}, {"alpha"})
        self.assertTrue(all(c["status"] == "passed" for c in report["checks"]))

    def test_controller_failure_propagates_and_health_is_not_run(self):
        deployment = ready_deployment()
        deployment["status"]["conditions"] = [{
            "type": "Progressing", "status": "False", "reason": "ProgressDeadlineExceeded",
        }]
        cluster = FakeCluster({0: deployment, 1: "uid"}, lambda: [sample()])
        report = self.run_verify([deployment, service()], [endpoint()], cluster)
        self.assertEqual(report["outcome"], "failed")
        self.assertEqual(cluster.health_calls, 0)
        self.assertTrue(any(c["status"] == "not_run" for c in report["checks"]))

    def test_workload_regression_resets_health_freshness_after_recovery(self):
        ready = ready_deployment()
        pending = copy.deepcopy(ready)
        pending["status"]["availableReplicas"] = 0
        clock = Clock()
        base = datetime(2026, 1, 1, tzinfo=timezone.utc)

        class ClockDateTime(datetime):
            @classmethod
            def now(cls, tz=None):
                return base + timedelta(seconds=clock.value)

        samples = iter([
            [sample(False, base)],
            [sample(True, base + timedelta(seconds=1))],
            [sample(True, base + timedelta(seconds=3))],
        ])
        cluster = FakeCluster({0: [ready, pending, ready], 1: "uid"}, lambda: next(samples))
        with patch.object(verify.time, "monotonic", clock.monotonic), \
                patch.object(verify.time, "sleep", clock.sleep), \
                patch.object(verify, "datetime", ClockDateTime):
            report = verify.verify([ready, service()], [endpoint()], "apply", cluster, 4, 1)
        self.assertEqual(report["outcome"], "verified")
        self.assertEqual(cluster.health_calls, 3)
        self.assertEqual(clock.value, 3)

    def test_missing_workload_and_incomplete_rollout_time_out(self):
        pending = ready_deployment()
        pending["status"]["availableReplicas"] = 0
        for live in (None, pending):
            with self.subTest(live=live):
                report = self.run_verify([ready_deployment()], [], FakeCluster({0: live}))
                self.assertEqual(report["outcome"], "failed")
                self.assertTrue(any(c["reason"] == "verification timed out"
                                    for c in report["checks"]))

    def test_unavailable_stale_or_failed_health_cannot_pass(self):
        old = datetime(2020, 1, 1, tzinfo=timezone.utc)
        for health in (
            lambda: [sample(False)],
            lambda: [sample(timestamp=old)],
            [],
            verify.VerificationError("Gatus access denied"),
        ):
            with self.subTest(health=health):
                cluster = FakeCluster({0: "uid"}, health)
                report = self.run_verify([service()], [endpoint()], cluster)
                self.assertEqual(report["outcome"], "failed")
                states = [c["status"] for c in report["checks"] if c["check"] == "health"]
                self.assertTrue(set(states) <= {"failed", "unavailable"})

    def test_resource_only_selection_does_not_claim_readiness(self):
        report = self.run_verify([object_("ConfigMap")], [], FakeCluster({0: "uid"}))
        self.assertEqual(report["outcome"], "verified-with-gaps")
        self.assertEqual([c["check"] for c in report["checks"] if c["status"] == "skipped"],
                         ["workload", "health"])

    def test_delete_waits_for_exact_absence_and_never_uses_health(self):
        cluster = FakeCluster({0: ["uid", None]})
        report = self.run_verify([ready_deployment()], [endpoint()], cluster, "delete")
        self.assertEqual(report["outcome"], "verified")
        self.assertEqual(cluster.health_calls, 0)
        self.assertEqual([c["check"] for c in report["checks"]], ["absence"])
        self.assertFalse(any(call[2] for call in cluster.calls))
        remaining = self.run_verify([service()], [], FakeCluster({0: "uid"}), "delete")
        self.assertEqual(remaining["outcome"], "failed")

    def test_kubernetes_read_errors_are_not_absence(self):
        cluster = FakeCluster({})
        with patch.object(cluster, "get", side_effect=verify.VerificationError("access denied")):
            report = self.run_verify([service()], [], cluster, "delete")
        self.assertEqual(report["outcome"], "failed")
        self.assertEqual(report["checks"][0]["reason"], "access denied")

    def test_custom_kind_named_like_native_workload_has_no_readiness_claim(self):
        custom = ready_deployment()
        custom["apiVersion"] = "example.org/v1"
        cluster = FakeCluster({0: "uid"})
        report = self.run_verify([custom], [], cluster)
        self.assertEqual(report["outcome"], "verified-with-gaps")
        self.assertFalse(cluster.calls[0][2])

    def test_workload_kinds_and_deliberately_unexercised_states(self):
        cases = [
            (ready_deployment(), "passed"),
            (object_("StatefulSet", spec={"replicas": 1}, status={
                "observedGeneration": 2, "readyReplicas": 1, "updatedReplicas": 1,
                "currentRevision": "new", "updateRevision": "new",
            }), "passed"),
            (object_("StatefulSet", status={
                "observedGeneration": 2, "readyReplicas": 1, "updatedReplicas": 1,
                "currentRevision": "old", "updateRevision": "new",
            }), "waiting"),
            (object_("DaemonSet", status={
                "observedGeneration": 2, "desiredNumberScheduled": 2, "numberReady": 2,
                "numberAvailable": 2, "updatedNumberScheduled": 2,
            }), "passed"),
            (object_("DaemonSet", status={
                "observedGeneration": 2, "desiredNumberScheduled": 2, "numberReady": 1,
                "numberAvailable": 1, "updatedNumberScheduled": 2,
            }), "waiting"),
            (object_("Job", status={"conditions": [{"type": "Complete", "status": "True"}]}), "passed"),
            (object_("Job", status={"conditions": [{"type": "Failed", "status": "True"}]}), "failed"),
            (object_("Job"), "waiting"),
            (object_("Job", spec={"suspend": True}), "skipped"),
            (object_("CronJob"), "skipped"),
            (object_("Deployment", spec={"replicas": 0}, status={"observedGeneration": 2}), "skipped"),
            (object_("DaemonSet", status={"observedGeneration": 2}), "skipped"),
            (object_("Pod", status={"phase": "Failed"}), "failed"),
            (object_("Pod", status={"conditions": [{"type": "Ready", "status": "True"}]}), "passed"),
        ]
        for obj, expected in cases:
            with self.subTest(kind=obj["kind"], status=obj.get("status")):
                self.assertEqual(verify.workload_state(obj)[0], expected)
        for kind in ("StatefulSet", "DaemonSet"):
            obj = object_(kind, spec={"updateStrategy": {"type": "OnDelete"}},
                          status={"observedGeneration": 2, "desiredNumberScheduled": 1})
            self.assertEqual(verify.workload_state(obj)[0], "waiting")
            obj["status"].update(readyReplicas=1, numberReady=1, numberAvailable=1)
            self.assertEqual(verify.workload_state(obj)[0], "skipped")
        terminating = ready_deployment()
        terminating["metadata"]["deletionTimestamp"] = "2026-01-01T00:00:00Z"
        self.assertEqual(verify.workload_state(terminating)[0], "waiting")

    def test_latest_sample_conditions_host_timestamp_and_ambiguity(self):
        now = datetime.now(timezone.utc)
        before = now - timedelta(seconds=10)
        check = verify.verification_map([service()], [endpoint()])["health"][0]
        latest = sample(False, now - timedelta(seconds=1))
        latest["results"].append(sample(True, before)["results"][0])
        cases = [
            ([sample(True, now)], "passed"),
            ([latest], "failed"),
            ([sample(True, now + timedelta(seconds=30))], "unavailable"),
            ([sample(True, before - timedelta(seconds=1))], "unavailable"),
            ([sample(True, hostname="other.alpha.svc.cluster.local")], "unavailable"),
            ([sample(True, conditionResults=[])], "unavailable"),
            ([sample(True), sample(True)], "unavailable"),
            ([{"name": "Web", "group": "Apps", "results": [{"timestamp": "invalid"}]}], "unavailable"),
        ]
        for statuses, expected in cases:
            with self.subTest(statuses=statuses):
                self.assertEqual(
                    verify.health_state(check, endpoint(), statuses, before, now)[0], expected
                )


class InputAndCommandTests(unittest.TestCase):
    def test_selection_rejects_traversal_injection_and_symlink_escape(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            nested = root / "kubernetes/group/web"
            nested.mkdir(parents=True)
            (nested / "kustomization.yml").write_text("resources: []")
            self.assertEqual(verify.selection("group/web", root), nested.resolve())
            (root / "kubernetes/outside").symlink_to(root)
            for resource in ("../group", "/tmp/web", "web;echo hi", "$(touch bad)", "group//web",
                             "group/../group/web", "outside"):
                with self.subTest(resource=resource):
                    with self.assertRaises(verify.VerificationError):
                        verify.selection(resource, root)

    def test_empty_duplicate_list_and_malformed_manifests_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.yaml"
            for contents in ("", "---\n", "- not-an-object", "kind: [invalid", "{}",
                             yaml.safe_dump(object_()) + "---\n" + yaml.safe_dump(object_()),
                             yaml.safe_dump(object_("List", items=[]))):
                with self.subTest(contents=contents):
                    path.write_text(contents)
                    with self.assertRaises(verify.VerificationError):
                        verify.objects(path)

    def test_kubectl_reads_exact_reference_without_dumping_secret_data(self):
        with tempfile.TemporaryDirectory() as directory:
            cluster = verify.Cluster(directory, verify.time.monotonic() + 10)
            with patch.object(verify, "command", return_value="uid") as run:
                cluster.get(verify.identity(object_("Secret", "beta")), 0, False)
                args = run.call_args.args[0]
                ref = json.loads(Path(args[args.index("-f") + 1]).read_text())
                self.assertEqual(ref["metadata"]["namespace"], "beta")
                self.assertIn("jsonpath={.metadata.uid}", args)
                self.assertNotIn("--all-namespaces", args)
            with patch.object(verify, "command", return_value="[]") as run:
                cluster.health()
                args = run.call_args.args[0]
                self.assertEqual(args[2:4], ["get", "--raw"])
                self.assertIn("/services/http:gatus:8080/proxy/api/v1/endpoints/statuses", args[-1])

    def test_command_failure_and_timeout_withhold_sensitive_output(self):
        for result in (
            subprocess.CompletedProcess(["kubectl"], 1, "secret-body", "secret-error"),
            subprocess.TimeoutExpired(["kubectl"], 1, output="secret-body"),
        ):
            with self.subTest(result=result):
                with patch.object(verify.subprocess, "run") as run:
                    if isinstance(result, Exception):
                        run.side_effect = result
                    else:
                        run.return_value = result
                    with self.assertRaises(verify.VerificationError) as error:
                        verify.command(["kubectl"], 1)
                    self.assertNotIn("secret", str(error.exception))

    def test_cli_fails_on_empty_input_and_invalid_timeout(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty.yaml"
            path.write_text("")
            for extra in ([], ["--timeout", "0"]):
                completed = subprocess.run(
                    [sys.executable, str(SCRIPT), "verify", "--manifest", str(path),
                     "--action", "apply", *extra], capture_output=True, text=True, check=False,
                )
                self.assertNotEqual(completed.returncode, 0)

    def test_cli_report_and_exit_code_reflect_verification_failure(self):
        healthy = ready_deployment()
        failed = copy.deepcopy(healthy)
        failed["status"]["conditions"] = [{
            "type": "Progressing", "status": "False", "reason": "ProgressDeadlineExceeded",
        }]
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "manifest.yaml"
            endpoints = Path(directory) / "endpoints.yaml"
            manifest.write_text(yaml.safe_dump(healthy))
            endpoints.write_text("endpoints: []\n")
            for live, expected in ((healthy, 0), (failed, 1)):
                output = io.StringIO()
                args = ["verify_k8s.py", "verify", "--action", "apply",
                        "--manifest", str(manifest), "--endpoints", str(endpoints)]
                with patch.object(verify.sys, "argv", args), \
                        patch.object(verify, "Cluster", return_value=FakeCluster({0: live})), \
                        redirect_stdout(output):
                    code = verify.main()
                self.assertEqual(code, expected)
                self.assertEqual(json.loads(output.getvalue())["outcome"] == "failed", bool(expected))

    @unittest.skipUnless(shutil.which("kubectl") and shutil.which("helm"), "kubectl/helm unavailable")
    def test_real_render_includes_nested_helm_and_transformed_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            child = root / "child"
            chart = child / "charts/example"
            (chart / "templates").mkdir(parents=True)
            (root / "kustomization.yaml").write_text(
                "namespace: alpha\nnamePrefix: verified-\nresources:\n  - child\n"
            )
            (child / "kustomization.yaml").write_text(
                "helmCharts:\n  - name: example\n    namespace: alpha\n    releaseName: demo\n"
            )
            (chart / "Chart.yaml").write_text("apiVersion: v2\nname: example\nversion: 0.1.0\n")
            (chart / "values.yaml").write_text("{}\n")
            (chart / "templates/service.yaml").write_text(
                "apiVersion: v1\nkind: Service\nmetadata:\n  name: '{{ .Release.Name }}'\n"
                "  namespace: '{{ .Release.Namespace }}'\n"
                "spec:\n  ports:\n    - port: 80\n"
            )
            output = root / "rendered.yaml"
            with patch.object(verify, "selection", return_value=root):
                verify.render("fixture", output)
            objs = verify.objects(output)
            self.assertEqual(objs[0]["metadata"], {"name": "verified-demo", "namespace": "alpha"})
            self.assertEqual(output.stat().st_mode & 0o777, 0o600)

    def test_pr_tests_cannot_enter_credentialed_deploy_job(self):
        workflow = SCRIPT.parents[1] / "workflows/deploy-k8s-resource.yaml"
        config = yaml.load(workflow.read_text(), Loader=yaml.BaseLoader)
        self.assertIn("pull_request", config["on"])
        deploy = config["jobs"]["deploy"]
        self.assertEqual(deploy["if"], "github.event_name == 'workflow_dispatch'")
        self.assertEqual(deploy["needs"], "verification-tests")
        for step in deploy["steps"]:
            self.assertNotIn("${{ inputs.", step.get("run", ""))
        tests = json.dumps(config["jobs"]["verification-tests"])
        self.assertNotIn("secrets.", tests)


if __name__ == "__main__":
    unittest.main()
