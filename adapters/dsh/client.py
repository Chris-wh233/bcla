"""DSH: register one managed server row and three user entry points."""
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

from scripts.agent import ROOT, copy_package, initialize_config


ENTRIES = {"bcla": "Build or resume LoongArch64 images and artifacts",
           "gen-experience": "Generate BCLA experience from a successful task",
           "gen-maker": "Export a successful BCLA image task as a Makefile project"}
BEGIN = "# BEGIN BCLA managed server\n"
END = "# END BCLA managed server\n"


def overlay(package, config):
    variables = {"SSH_AUTH_SOCK", "BCLA_CLIENT_STATE"}
    for entry in json.loads(config.read_text())["servers"].values():
        key = entry.get("auth", {}).get("password_env")
        if key:
            if not re.fullmatch("[A-Za-z_][A-Za-z0-9_]*", key):
                raise SystemExit("Invalid password_env")
            variables.add(key)
    env = "".join(f"          {k}: !!js process.env.{k} || ''\n" for k in sorted(variables))
    return f"""- insert:
    - id: bcla-mcp-server
      name: '@deepseek-ai/dsh-mcp-manager/server'
      config:
        serverName: bcla
        transport: stdio
        command: {json.dumps(sys.executable)}
        args: {json.dumps([str(package / 'gateway/main.py'), '--config', str(config)])}
        toolCallTimeoutMs: 3700000
        env:
{env}"""


def entries(package):
    for skill, description in ENTRIES.items():
        name = "bcla" if skill == "bcla" else "bcla-" + skill
        path = package / "skills" / skill / "SKILL.md"
        yield name + ".md", f"""---
name: {name}
description: {description}
disable-model-invocation: true
---
Read and follow `{path}` for this explicit user request. Resolve references relative to each
original file. Use only sibling rules under `{package / 'skills'}`, not global namesakes.
Use mcp__bcla__ tools. Without a trusted session ID use the current conversation or ask
for the task ID; never assume the newest global task belongs to this conversation.
"""


def write(path, body):
    if body is None:
        if path.exists():
            path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as out:
        out.write(body)
    os.replace(out.name, path)


def read(path):
    if path.is_symlink():
        raise SystemExit(f"Refusing to replace symlink: {path}")
    return path.read_text() if path.exists() else None


def register(root, dsh, package):
    patch = dsh / "profiles/web/cordis.patch.yml"
    state = root / "registration.json"
    old = json.loads(read(state) or "{}")
    if old and old["profile"] != str(patch):
        raise SystemExit("Different DSH_HOME: uninstall from the original profile first")
    if not old and not package:
        if BEGIN in (read(patch) or ""):
            raise SystemExit("Registration not found; check --home and DSH_HOME")
        return
    original = read(patch)
    base = original or ""
    if old and base.count(old["block"]) == 1:
        base = base.replace(old["block"], "", 1)
        if not base.strip() and old.get("empty"):
            base = old["empty"]
    elif old:
        raise SystemExit(f"Managed block changed; inspect {patch} before retrying")
    if BEGIN in base or END in base or re.search(r"""(?m)^\s*(?:-\s*)?(?:id:\s*['"]?bcla-mcp-server|serverName:\s*['"]?bcla\b)""", base):
        raise SystemExit("Existing BCLA row; refusing to overwrite")
    files = {}
    for name, body in entries(package or root):
        path = dsh / "skills" / name
        if read(path) != old.get("skills", {}).get(name) or (path.with_suffix("") / "SKILL.md").exists():
            raise SystemExit(f"Conflicting skill: {path}")
        files[path] = body if package else None
    if package:
        content = [line for line in base.splitlines() if line.strip() and not line.lstrip().startswith("#")]
        empty = None
        if content == ["[]"]:
            empty, base = base, ""
        elif content and not content[0].startswith("- "):
            raise SystemExit("Expected a block sequence in " + str(patch))
        block = BEGIN + (package / "bcla.patch.yml").read_text() + END
        files[patch] = base + ("\n" if base and not base.endswith("\n") else "") + block
        files[state] = json.dumps(dict(profile=str(patch), block=block, empty=empty,
            skills=dict(entries(package)), package=package.name))
    else:
        files = {patch: base or "[]\n", **files, state: None}
    saved = {path: read(path) for path in files}
    if saved[patch] != original:
        raise SystemExit("Profile changed; retry")
    done = []
    try:
        for path, body in files.items():
            if read(path) != saved[path]:
                raise SystemExit(f"Concurrent change: {path}")
            write(path, body)
            done.append(path)
    except BaseException:
        for path in reversed(done):
            write(path, saved[path])
        raise
    if old:
        previous = root / "packages" / old["package"]
        if previous.parent == root / "packages" and previous.name.startswith("bcla-") and (previous / "bcla.patch.yml").is_file():
            # An obsolete package must not roll back a completed registration.
            shutil.rmtree(previous, ignore_errors=True)


def main(opts, action):
    dsh = Path(os.environ.get("DSH_HOME", "~/.dsh")).expanduser().resolve()
    root = Path(opts.home).expanduser().resolve() / "agents/dsh"
    if root.is_symlink() or (root / "packages").is_symlink():
        raise SystemExit("Refusing a symlinked DSH package directory")
    if action == "install":
        if ROOT in root.parents:
            raise SystemExit("Install outside the source tree")
        if not opts.prepare_only and not shutil.which("dsh"):
            raise SystemExit("dsh not found on PATH")
        config = initialize_config(opts.servers_file)
        packages = root / "packages"
        packages.mkdir(parents=True, exist_ok=True)
        package = Path(tempfile.mkdtemp(prefix="bcla-", dir=str(packages)))
        try:
            copy_package(ROOT, package)
            write(package / "bcla.patch.yml", overlay(package, config))
            print("Package:", package)
            if opts.prepare_only:
                return
            register(root, dsh, package)
        except BaseException:
            shutil.rmtree(package, ignore_errors=True)
            raise
    else:
        register(root, dsh, None)
    print("DSH", action, "complete. Restart Web and open a new session.")
