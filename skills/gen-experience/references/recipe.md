# BCLA recipe format

Use schema 4, `producer: bcla`, `status: verified`, and `kind: image` or `artifact`. Context-only dependency notes may use `kind: dependency`; see [knowledge layout](../../../docs/knowledge-layout.md).

## Structured facts: experience.json

Write keys and authored natural-language values in English. Keep actual identifiers, source text, URLs, paths and commands intact. JSON is the structured fact source; explanatory prose and scripts must agree with it.

Common fields:

- `repository`, exact `requested_version`, `resolved_commit`.
- `targets`: nonempty unique names of outputs covered here.
- `build`: ordered successful `{cwd, command, environment, execution_id}` entries. Define reproducible path variables in `recipe.md`; keep actual environment variables separate from descriptive toolchain/context metadata. Preserve saved scripts for complex operations.
- `tests`: actual `{command, execution_id, result: passed}` evidence, with cwd/environment or documented context needed to repeat it. State scope and expected observations; a version probe, compile or link test is not full feature verification.
- `files`: nonempty `{path, sha256}` entries including `README.md`, `recipe.md` and consumed definitions/patches/inputs; exclude experience.json itself and do not invent mandatory publisher checksums.
- `dependencies`: resource provenance or `{recipe: <relative-directory>, kind, ...consumer requirements}` references. Source-built reusable outputs belong to their own project's artifact recipes; embedded notes stay flat under the owning recipe's dependencies directory.
- `applicability`: files/entrypoints, compatible targets and environment assumptions; `provenance`: minimal task/execution traceability and actual production context, without migration or generation-operation notes.
- `route`: confirmed packaging route where relevant.

Image recipes require `variant` (final runtime family) and nonempty `images`. Each image has target, immutable id, architecture loong64/loongarch64, accepted dockerfile path, official/user source and `runtime_base={family, reference, libc}`. Images cover exactly the declared targets and match variant. Store under `<version>/images/<variant>`.

Artifact recipes require `artifact_type`, `variant`, `compatibility={architecture, libc, abi, ...}` and nonempty `artifacts`. Each artifact records target, name, version, source and accepted output identity/location plus relevant production evidence. Output target coverage matches targets; compatibility describes actual native ABI or evidence of architecture independence. No images or mandatory Dockerfile. Store under `<version>/artifacts/<artifact_type>/<variant>`.

An artifact recipe preserves standalone producer and consumer evidence, even if generated from an image task. A final image smoke test alone does not establish an undocumented standalone build. Downloaded resources without production/preparation are provenance, not source recipes. Context dependencies describe their parent setup explicitly and do not claim standalone reproduction.

References may span projects but remain within the checkout, resolve to real recipes and have no cycles. Execution IDs provide traceability; publicly usable instructions cannot depend on access to task-local logs, unrecorded shell functions or vanished temporary inputs. Indexes are derived.

## Human quick guide: README.md

Use concise Chinese prose. Include only relevant sections: target/environment, required prepared inputs, preparation/build commands, output locations, basic validation and important limitations. Put prerequisites and user-supplied inputs before commands that need them. Define directory/path variables and identify helper versus host operations. Link to shared producer guides instead of copying their full flow.

Add a short Chinese explanation beside each LoongArch-specific patch, extra build flag or other adaptation beyond the standard upstream flow. For example, a `git apply` command should have a nearby comment naming the compatibility issue it addresses. Link complex reasoning to the corresponding `recipe.md` section. Do not explain ordinary upstream commands individually or invent an adaptation rationale.

Keep necessary commands ready to follow, calling retained scripts for complex work. Show expected outputs and the verified scope, including missing functional coverage or required external artifacts. Do not include task IDs, execution IDs, revision counters, checksum inventories, migration details or generation logs. A quick guide must not present an untested from-scratch workflow as verified.

## Detailed reuse: recipe.md

Write English prose organized for model use, with only relevant sections:

- Applicability: verified revision, selected route/targets, toolchain/libc/ABI constraints and concrete invalidating conditions.
- Inputs and dependencies: exact sources, preparation, referenced producer outputs, consumer paths and required parent context.
- Execution: prerequisite setup, working directories, defined variables, ordered build steps, intermediate outputs and their consumers. Reference structured commands/scripts rather than duplicating long implementations.
- Adaptations: each retained change, the compatibility issue it solves, its implementation file and any supported optional omission. Include temporary changes that affected accepted output.
- Validation: producer checks and real-consumer tests, required context, expected observations and untested scope. State separately whether production and fresh-workspace reproduction were verified.

Record the final effective route and useful reasons, not a failed-attempt chronology, discarded patches, obsolete names, local cache layout or generation-operation narrative. Preserve real limitations even when they prevent a complete standalone recipe. Do not recreate missing steps by inference. When an essential input/modification cannot be recovered, report the gap rather than publish a complete verified workflow.

## Shared implementation and consistency

Dockerfiles, scripts, patches and small required inputs carry executable behavior. Preserve their actual bytes and upstream language. Save effective patches/configuration, including generated-file changes actually consumed, so reproduction does not require chat history. Use consistent command excerpts in both guides; do not maintain independently invented procedures. Resolve any disagreement against successful execution and accepted files, not by arbitrarily preferring a document. Optional directories and empty sections are unnecessary.
