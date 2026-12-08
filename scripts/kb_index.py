#!/usr/bin/env python3
"""Validate BCLA recipes and rebuild derived indexes without altering recipes."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import urlparse


def version_directory(version):
    if not isinstance(version, str) or not version:
        raise ValueError("Missing version")
    name = re.sub(r"[^A-Za-z0-9._-]", "_", version)
    if name in {".", ".."}:
        raise ValueError("Invalid version directory")
    return name


def repository_directory(repository):
    url = urlparse(repository)
    parts = url.path.strip("/").removesuffix(".git").split("/")
    if (url.scheme != "https" or not url.hostname or url.username or url.password
            or url.query or url.fragment or url.port
            or len(parts) < 2 or any(not re.fullmatch(r"[A-Za-z0-9_.-]+", p)
                                   or p in {".", ".."} for p in parts)):
        raise ValueError("Invalid canonical HTTPS repository")
    return Path(*([] if url.hostname == "github.com" else [url.hostname]), *parts)


def recipe_directory(root, path, recipe):
    """Current recipe paths are rooted in repository identity, not file depth."""
    schema = recipe.get("schema_version")
    if schema not in {3, 4} or recipe.get("producer") != "bcla":
        return path.parent.parent
    if recipe["kind"] == "dependency":
        parent = path.parents[2] / "experience.json"
        if path.parent.parent.name != "dependencies" or not parent.is_file():
            raise ValueError("Context dependencies must be flat under a parent recipe's dependencies directory")
        return None
    project = root / repository_directory(recipe["repository"])
    directory = project / version_directory(recipe["requested_version"])
    if schema == 4:
        directory /= "images" if recipe["kind"] == "image" else "artifacts"
        if recipe["kind"] == "artifact":
            directory /= recipe["artifact_type"]
    expected = directory / recipe["variant"] / "experience.json"
    if path != expected:
        raise ValueError("Recipe directory does not match repository/version/variant")
    return project


def atomic_json(path, value):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as handle:
        temporary = Path(handle.name)
        try:
            json.dump(value, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def validate(path, recipe):
    if not isinstance(recipe, dict):
        raise ValueError("Recipe must be an object")
    url = urlparse(recipe.get("repository", ""))
    if not url.hostname or len(url.path.strip("/").split("/")) < 2:
        raise ValueError("Missing canonical repository identity")
    if not recipe.get("requested_version") or recipe.get("status") != "verified":
        raise ValueError("Missing version or verified status")
    if recipe.get("producer") != "bcla":
        return "historical_metadata_only"
    if recipe.get("schema_version") not in {2, 3, 4} or not recipe.get("resolved_commit"):
        raise ValueError("Missing revision/schema")
    version_directory(recipe["requested_version"])
    for key in ("targets", "build", "tests", "files"):
        if not isinstance(recipe.get(key), list) or not recipe[key]:
            raise ValueError(f"Missing {key}")
    if recipe["schema_version"] == 4:
        targets = recipe["targets"]
        if any(not isinstance(t, str) or not t.strip() for t in targets) or len(set(targets)) != len(targets):
            raise ValueError("Targets must be unique nonempty names")
        if recipe.get("kind") in {"image", "artifact"}:
            for field in ("variant", "artifact_type") if recipe["kind"] == "artifact" else ("variant",):
                if not isinstance(recipe.get(field), str) or not re.fullmatch(r"[a-z][a-z0-9-]*", recipe[field]):
                    raise ValueError(f"Missing or invalid {field}")
    for build in recipe["build"]:
        if not all(build.get(key) for key in ("cwd", "command", "execution_id")):
            raise ValueError("Incomplete build command")
    for test in recipe["tests"]:
        if test.get("result") != "passed" or not test.get("command") or not test.get("execution_id"):
            raise ValueError("Missing passing test evidence")
    files = {}
    for entry in recipe["files"]:
        relative = Path(entry["path"])
        file = (path.parent / relative).resolve()
        if relative.is_absolute() or not file.is_relative_to(path.parent.resolve()) or not file.is_file():
            raise ValueError("Missing or escaping recipe file")
        if hashlib.sha256(file.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"Hash mismatch: {relative}")
        files[entry["path"]] = file
    if recipe.get("kind") == "image":
        if recipe["schema_version"] >= 3:
            variant = recipe.get("variant")
            if not isinstance(variant, str) or not re.fullmatch(r"[a-z][a-z0-9-]*", variant):
                raise ValueError("Missing or invalid image variant")
        images = recipe.get("images", [])
        covered = set()
        for image in images:
            if (not image.get("id") or image.get("architecture") not in {"loong64", "loongarch64"}
                    or image.get("dockerfile") not in files or not image.get("source")):
                raise ValueError("Incomplete image evidence")
            covered.add(image["target"])
            if recipe["schema_version"] >= 3:
                base = image.get("runtime_base")
                if (not isinstance(base, dict) or base.get("family") != variant
                        or not isinstance(base.get("reference"), str) or not base["reference"].strip()
                        or not isinstance(base.get("libc"), str) or not base["libc"].strip()):
                    raise ValueError("Runtime base must identify variant family, exact reference and libc")
        if not set(recipe["targets"]).issubset(covered):
            raise ValueError("Image targets not covered")
        if recipe["schema_version"] >= 3 and (set(recipe["targets"]) != covered
                                             or len(covered) != len(images)
                                             or len(set(recipe["targets"])) != len(recipe["targets"])):
            raise ValueError("Variant targets must exactly match unique image targets")
    elif recipe.get("kind") == "artifact" and recipe["schema_version"] == 4:
        if recipe.get("images"):
            raise ValueError("Artifact recipes must not claim image outputs")
        artifacts = recipe.get("artifacts")
        compatibility = recipe.get("compatibility")
        if (not isinstance(compatibility, dict) or not compatibility.get("architecture")
                or not compatibility.get("libc") or not compatibility.get("abi")):
            raise ValueError("Missing artifact compatibility: architecture, libc and ABI")
        if (not isinstance(artifacts, list) or not artifacts
                or any(not isinstance(a, dict) or not all(a.get(k) for k in ("target", "name", "version", "source"))
                       for a in artifacts)):
            raise ValueError("Incomplete artifact evidence")
        if {a["target"] for a in artifacts} != set(recipe["targets"]):
            raise ValueError("Artifact targets must match declared outputs")
        for artifact in artifacts:
            if artifact.get("architecture", compatibility["architecture"]) not in {compatibility["architecture"], "independent"}:
                raise ValueError("Artifact architecture conflicts with compatibility")
    elif recipe.get("kind") == "dependency":
        if not recipe.get("artifacts"):
            raise ValueError("Missing dependency artifacts")
    else:
        raise ValueError("Invalid recipe kind")
    return "structure_and_hashes_valid"


def recipe_identity(recipe):
    return (recipe["repository"].rstrip("/").removesuffix(".git"),
            recipe["requested_version"], recipe.get("kind"),
            recipe.get("artifact_type"), recipe.get("variant"))


def validate_references(root, recipes):
    edges = {}
    for path, recipe in recipes.items():
        edges[path] = []
        dependencies = recipe.get("dependencies", [])
        if not isinstance(dependencies, list):
            raise ValueError(f"{path.relative_to(root)}: dependencies must be an array")
        if recipe.get("schema_version") == 4 and recipe.get("kind") == "dependency":
            parent = path.parents[2] / "experience.json"
            if recipes.get(parent, {}).get("kind") not in {"image", "artifact"}:
                raise ValueError("Context dependencies require an image/artifact owner, not another dependency")
        for dependency in dependencies:
            if not isinstance(dependency, dict) or not dependency.get("recipe"):
                continue
            if not isinstance(dependency["recipe"], str):
                raise ValueError(f"{path.relative_to(root)}: recipe reference must be a relative string")
            relative = Path(dependency["recipe"])
            target = (path.parent / relative).resolve()
            if target.name != "experience.json":
                target /= "experience.json"
            if relative.is_absolute() or not target.is_relative_to(root) or target not in recipes:
                raise ValueError(f"{path.relative_to(root)}: missing or escaping recipe reference {relative}")
            if (recipe.get("schema_version") == 4 and dependency.get("kind")
                    and dependency["kind"] != recipes[target].get("kind")):
                raise ValueError(f"{path.relative_to(root)}: recipe reference kind mismatch")
            edges[path].append(target)
    visiting, visited = set(), set()

    def visit(path):
        if path in visiting:
            raise ValueError(f"Cyclic recipe references: {path.relative_to(root)}")
        if path in visited:
            return
        visiting.add(path)
        for target in edges[path]:
            visit(target)
        visiting.remove(path)
        visited.add(path)

    for path in edges:
        visit(path)


def validate_documents(root, recipes, directories):
    for directory in directories:
        relative = Path(directory)
        path = (root / relative / "experience.json").resolve()
        if relative.is_absolute() or not path.is_relative_to(root) or path not in recipes:
            raise ValueError(f"Missing or escaping documentation recipe: {directory}")
        recipe = recipes[path]
        if recipe.get("schema_version") != 4 or recipe.get("producer") != "bcla":
            raise ValueError(f"Documentation check requires a BCLA schema 4 recipe: {directory}")
        registered = {entry["path"] for entry in recipe["files"]}
        for name in ("README.md", "recipe.md"):
            if name not in registered:
                raise ValueError(f"{directory}: {name} must be registered in files")
            try:
                content = (path.parent / name).read_text(encoding="utf-8")
            except (OSError, UnicodeError) as error:
                raise ValueError(f"{directory}: cannot read {name} as UTF-8") from error
            if not content.strip():
                raise ValueError(f"{directory}: {name} must not be empty")


def rebuild(root, check=False, documentation_paths=()):
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError("Knowledge checkout does not exist")
    projects, warnings, identities, recipes = {}, [], set(), {}
    errors = []
    for path in sorted(root.rglob("experience.json")):
        if not path.resolve().is_relative_to(root):
            errors.append(f"{path}: symlink escapes checkout")
            continue
        if ".git" in path.relative_to(root).parts:
            continue
        recipe = None
        try:
            recipe = json.loads(path.read_text())
            validation = validate(path, recipe)
            project_directory = recipe_directory(root, path, recipe)
            recipes[path.resolve()] = recipe
            if recipe.get("kind") == "dependency":
                continue
            identity = recipe_identity(recipe)
            if identity in identities:
                raise ValueError("Duplicate recipe identity: repository/version/kind/type/variant")
            identities.add(identity)
            entry = dict(version=recipe["requested_version"], path=path.parent.relative_to(project_directory).as_posix(),
                         kind=recipe.get("kind", "image"), status=recipe["status"],
                         targets=recipe.get("targets", []), validation=validation)
            if recipe.get("variant") is not None:
                entry["variant"] = recipe["variant"]
            for key in ("artifact_type", "compatibility", "route"):
                if recipe.get(key) is not None:
                    entry[key] = recipe[key]
            project = projects.setdefault(project_directory, dict(schema_version=4, repository=recipe["repository"], experiences=[]))
            if project["repository"].rstrip("/").removesuffix(".git") != recipe["repository"].rstrip("/").removesuffix(".git"):
                raise ValueError("Conflicting repositories in one project directory")
            project["experiences"].append(entry)
        except (ValueError, TypeError, KeyError, OSError) as error:
            message = f"{path.relative_to(root)}: {error}"
            if isinstance(recipe, dict) and recipe.get("producer") == "bcla":
                errors.append(message)
            else:
                warnings.append(message)
    if errors:
        raise ValueError("\n".join(errors))
    validate_references(root, recipes)
    validate_documents(root, recipes, documentation_paths)
    if not check:
        for directory, project in projects.items():
            atomic_json(directory / "index.json", project)
        atomic_json(root / "index.json", dict(schema_version=4, projects=[
            dict(repository=project["repository"], path=str(directory.relative_to(root)))
            for directory, project in projects.items()]))
    return dict(projects=len(projects), warnings=warnings, checked_only=check)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("checkout")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--check-docs", action="append", default=[], metavar="RECIPE_DIRECTORY",
                        help="Check registered README.md and recipe.md for a checkout-relative recipe; repeat as needed")
    args = parser.parse_args()
    try:
        print(json.dumps(rebuild(args.checkout, args.check, args.check_docs), ensure_ascii=False, indent=2))
    except ValueError as error:
        parser.exit(1, str(error) + "\n")
