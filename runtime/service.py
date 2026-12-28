"""Server-local metadata and export operations; project builds stay in helpers."""

import json
import os
from pathlib import Path
import tempfile


ROOT = Path(__file__).resolve().parents[1]
from protocol import VERSION

API_VERSION = 1


def path_in_home(store, value, write=False):
    path = Path(value).expanduser()
    if not path.is_absolute():
        raise ValueError("Use an absolute server path")
    path = path.resolve()
    if not path.is_relative_to(store.home):
        raise ValueError("Path must be inside server BCLA_HOME")
    relative = path.relative_to(store.home).parts
    if write:
        allowed = relative and relative[0] in {"knowledge", "exports", "packages"}
        if len(relative) >= 3 and relative[0] == "tasks" and relative[2] == "workspace":
            store.get(relative[1])
            allowed = True
        if not allowed:
            raise ValueError("Writes are restricted to workspace, knowledge, exports or packages")
    return path


class Service:
    def __init__(self, store, runtime):
        self.store, self.runtime = store, runtime

    def info(self):
        try:
            docker = json.loads(self.runtime.docker_call("info", "--format", "{{json .}}"))
            ready = docker.get("OSType") == "linux" and docker.get("Architecture") in {"loong64", "loongarch64"}
            reason = None if ready else "Docker daemon must be native Linux/LoongArch64"
        except Exception:
            ready, reason = False, "Docker daemon unavailable or permission denied"
        return dict(service="bcla", api_version=API_VERSION, core_version=VERSION,
                    instance_id=self.store.instance_id, home=str(self.store.home),
                    root=str(ROOT), python=os.sys.executable,
                    capabilities=["tasks", "service_exec", "files", "transfer-v1"],
                    ready=ready, reason=reason, writable=os.access(self.store.home, os.W_OK))

    def files(self, action, path, content=None, overwrite=False, limit=131072):
        if not isinstance(limit, int) or not 1 <= limit <= 2 * 1024 * 1024:
            raise ValueError("Invalid file limit")
        target = path_in_home(self.store, path, write=action in {"write", "mkdir"})
        if action == "stat":
            return dict(path=str(target), exists=target.exists(), directory=target.is_dir(),
                        size=target.stat().st_size if target.exists() else None)
        if action == "list":
            entries = sorted(target.iterdir(), key=lambda p: p.name)
            return dict(path=str(target), entries=[dict(name=p.name, directory=p.is_dir(), symlink=p.is_symlink())
                                                   for p in entries[:1000]], truncated=len(entries) > 1000)
        if action == "read":
            with target.open("rb") as handle:
                data = handle.read(limit + 1)
            if len(data) > limit:
                raise ValueError("File too large; use transfer or execution log reads")
            return dict(path=str(target), content=data.decode("utf-8"))
        if action == "mkdir":
            target.mkdir(parents=True, exist_ok=True)
            return dict(path=str(target))
        if action == "write":
            if not isinstance(content, str) or len(content.encode()) > limit:
                raise ValueError("Expected bounded UTF-8 content")
            target.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as handle:
                temporary = Path(handle.name)
                handle.write(content.encode())
            try:
                if overwrite:
                    os.replace(temporary, target)
                else:
                    os.link(temporary, target)
            finally:
                temporary.unlink(missing_ok=True)
            return dict(path=str(target))
        raise ValueError("Unknown file action")

    def execute(self, task_id, command, purpose, request_key, cwd=None, timeout_seconds=120):
        if purpose not in {"metadata", "knowledge", "export"}:
            raise ValueError("Service operations are metadata, knowledge or export only; builds use helpers")
        if not isinstance(command, str) or not command.strip():
            raise ValueError("command is required")
        directory = path_in_home(self.store, cwd or self.store.get(task_id)["workspace"])
        argv = ["env", "BCLA_PLUGIN_ROOT=" + str(ROOT), "BCLA_HOME=" + str(self.store.home),
                "sh", "-c", 'cd "$1" && eval "$2"', "bcla-service", str(directory), command]
        return self.runtime.launch(task_id, argv, request_key, timeout_seconds, purpose=purpose)
