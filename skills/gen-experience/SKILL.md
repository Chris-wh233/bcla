---
name: gen-experience
description: "On explicit user request, generate verified image or artifact recipes from a SUCCEEDED BCLA task's accepted files and execution evidence. Share validated intermediate artifact recipes across consumers. Save locally on KB main; do not automatically publish."
---

# Generate experience

Run only on explicit request for an unambiguously selected `SUCCEEDED` task. Read result, resources, decisions, accepted files and successful execution/test evidence. The store records success; it does not certify it. Recover missing evidence only from actual matching files, commits or logs, not conversation or guessed commands. Report gaps without changing task status.

Apply [server routing](../../docs/architecture.md#服务器路由): use the task's original server/instance, service_file and service_exec for KB/files/Git/index work. BCLA_HOME and shared scripts/assets are server-side; use BCLA_PLUGIN_ROOT there. A requested client-side copy needs explicit download, not local access to a remote path.

If installed, apply the sibling `no-extra-checksums` Skill during generation and reporting. Its absence does not block generation; internal `files.sha256` metadata remains required by the recipe format.

Read [recipe format](references/recipe.md) and [knowledge layout](../../docs/knowledge-layout.md). Distinguish root deliverables from inputs and verify what was actually produced:

- Image deliverables generate `kind: image` recipes grouped by actual final runtime family, with accepted Dockerfiles, immutable image identities and smoke/consumer tests. Resolve real build arguments and stage ancestry; do not use helper identity as runtime family.
- Independently reproducible, validated outputs generate `kind: artifact` recipes under the output's own repository/version, whether produced by an artifact task or inside an image task. Record the real format and compatibility. Download-only inputs remain provenance; context-bound modules or incomplete standalone builds remain flat dependency notes under their owner.
- Reference reusable artifact recipes from consumers instead of copying their construction. Preserve actual stage-based production if that was the verified method; do not invent a host-side standalone build. Artifact validation never substitutes for image validation.

Establish the final effective input-to-output flow before writing. Recover required setup, consumed patches/configuration, successful commands and actual tests. If essential inputs or steps are missing, report the gap and preserve an incomplete staging bundle; do not publish a complete verified recipe based on a successful output alone. Production success and fresh-workspace reproduction are separate facts. Generation does not authorize a new build.

## Write locally

Use `<BCLA_HOME>/knowledge/generation`, a checkout of `https://github.com/Chris-wh233/bcla-kb.git` on main. Clone if absent; fetch/fast-forward only if clean, never reset. If unrelated generation is unfinished, use a task-local staging bundle. KB file/Git operations may run on the host; builds remain in helpers.

Generate schema 4 recipes in the shared layout: `<project>/<version>/images/<family>` or `<project>/<version>/artifacts/<type>/<variant>`. Keep one project index and no per-task branches, duplicated host-prefixed GitHub paths or version-level recipes. Do not migrate existing knowledge implicitly.

Save final effective commands, nonsecret environment, exact build definitions, retained patches, consumed resource provenance and passing tests. Include temporary modifications actually used before restoration. Exclude discarded attempts, unused inputs, regional proxies, ephemeral container identifiers and migration/generation history. Record Java dependency replacements with original/replacement coordinates, sources, paths, actual preparation and consumer tests.

For every generated recipe, write English `experience.json` facts, a concise Chinese `README.md` quick-build guide and English `recipe.md` detailed reuse instructions, following the recipe format. Explain LoongArch-specific patches and extra flags with brief Chinese comments beside the README operation; link complex reasons to `recipe.md`. Keep minimum traceability in JSON and executable logic in shared saved files. Check the three documents describe the same inputs, steps, outputs and verification limits. Image and artifact recipes link shared producers; context dependency guides state their parent requirements. Create optional files only for actual build needs or licensing.

When creating a KB checkout without a root README, use [the root overview](assets/README.md). Preserve an existing root README unless its update is requested.

Validate with `python3 scripts/kb_index.py <checkout> --check --check-docs <recipe-directory>`, repeating `--check-docs` for each generated/updated recipe, including context dependencies. Rebuild indexes with the same arguments without `--check`. Review languages, command order/variables, required inputs, shell correctness, recipe references and compatibility; structural checks do not verify these semantics. Stage only intended recipes/indexes and commit locally on main. Missing Git identity leaves files intact with a clear report. Push only under explicit authorization or `goal.options.kb_publication=push-main`, never force-push. Network failure may leave a validated staging bundle.

## Existing recipes

Compare repository/version/kind/type/variant identity. Identical facts are a no-op; merge only complementary compatible targets without losing verified facts. Conflicting commits, commands, options or outputs require a conflict report and separate staging bundle, not overwrite or suffixes hiding the conflict. Reuse a compatible canonical artifact by reference; never weaken its compatibility to merge consumers.

Read and follow [result output](../../docs/result-output.md) for completion or failure reporting. No automatic generation occurs on build completion.
