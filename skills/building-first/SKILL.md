---
name: building-first
description: "Apply minimal project-owned source, build-script, architecture mapping or Dockerfile adaptations for an active BCLA build, after identifying the project-owned cause or a verified image/dependency mapping. Preserve requested version, features and real artifact behavior."
---

# Build first

The goal is a usable requested LoongArch64 artifact. Preserve user changes and fixed requirements. Work in the task's helper container and read [the task protocol](../../docs/task-protocol.md) for evidence storage.

Before adding compilation stages or building a missing binary/library, require a supported acquisition decision from `fix-pkg-miss`. Reuse valid conclusions for ordinary repairs. A wrong-architecture upstream download alone does not justify compilation.

1. Establish exact source revision, failure command and evidence. Locate the smallest project-owned cause. A known verified FROM replacement can be applied without deliberately reproducing an incompatible base.
2. Read relevant upstream mappings/configuration. Prefer an existing supported option, applicable upstream correction or narrow conditional over a broad refactor.
3. Record one hypothesis and modify only files needed for it. Do not upgrade the project, replace requested output, fake generated files, silently use another architecture, or disable required behavior.
4. Run the narrowest meaningful check, then the original consuming stage. Preserve the result and retained patch. Successful compilation does not establish runtime/image success.

Apply accepted resource and `get-container-image` mappings to tracked files without duplicating searches.

Dockerfile adaptation requires an actual official or user-supplied source, recorded with repository/URL, commit and path. Modify that file or a clearly derived copy. Never synthesize a new replacement to avoid finding the official file. Reinspect FROM and required inputs after changes.

For Dockerfile changes, follow [Dockerfile guidelines](../../docs/dockerfile-guidelines.md) for stage/style preservation, verified prebuilt substitutions and validation of the exact final file.

Disable an optional component only when it is outside the user's requirements, demonstrably optional, and omission preserves basic functionality. Record the omission and its test evidence in the final result and experience.

When equivalent errors repeat, patches are repeatedly reverted, or new dependencies/unrelated adaptations accumulate, reassess. Change route only with a concrete simpler alternative satisfying the same targets. If no viable small adaptation remains, pause with reasons and the artifact/input that would permit continuation. Do not persist because of sunk effort.

At milestones, record the affected artifact, hypothesis, issue, accepted changes and validation/execution references in the checkpoint and decisions. Keep failed hypotheses in events, not final recipes. Network transport failures follow the main Skill's proxy-aware retry; they are not evidence for source patches.

Assess new inputs independently. Reassess the parent route when adaptation introduces another toolchain or replaces a compiler/plugin. A substitution must preserve expected generated content and runtime behavior, with appropriate tests; a successful build alone is insufficient.

Save exact patches/configuration actually used by successful artifact generation before undoing temporary changes. Link them to the producing execution and artifact. Do not discard necessary reproduction steps just because the final workspace is restored. When returning to the consumer, record consumer verification separately from the producer's own checks.

For each retained LoongArch-specific patch or extra flag, record the compatibility issue it solves, where it applies and its required inputs. Preserve consumed generated-file changes and temporary scripts as evidence for the actual build.
