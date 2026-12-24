---
name: gen-experience
description: "On explicit user request, generate verified image or artifact recipes from a SUCCEEDED BCLA task's accepted files and execution evidence. Share validated intermediate artifact recipes across consumers. Save locally on KB main; do not automatically publish."
---

# Generate experience

Run only on explicit request for an unambiguously selected `SUCCEEDED` task. Read result, resources, decisions, accepted files and successful execution/test evidence. The store records success; it does not certify it. Recover missing evidence only from actual matching files, commits or logs, not conversation or guessed commands. Report gaps without changing task status.

Apply [server routing](../../docs/architecture.md#服务器路由): use the task's original server/instance, service_file and service_exec for KB/files/Git/index work. BCLA_HOME and shared scripts/assets are server-side; use BCLA_PLUGIN_ROOT there. A requested client-side copy needs explicit download, not local access to a remote path.

If installed, apply the sibling `no-extra-checksums` Skill during generation and reporting. Its absence does not block generation; internal `files.sha256` metadata remains required by the recipe format.

Apply the [knowledge layout](../../docs/knowledge-layout.md) and [recipe format](references/recipe.md) across all outputs. Distinguish deliverables from inputs:

- Image deliverables generate `kind: image` recipes grouped by actual final runtime family, with accepted Dockerfiles, immutable image identities and smoke/consumer tests. Resolve real build arguments and stage ancestry; do not use helper identity as runtime family.
- Independently reproducible, validated outputs generate `kind: artifact` recipes under the output's own repository/version, whether produced by an artifact task or inside an image task. Record the real format and compatibility. Download-only inputs remain provenance; context-bound modules or incomplete standalone builds remain flat dependency notes under their owner.
- Reference reusable artifact recipes from consumers instead of copying their construction. Preserve actual stage-based production if that was the verified method; do not invent a host-side standalone build. Artifact validation never substitutes for image validation.

Establish the final effective input-to-output flow before writing. Recover required setup, consumed patches/configuration, successful commands and actual tests. If essential inputs or steps are missing, report the gap and preserve an incomplete staging bundle; do not publish a complete verified recipe based on a successful output alone. Production success and fresh-workspace reproduction are separate facts. Generation does not authorize a new build.

## Write locally

Use `<BCLA_HOME>/knowledge/generation`, a checkout of `https://github.com/Chris-wh233/bcla-kb.git` on main. Clone if absent; fetch/fast-forward only if clean, never reset. If unrelated generation is unfinished, use a task-local staging bundle. KB file/Git operations may run on the host; builds remain in helpers.

Use canonical schema 4 paths on main; never create task branches, duplicate GitHub paths or version-level recipes. Do not migrate existing knowledge implicitly.

Save final effective commands, nonsecret environment, exact build definitions, retained patches, consumed resource provenance and passing tests. Include temporary modifications actually used before restoration. Exclude discarded attempts, unused inputs, regional proxies, ephemeral container identifiers and migration/generation history. Record Java dependency replacements with original/replacement coordinates, sources, paths, actual preparation and consumer tests.

For each recipe follow the format's JSON, Chinese README and English recipe requirements. Check all three agree on inputs, steps, outputs and verification limits. Link shared producers; state parent requirements in both context dependency guides. Include optional files only for build needs or licensing.

When creating a KB checkout without a root README, use [the root overview](assets/README.md). Preserve an existing root README unless its update is requested.

Validate with `python3 scripts/kb_index.py <checkout> --check --check-docs <recipe-directory>`, repeating `--check-docs` with checkout-relative paths for each generated/updated recipe, including context dependencies. Rebuild indexes with the same arguments without `--check`. Review languages, command order/variables, required inputs, shell correctness, recipe references and compatibility; structural checks do not verify these semantics or rerun builds. Stage only intended recipes/indexes and commit locally on main. Missing Git identity leaves files intact with a clear report. Push only under explicit authorization or `goal.options.kb_publication=push-main`, never force-push. Network failure may leave a validated staging bundle.

## Existing recipes

Compare repository/version/kind/type/variant identity. Identical facts are a no-op; merge only complementary compatible targets without losing verified facts. Normalized version collisions or conflicting commits, commands, options or outputs require a conflict report and separate staging bundle, not overwrite or suffixes hiding the conflict. Reuse a compatible canonical artifact by reference; never weaken its compatibility to merge consumers.

For completion or failure apply [result output](../../docs/result-output.md): common rules, generation/experience template and truthfulness exceptions.
