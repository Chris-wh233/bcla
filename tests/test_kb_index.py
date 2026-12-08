import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from kb_index import rebuild


class VariantKnowledgeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def write_recipe(self, relative="owner/project/1.0/debian", family="debian",
                     repository="https://github.com/owner/project.git", version="1.0"):
        directory = self.root / relative
        directory.mkdir(parents=True, exist_ok=True)
        content = f"FROM {family}:verified\n"
        (directory / "Dockerfile").write_text(content)
        recipe = dict(
            producer="bcla", schema_version=3, kind="image", status="verified",
            repository=repository, requested_version=version, resolved_commit="abc",
            variant=family, targets=["server"],
            build=[dict(cwd="$CONTEXT", command="docker build .", execution_id="exec-build")],
            tests=[dict(command="smoke", result="passed", execution_id="exec-test")],
            files=[dict(path="Dockerfile", sha256=hashlib.sha256(content.encode()).hexdigest())],
            images=[dict(target="server", id="sha256:output", architecture="loong64",
                         dockerfile="Dockerfile", source="official",
                         runtime_base=dict(family=family, reference=f"registry/library/{family}:verified",
                                           libc="musl" if family == "alpine" else "glibc"))])
        path = directory / "experience.json"
        self.save(path, recipe)
        return path, recipe

    @staticmethod
    def save(path, recipe):
        path.write_text(json.dumps(recipe))

    def test_same_version_families_share_project_index(self):
        self.write_recipe()
        self.write_recipe("owner/project/1.0/alpine", "alpine")
        self.assertEqual(rebuild(self.root)["projects"], 1)
        project = self.root / "owner/project"
        index = json.loads((project / "index.json").read_text())
        self.assertEqual(index["schema_version"], 4)
        self.assertEqual({(r["version"], r["variant"], r["path"]) for r in index["experiences"]},
                         {("1.0", "debian", "1.0/debian"), ("1.0", "alpine", "1.0/alpine")})
        self.assertFalse((project / "1.0/index.json").exists())
        global_index = json.loads((self.root / "index.json").read_text())
        self.assertEqual(global_index["projects"][0]["path"], "owner/project")
        self.assertFalse((self.root / "github.com").exists())

    def test_other_host_and_version_normalization(self):
        self.write_recipe("gitlab.example/group/subgroup/project/release_1/alpine", "alpine",
                          "https://gitlab.example/group/subgroup/project.git", "release/1")
        rebuild(self.root)
        project = self.root / "gitlab.example/group/subgroup/project"
        entry = json.loads((project / "index.json").read_text())["experiences"][0]
        self.assertEqual(entry["version"], "release/1")
        self.assertEqual(entry["path"], "release_1/alpine")

    def test_missing_or_mixed_runtime_family_does_not_publish_indexes(self):
        path, recipe = self.write_recipe()
        for base in (None, {}, dict(family="alpine", reference="alpine:3", libc="musl"),
                     dict(family="debian", reference="", libc="glibc"),
                     dict(family="debian", reference="debian:forky")):
            with self.subTest(base=base):
                recipe["images"][0]["runtime_base"] = base
                self.save(path, recipe)
                with self.assertRaisesRegex(ValueError, "Runtime base"):
                    rebuild(self.root)
                self.assertFalse((self.root / "index.json").exists())

    def test_path_must_match_repository_version_and_family(self):
        for field, value in (("variant", "alpine"), ("requested_version", "2.0"),
                             ("repository", "https://github.com/other/project")):
            with self.subTest(field=field):
                path, recipe = self.write_recipe()
                recipe[field] = value
                if field == "variant":
                    recipe["images"][0]["runtime_base"]["family"] = value
                self.save(path, recipe)
                with self.assertRaisesRegex(ValueError, "directory does not match"):
                    rebuild(self.root)

    def test_invalid_family_names(self):
        path, recipe = self.write_recipe()
        for family in (None, "../debian", "debian:forky", "Debian", "lcr/debian"):
            with self.subTest(family=family):
                recipe["variant"] = family
                self.save(path, recipe)
                with self.assertRaisesRegex(ValueError, "invalid image variant"):
                    rebuild(self.root)

    def test_each_variant_covers_only_its_own_unique_targets(self):
        path, recipe = self.write_recipe()
        extra = dict(recipe["images"][0], target="agent")
        recipe["images"].append(extra)
        self.save(path, recipe)
        with self.assertRaisesRegex(ValueError, "exactly match"):
            rebuild(self.root)
        recipe["targets"].append("agent")
        self.save(path, recipe)
        rebuild(self.root, check=True)
        recipe["images"].append(extra)
        self.save(path, recipe)
        with self.assertRaisesRegex(ValueError, "unique image targets"):
            rebuild(self.root)

    def test_dependency_is_local_and_not_an_image_candidate(self):
        path, recipe = self.write_recipe()
        dependency_dir = path.parent / "dependencies/library-2.0"
        dependency_dir.mkdir(parents=True)
        (dependency_dir / "README.md").write_text("validated library build\n")
        dependency = dict(recipe, kind="dependency", repository="https://github.com/other/library",
                          requested_version="2.0", artifacts=[dict(name="library", version="2.0")],
                          files=[dict(path="README.md", sha256=hashlib.sha256(
                              (dependency_dir / "README.md").read_bytes()).hexdigest())])
        dependency.pop("variant")
        dependency.pop("images")
        self.save(dependency_dir / "experience.json", dependency)
        self.assertEqual(rebuild(self.root)["projects"], 1)
        index = json.loads((self.root / "owner/project/index.json").read_text())
        self.assertEqual(len(index["experiences"]), 1)
        self.assertFalse((path.parent / "dependencies/index.json").exists())

    def test_check_only_and_file_integrity(self):
        path, _ = self.write_recipe()
        rebuild(self.root, check=True)
        self.assertFalse((self.root / "index.json").exists())
        (path.parent / "Dockerfile").write_text("FROM something-else\n")
        with self.assertRaisesRegex(ValueError, "Hash mismatch"):
            rebuild(self.root)

    def test_legacy_recipes_remain_readable_without_inventing_family(self):
        path, recipe = self.write_recipe("owner/project/1.0")
        recipe["schema_version"] = 2
        recipe.pop("variant")
        recipe["images"][0].pop("runtime_base")
        self.save(path, recipe)
        self.write_recipe("owner/project/1.0/alpine", "alpine")
        rebuild(self.root)
        entries = json.loads((self.root / "owner/project/index.json").read_text())["experiences"]
        legacy = next(entry for entry in entries if entry["path"] == "1.0")
        self.assertNotIn("variant", legacy)
        self.assertEqual(json.loads(path.read_text())["schema_version"], 2)

    def test_duplicate_legacy_identity_is_rejected(self):
        for directory in ("owner/project/1.0", "owner/project/alias"):
            path, recipe = self.write_recipe(directory)
            recipe["schema_version"] = 2
            recipe.pop("variant")
            self.save(path, recipe)
        with self.assertRaisesRegex(ValueError, "Duplicate recipe identity"):
            rebuild(self.root)

    def write_artifact(self, artifact_type="generic", variant="glibc", repository="https://github.com/owner/project"):
        from kb_index import repository_directory
        directory = self.root / repository_directory(repository) / "1.0/artifacts" / artifact_type / variant
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "README.md").write_text("Verified source build and consumer test\n")
        recipe = dict(producer="bcla", schema_version=4, kind="artifact", status="verified",
                      repository=repository, requested_version="1.0", resolved_commit="abc",
                      artifact_type=artifact_type, variant=variant, targets=["server"],
                      compatibility=dict(architecture="loongarch64", libc="glibc", abi="LP64D"),
                      artifacts=[dict(target="server", name="server.tar.xz", version="1.0", source="upstream source")],
                      build=[dict(cwd="$SOURCE", command="make package", execution_id="exec-build")],
                      tests=[dict(command="server --version", result="passed", execution_id="exec-test")],
                      files=[dict(path="README.md", sha256=hashlib.sha256((directory / "README.md").read_bytes()).hexdigest())])
        path = directory / "experience.json"
        self.save(path, recipe)
        return path, recipe

    def test_typed_images_and_artifacts_coexist_and_are_indexed(self):
        path, image = self.write_recipe("owner/project/1.0/images/debian")
        image["schema_version"] = 4
        self.save(path, image)
        self.write_artifact()
        self.write_artifact("rpm", "openeuler")
        rebuild(self.root)
        entries = json.loads((self.root / "owner/project/index.json").read_text())["experiences"]
        self.assertEqual({(r["kind"], r.get("artifact_type"), r["path"]) for r in entries},
                         {("image", None, "1.0/images/debian"),
                          ("artifact", "generic", "1.0/artifacts/generic/glibc"),
                          ("artifact", "rpm", "1.0/artifacts/rpm/openeuler")})
        self.assertTrue(all("compatibility" in r for r in entries if r["kind"] == "artifact"))

    def test_artifact_contract_and_layout_are_required(self):
        path, recipe = self.write_artifact()
        for key in ("compatibility", "artifacts", "artifact_type", "variant"):
            with self.subTest(key=key):
                broken = dict(recipe)
                broken.pop(key)
                self.save(path, broken)
                with self.assertRaises(ValueError):
                    rebuild(self.root)
                self.assertFalse((self.root / "index.json").exists())
        recipe["variant"] = "musl"
        self.save(path, recipe)
        with self.assertRaisesRegex(ValueError, "directory does not match"):
            rebuild(self.root)

    def test_artifact_cannot_claim_images_or_missing_targets(self):
        path, recipe = self.write_artifact()
        for field, value in (("images", [dict(id="image")]), ("targets", ["client"]),
                             ("compatibility", dict(architecture="loong64", libc="glibc"))):
            self.save(path, dict(recipe, **{field: value}))
            with self.assertRaises(ValueError):
                rebuild(self.root)

    def test_cross_project_artifact_reference_and_no_index_on_bad_reference(self):
        image_path, image = self.write_recipe("owner/project/1.0/images/debian")
        image["schema_version"] = 4
        path, artifact = self.write_artifact(repository="https://github.com/other/library")
        image["dependencies"] = [dict(kind="artifact", recipe=os.path.relpath(path.parent, image_path.parent))]
        self.save(image_path, image)
        rebuild(self.root, check=True)
        image["dependencies"][0]["recipe"] = "../../../../missing"
        self.save(image_path, image)
        with self.assertRaisesRegex(ValueError, "missing or escaping"):
            rebuild(self.root)
        self.assertFalse((self.root / "index.json").exists())
        image["dependencies"][0]["recipe"] = str(path.parent)
        self.save(image_path, image)
        with self.assertRaisesRegex(ValueError, "missing or escaping"):
            rebuild(self.root)

    def test_reference_kind_and_cycles(self):
        first, one = self.write_artifact()
        second, two = self.write_artifact("rpm", "debian")
        one["dependencies"] = [dict(recipe=os.path.relpath(second.parent, first.parent), kind="image")]
        self.save(first, one)
        with self.assertRaisesRegex(ValueError, "kind mismatch"):
            rebuild(self.root)
        one["dependencies"][0]["kind"] = "artifact"
        two["dependencies"] = [dict(recipe=os.path.relpath(first.parent, second.parent))]
        self.save(first, one)
        self.save(second, two)
        with self.assertRaisesRegex(ValueError, "Cyclic"):
            rebuild(self.root)

    def test_legacy_dependency_context_still_supported_in_typed_image(self):
        path, recipe = self.write_recipe("owner/project/1.0/images/debian")
        recipe["schema_version"] = 4
        self.save(path, recipe)
        directory = path.parent / "dependencies/module"
        directory.mkdir(parents=True)
        (directory / "README.md").write_text("only built inside parent\n")
        dependency = dict(recipe, kind="dependency", artifacts=[dict(name="embedded module")],
                          files=[dict(path="README.md", sha256=hashlib.sha256((directory / "README.md").read_bytes()).hexdigest())])
        dependency.pop("images")
        dependency.pop("variant")
        self.save(directory / "experience.json", dependency)
        recipe["dependencies"] = [dict(kind="dependency", recipe="dependencies/module")]
        self.save(path, recipe)
        rebuild(self.root)
        entries = json.loads((self.root / "owner/project/index.json").read_text())["experiences"]
        self.assertEqual(len(entries), 1)

    def test_native_bundle_may_include_independent_companions(self):
        path, recipe = self.write_artifact("jni", "glibc")
        recipe["artifacts"].append(dict(target="java", name="bridge.jar", version="1.0",
                                         source="same source build", architecture="independent"))
        recipe["targets"].append("java")
        self.save(path, recipe)
        rebuild(self.root, check=True)

    def test_malformed_reference_container_fails_without_index(self):
        path, recipe = self.write_artifact()
        for value in (None, {"recipe": "missing"}, [dict(recipe=42)]):
            self.save(path, dict(recipe, dependencies=value))
            with self.assertRaises(ValueError):
                rebuild(self.root)
            self.assertFalse((self.root / "index.json").exists())

    def add_documents(self, path, recipe):
        for name, content in (("README.md", "# 构建指南\n\n按 recipe.md 中的环境准备并构建。\n"),
                              ("recipe.md", "# Build recipe\n\nInputs, build steps and validation use the recorded producer context.\n")):
            (path.parent / name).write_text(content, encoding="utf-8")
            recipe["files"] = [entry for entry in recipe["files"] if entry["path"] != name]
            recipe["files"].append(dict(path=name, sha256=hashlib.sha256(content.encode()).hexdigest()))
        self.save(path, recipe)

    def test_document_checks_are_explicit_and_scoped(self):
        path, recipe = self.write_artifact()
        self.write_recipe()
        rebuild(self.root, check=True)
        with self.assertRaisesRegex(ValueError, "recipe.md must be registered"):
            rebuild(self.root, documentation_paths=[path.parent.relative_to(self.root)])
        self.assertFalse((self.root / "index.json").exists())
        self.add_documents(path, recipe)
        rebuild(self.root, documentation_paths=[path.parent.relative_to(self.root)])
        self.assertTrue((self.root / "index.json").is_file())

    def test_document_checks_reject_empty_or_non_utf8_content(self):
        path, recipe = self.write_artifact()
        self.add_documents(path, recipe)
        for content in (b" \n", b"\xff\xfe"):
            (path.parent / "recipe.md").write_bytes(content)
            next(entry for entry in recipe["files"] if entry["path"] == "recipe.md")["sha256"] = hashlib.sha256(content).hexdigest()
            self.save(path, recipe)
            with self.assertRaisesRegex(ValueError, "must not be empty|UTF-8"):
                rebuild(self.root, documentation_paths=[path.parent.relative_to(self.root)])
            self.assertFalse((self.root / "index.json").exists())

    def test_document_check_paths_cannot_escape_or_select_missing_recipes(self):
        path, recipe = self.write_artifact()
        self.add_documents(path, recipe)
        for directory in (path.parent, "../outside", "owner/missing"):
            with self.subTest(directory=directory):
                with self.assertRaisesRegex(ValueError, "Missing or escaping documentation recipe"):
                    rebuild(self.root, documentation_paths=[directory])
                self.assertFalse((self.root / "index.json").exists())

    def test_document_check_cli_accepts_multiple_recipe_directories(self):
        paths = []
        for artifact_type in ("generic", "rpm"):
            path, recipe = self.write_artifact(artifact_type)
            self.add_documents(path, recipe)
            paths.extend(["--check-docs", str(path.parent.relative_to(self.root))])
        script = Path(__file__).resolve().parents[1] / "scripts/kb_index.py"
        result = subprocess.run([sys.executable, str(script), str(self.root), "--check", *paths],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["checked_only"])
        self.assertFalse((self.root / "index.json").exists())


if __name__ == "__main__":
    unittest.main()
