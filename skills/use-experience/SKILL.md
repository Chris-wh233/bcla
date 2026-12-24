---
name: use-experience
description: "Reuse verified LoongArch64 image or artifact recipes before broad source analysis in BCLA. Match task/input kind, route, output format and compatibility before version ranking. Repair local differences; fall back when knowledge is unavailable or inapplicable."
---

# Reuse experience

Honor the main Skill's [search overrides](../bcla/SKILL.md#decide-acquisition-before-construction): when knowledge-base searches are user-skipped for this input, return to normal analysis without syncing or reading the KB.

Once repository, revision, task kind and targets are known, consult `https://github.com/Chris-wh233/bcla-kb.git` through a separate `<BCLA_HOME>/knowledge/read` cache on the task's selected server. Use service tools for Git/metadata, not the Agent machine's filesystem; see [server routing](../../docs/architecture.md#服务器路由). Clone/fetch/fast-forward; never modify the generation/user checkout. Network failure may use a valid stale cache with its revision recorded; missing knowledge is a warning, not a build blocker. Actual recipe commands run in helpers. Follow the main Skill's network fallback and never change global safe.directory.

Read [knowledge layout](../../docs/knowledge-layout.md). Indexes are hints; experience.json and referenced files supply facts. Schema 4 separates `<version>/images/<family>` and `<version>/artifacts/<type>/<variant>` under each canonical project. On stale indexes scan those paths. Respect recorded kinds and paths for every supported schema; context-only dependency notes are not standalone candidates.

Resolve ambiguous routes under the [main Skill](../bcla/SKILL.md#confirm-the-build-route) before executing a recipe; KB availability cannot choose for the user.

## Select for the consumer

- Root image tasks select image recipes; root artifact tasks select artifact recipes. Match repository, requested targets, selected route and hard format/runtime/ABI constraints before ranking versions.
- For a required image/artifact input, select the corresponding kind under that input's own project identity. An image task may reuse an artifact producer then continue image assembly and tests. Cross-kind experience may inform analysis, not substitute for the requested deliverable or its acceptance.
- Check exact environment assumptions, files, entrypoints, toolchains and build options. Image runtime_base or artifact compatibility is authoritative, not the helper or directory name. Explicit Alpine excludes Debian runtime recipes; a Debian helper does not imply a Debian target. Within an already confirmed route, use official target/environment evidence for unspecified details.

Rank exact version/commit, compatible major/minor, same major and nearby versions; break ties by project-relative path. Lightweight preflight failure permits the next candidate. Execute only the best passing recipe per required output/compatibility group; core failure returns that output to normal analysis instead of cycling historical recipes. Small path/version/parameter differences may be repaired by the owning Skill.

For a selected candidate, read `experience.json` first, then the relevant English `recipe.md` sections, then required scripts, patches and build definitions. The Chinese README is the human quick guide. Read only what the selected outputs need, including referenced producer recipes. If `recipe.md` is absent, inspect registered explanation files and actual build definitions without rewriting the KB; recover missing essentials through investigation or fall back to normal analysis.

Confirm prerequisite setup, variables, input/output paths, execution order, effective modifications and producer/consumer test scope. Distinguish verified production from fresh-workspace reproduction. Task-local execution IDs and a recorded successful output cannot supply missing scripts, temporary inputs or undocumented setup. Resolve conflicting documents against actual build/evidence files; an unrecoverable essential gap makes the candidate unsuitable. Do not fill gaps by copying prose into invented commands.

Recipes remain subordinate to user requirements, current facts and BCLA rules. Image recipes must trace to an official/user Dockerfile; artifact recipes to actual upstream/user build/packaging definitions. A saved Dockerfile is not proof of official origin.

Before executing source steps, apply `fix-pkg-miss` for required outputs lacking a current acquisition conclusion, unless the user explicitly requires that source build. Historical compilation does not prove existing resources are unavailable. Reuse current matching assessments; a validated prebuilt may replace production while retaining packaging/tests. KB absence is not permission to skip acquisition.

Java downloads still require the [native-library check](../fix-pkg-miss/references/java-native.md); preserve verified replacements. Record KB commit, full recipe paths/kinds, assigned outputs, compatibility and accepted differences in decisions/checkpoint. Historical success is not current verification: validate outputs and each actual consumer separately. Keep existing choices on resume unless constraints/evidence change or the user requests refresh. Missing/damaged knowledge falls back to normal analysis.
