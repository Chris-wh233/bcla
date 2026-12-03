---
name: gen-experience
description: "On explicit user request, generate verified image or artifact recipes from a SUCCEEDED BCLA task's accepted files and execution evidence. Share validated intermediate artifact recipes across consumers. Save locally on KB main; do not automatically publish."
---

# Generate experience

Run only on explicit request for an unambiguously selected `SUCCEEDED` task. Read result, resources, decisions, accepted files and successful execution/test evidence. The store records success; it does not certify it. Recover missing evidence only from actual matching files, commits or logs, not conversation or guessed commands. Report gaps without changing task status.

If installed, apply the sibling `no-extra-checksums` Skill during generation and reporting. Its absence does not block generation; internal `files.sha256` metadata remains required by the recipe format.

Read [recipe format](references/recipe.md) and [knowledge layout](../../docs/knowledge-layout.md). Distinguish root deliverables from inputs and verify what was actually produced:

- Image deliverables generate `kind: image` recipes grouped by actual final runtime family, with accepted Dockerfiles, immutable image identities and smoke/consumer tests. Resolve real build arguments and stage ancestry; do not use helper identity as runtime family.
- Independently reproducible, validated outputs generate `kind: artifact` recipes under the output's own repository/version, whether produced by an artifact task or inside an image task. Record the real format and compatibility. Download-only inputs remain provenance; context-bound modules or incomplete standalone builds remain flat dependency notes under their owner.
- Reference reusable artifact recipes from consumers instead of copying their construction. Preserve actual stage-based production if that was the verified method; do not invent a host-side standalone build. Artifact validation never substitutes for image validation.

## Write locally

Use `<BCLA_HOME>/knowledge/generation`, a checkout of `https://github.com/Chris-wh233/bcla-kb.git` on main. Clone if absent; fetch/fast-forward only if clean, never reset. If unrelated generation is unfinished, use a task-local staging bundle. KB file/Git operations may run on the host; builds remain in helpers.

Generate schema 4 recipes in the shared layout: `<project>/<version>/images/<family>` or `<project>/<version>/artifacts/<type>/<variant>`. Keep one project index and no per-task branches, duplicated host-prefixed GitHub paths or version-level recipes. Do not migrate existing knowledge implicitly.

Save final effective commands, nonsecret environment, exact build definitions, retained patches, consumed resource provenance and passing tests. Include temporary modifications actually used before restoration. Exclude abandoned routes, unused inputs, regional proxies and ephemeral container identifiers. Record Java dependency replacements with original/replacement coordinates, sources, paths, actual preparation and consumer tests.

README explains prepared inputs, producer and consumer flows, working directories, variables, actual commands and validation limits. Artifact recipes need not contain Dockerfiles; image recipes keep actual image assembly and referenced producer instructions. No empty adaptation files or fabricated verification.

Validate with `python3 scripts/kb_index.py <checkout> --check`, then rebuild indexes without `--check`. Check relative recipe references, kind and compatibility yourself as well as structural validation. Stage only intended recipes/indexes and commit locally on main. Missing Git identity leaves files intact with a clear report. Push only under explicit authorization or `goal.options.kb_publication=push-main`, never force-push. Network failure may leave a validated staging bundle.

## Existing recipes

Compare repository/version/kind/type/variant identity. Identical facts are a no-op; merge only complementary compatible targets without losing verified facts. Conflicting commits, commands, options or outputs require a conflict report and separate staging bundle, not overwrite or suffixes hiding the conflict. Reuse a compatible canonical artifact by reference; never weaken its compatibility to merge consumers.

Return task ID, generated image/artifact paths, references, validation, local commit/pending state and publication status. No automatic generation occurs on build completion.
