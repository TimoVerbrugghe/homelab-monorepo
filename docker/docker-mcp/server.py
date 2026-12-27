"""Host-local L337 MCP extension, contract homelab-docker-mcp/1."""

import contextlib
import fcntl
import json
import os
import re
import subprocess
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

import uvicorn
from docker_mcp.exceptions import ToolInputError
from docker_mcp.server import TOOL_CATEGORIES, ToolCategory, finalize_instructions, mcp, tool
from docker_mcp.tools._cli import safe_positional
from docker_mcp.tools.compose import _global_args, _run_compose
from docker_mcp.tools.system import _get_client, startup_preflight

_NAME = re.compile(r"[a-z0-9][a-z0-9_-]*\Z")
_REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]*\Z")
_GIT_PATH = re.compile(r"/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\.git\Z")


def _root() -> Path:
    root = os.environ.get("COMPOSE_PROJECT_ROOT")
    if not root or not Path(root).is_absolute():
        raise ToolInputError("COMPOSE_PROJECT_ROOT must be an absolute path")
    path = Path(root).resolve(strict=True)
    if not path.is_dir() or path.stat().st_mode & 0o077 or path.stat().st_uid != os.geteuid():
        raise ToolInputError("COMPOSE_PROJECT_ROOT must be private and owned by the server user")
    return path


@contextlib.contextmanager
def _lock(root: Path, name: str):
    locks = root / ".locks"
    locks.mkdir(mode=0o700, exist_ok=True)
    if locks.is_symlink() or not locks.is_dir():
        raise ToolInputError("Invalid lock directory")
    fd = os.open(locks / f"{name}.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ToolInputError("Another operation is in progress for this project") from exc
        yield
    finally:
        os.close(fd)


def _git(*args: str, cwd: Path | None = None) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=cwd,
        env={
            "PATH": os.defpath,
            "HOME": "/tmp",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_TERMINAL_PROMPT": "0",
        },
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    if result.returncode:
        raise ToolInputError(f"Git failed ({result.returncode}): {result.stderr[:4096]}")
    return result.stdout.strip()


def _fsync_directory(path: Path) -> None:
    directory = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def _record(path: Path, data: dict) -> None:
    tmp = path.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as stream:
        json.dump(data, stream, sort_keys=True)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, path)
    _fsync_directory(path.parent)


def _validate_source(repo_url: str, ref: str, compose_file: str) -> None:
    _file(f"{repo_url}#{ref}:{compose_file}", Path("/"))


def _project_exists(project_name: str) -> bool:
    client = _get_client()
    filters = {"label": f"com.docker.compose.project={project_name}"}
    return bool(
        client.containers.list(all=True, filters=filters)
        or client.networks.list(filters=filters)
        or client.volumes.list(filters=filters)
    )


def _file(value: str, project_dir: Path) -> str:
    if value.startswith("https://"):
        url = urlsplit(value)
        if (
            url.hostname != "github.com"
            or url.netloc != "github.com"
            or url.query
            or not _GIT_PATH.fullmatch(url.path)
            or any(part in (".", "..") for part in url.path.split("/")[1:])
            or url.fragment.count(":") != 1
        ):
            raise ToolInputError("Git source must be an uncredentialed GitHub HTTPS URL with ref and path")
        ref, path = url.fragment.split(":")
        parts = PurePosixPath(path).parts
        if (
            not _REF.fullmatch(ref)
            or ref.startswith("refs/")
            or ".." in ref
            or "//" in ref
            or ref.endswith(("/", ".", ".lock"))
            or not path
            or path.startswith("/")
            or path.startswith("-")
            or any(part in ("", ".", "..") for part in path.split("/"))
            or any(not re.fullmatch(r"[A-Za-z0-9_.-]+", part) for part in parts)
        ):
            raise ToolInputError("Invalid Git ref or compose file path")
        return value

    path = Path(value)
    if path.is_absolute() or not value or value.startswith("-"):
        raise ToolInputError("Compose files must be relative to project_dir")
    resolved = (project_dir / path).resolve(strict=True)
    if not resolved.is_relative_to(project_dir) or not resolved.is_file():
        raise ToolInputError("Compose file must exist inside project_dir")
    return str(resolved)


def compose_git_create(
    project_name: str,
    repo_url: str,
    ref: str,
    compose_file: str,
) -> dict:
    """Create a new managed project from a public GitHub repository.

    Never retries an incomplete operation; pending projects require manual
    reconciliation. The Git repository and Compose file are privileged input.
    """
    if not _NAME.fullmatch(project_name):
        raise ToolInputError("Invalid Compose project name")
    _validate_source(repo_url, ref, compose_file)
    root = _root()
    project = root / project_name
    with _lock(root, project_name):
        if project.exists() or project.is_symlink():
            raise ToolInputError("Project directory already exists; refusing to overwrite it")
        if _project_exists(project_name):
            raise ToolInputError("A Docker Compose project with this name already has resources")
        project.mkdir(mode=0o700)
        _fsync_directory(root)
        record = project / "source.json"
        data = {
            "version": 1, "project_name": project_name, "repo_url": repo_url,
            "ref": ref, "compose_file": compose_file, "state": "pending",
        }
        _record(record, data)
        checkout = project / "checkout"
        _git("clone", "--no-tags", "--single-branch", "--branch", ref, "--", repo_url, str(checkout))
        commit = _git("rev-parse", "HEAD", cwd=checkout)
        source = _file(compose_file, checkout.resolve(strict=True))
        if _project_exists(project_name):
            raise ToolInputError("Project appeared during checkout; refusing to overwrite it")
        data["commit"] = commit
        _record(record, data)
        args = [
            *_global_args([source], project_name, None),
            "--project-directory", str(checkout), "up", "-d",
        ]
        result = _run_compose(args, cwd=str(checkout), timeout=600.0).to_dict()
        if result["returncode"] == 0:
            data["state"] = "active"
            _record(record, data)
        return {**result, "source": {**data, "project_dir": str(checkout), "files": [compose_file]}}


def compose_recreate(
    project_name: str,
    project_dir: str,
    files: list[str],
    services: list[str] | None = None,
) -> dict:
    """Recreate a Compose project's containers, preserving anonymous volumes and orphans.

    project_name and project_dir must identify an existing local project.
    Callers must obtain explicit approval before invoking this destructive tool.
    """
    if not _NAME.fullmatch(project_name):
        raise ToolInputError("Invalid Compose project name")
    root_path = _root()
    directory = Path(project_dir)
    if not directory.is_absolute():
        raise ToolInputError("project_dir must be absolute")
    directory = directory.resolve(strict=True)
    if not directory.is_relative_to(root_path) or not directory.is_dir():
        raise ToolInputError("project_dir must be a directory under COMPOSE_PROJECT_ROOT")
    if not files:
        raise ToolInputError("At least one explicit Compose file is required")
    compose_files = [_file(value, directory) for value in files]
    if any(value.startswith("https://") for value in compose_files):
        raise ToolInputError("Git project recreation is not yet supported")
    with _lock(root_path, project_name):
        managed = root_path / project_name
        record = managed / "source.json"
        data = None
        if record.exists() or record.is_symlink() or directory == managed / "checkout":
            if record.is_symlink() or not record.is_file():
                raise ToolInputError("Managed project has no valid source record")
            data = json.loads(record.read_text())
            if (
                directory != managed / "checkout"
                or data.get("version") != 1
                or data.get("state") != "active"
                or data.get("project_name") != project_name
                or compose_files != [_file(data["compose_file"], directory)]
                or _git("rev-parse", "HEAD", cwd=directory) != data.get("commit")
                or _git("status", "--porcelain", "--untracked-files=no", cwd=directory)
            ):
                raise ToolInputError("Managed project source is pending or has changed")
        containers = _get_client().containers.list(
            all=True, filters={"label": f"com.docker.compose.project={project_name}"}
        )
        if not containers:
            raise ToolInputError("No existing containers found for this project")
        expected_files = ",".join(compose_files)
        for container in containers:
            labels = container.labels or {}
            if (
                labels.get("com.docker.compose.project") != project_name
                or labels.get("com.docker.compose.project.working_dir") != str(directory)
                or labels.get("com.docker.compose.project.config_files") != expected_files
            ):
                raise ToolInputError("Project source is unmanaged or ambiguous")
        names = [safe_positional(name, "service") for name in services or []]
        args = [
            *_global_args(compose_files, project_name, None),
            "--project-directory", str(directory), "up", "-d", "--force-recreate", *names,
        ]
        if data is not None:
            data["state"] = "pending"
            _record(record, data)
        result = _run_compose(args, cwd=str(directory), timeout=600.0).to_dict()
        if data is not None and result["returncode"] == 0:
            data["state"] = "active"
            _record(record, data)
        return result


def main() -> None:
    TOOL_CATEGORIES["compose_recreate"] = ToolCategory.DESTRUCTIVE
    TOOL_CATEGORIES["compose_git_create"] = ToolCategory.MUTATING
    compose_recreate.__module__ = "docker_mcp.tools.compose"
    compose_git_create.__module__ = "docker_mcp.tools.compose"
    tool()(compose_recreate)
    tool()(compose_git_create)
    for name in ("compose_recreate", "compose_git_create"):
        try:
            registered = mcp._tool_manager.get_tool(name)
        except KeyError:
            continue
        if registered is not None:
            registered.annotations.idempotent_hint = False
    finalize_instructions()
    mcp._lowlevel_server.version = "homelab-docker-mcp/1"
    startup_preflight()
    app = mcp.streamable_http_app(
        streamable_http_path="/mcp",
        stateless_http=True,
        json_response=True,
    )
    uvicorn.run(app, uds="/run/mcp/mcp.sock", access_log=False)


if __name__ == "__main__":
    main()
