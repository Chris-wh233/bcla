# Knowledge identity and reuse

New recipes use `schema_version: 4`, `producer: bcla`, `status: verified`. Their identity is canonical repository + exact requested version + kind + output classification:

```text
mysql/mysql-server/
  index.json
  8.4.0/
    images/
      debian/experience.json
      loongnix/experience.json
    artifacts/
      deb/debian/experience.json
      rpm/loongnix/experience.json
  5.7.39/
    artifacts/generic/glibc/experience.json
```

GitHub paths start at `<owner>/<repo>`; other hosts add `<host>/` before the full repository path. Normalize version characters outside `[A-Za-z0-9._-]` to `_`, reject `.`/`..`, and keep the exact version in metadata. A normalization collision is a conflict, not permission to merge versions. Use lowercase `[a-z][a-z0-9-]*` identifiers for types/variants. Keep one main branch and one index per project, not per task/version/kind.

## Image recipes

`kind: image` lives at `<project>/<version>/images/<variant>`. Variant is the actual final runtime family, not the helper/builder: debian, alpine, loongnix, scratch, etc. Resolve actual build arguments, stage ancestry and runtime evidence. Each image records `runtime_base={family, reference, libc}`; include known digest/distribution versions. Scratch does not prove absence of copied libc. Do not invent missing base facts.

Group accepted targets by runtime family. Each recipe contains only its own image targets, exact accepted Dockerfiles, build/test evidence and necessary dependencies; preserve cross-image relationships. Record the confirmed packaging route when relevant. Different routes in one family are not interchangeable: report incompatible recipes as conflicts rather than overwriting or manufacturing tag suffixes.

## Artifact recipes

`kind: artifact` lives at `<project>/<version>/artifacts/<artifact_type>/<variant>`. Type describes the actual deliverable, such as rpm, deb, generic, binary, library or jar. Variant is an evidence-based compatibility profile, such as debian, loongnix, glibc or musl; use a meaningful qualified name when verified build features produce incompatible outputs. Neither field substitutes for exact `compatibility` metadata: architecture, libc, ABI, distribution/toolchain requirements and relevant build options.

These recipes describe actual production and validation, whether from an artifact task or an image task's intermediate build. Record outputs, effective build/preparation commands, tests, patches and consumers. Download-only resources remain provenance entries, not fabricated source-build recipes. An actually adapted/repacked distribution may have an artifact recipe if its preparation and consumer are verified; describe that method honestly.

Store third-party artifacts under their own repository/version, not the consuming project's identity. Shared artifact recipes are canonical: image and artifact recipes reference them through `dependencies[].recipe`, relative to the referring recipe directory. A reference may cross projects but must stay in the checkout. Record the required outputs and compatibility; consumers still validate integration. Cyclic recipe dependencies are not supported.

Only independently reproducible outputs become shared artifact recipes. A module built solely inside another product, or a historical record missing standalone reproduction context, may remain `kind: dependency` in the owning recipe's flat `dependencies/<name>-<version>/`. Such context notes are not indexed as standalone candidates; references must preserve their parent build context. Do not promote them based only on compilation or a filename.

## Indexes and selection

The global schema 4 index points to project directories. A project index lists both kinds with relative paths, exact version, kind, targets and variant; artifact entries also include artifact_type/compatibility, and route when recorded. Example entries:

```json
[
  {"kind":"image","version":"8.4.0","variant":"debian","path":"8.4.0/images/debian","targets":["server"]},
  {"kind":"artifact","version":"8.4.0","artifact_type":"deb","variant":"debian","path":"8.4.0/artifacts/deb/debian","targets":["server-packages"]}
]
```

Indexes are hints; experience.json and its files are authoritative. Filter repository, kind, selected route, targets and hard compatibility constraints **before** version ranking. Helpers do not determine final runtime or artifact ABI. Image root reuse requires image experience; artifact root reuse requires artifact experience. An image task may explicitly select an artifact recipe for an input, never substitute its success for image acceptance. Cross-kind knowledge may guide analysis without executing it as the wrong task type.

Rank exact commit/version, compatible major/minor, same major, then nearby versions; ties use project-relative path. Check files/entrypoints and runtime/ABI/build options. Only try the best passing candidate for each needed output/compatibility group; a core failure returns to normal analysis, while local differences may be repaired. KB failure is a warning, not a build blocker.

If indexes are stale, scan that project's version `images/*` and `artifacts/*/*` recipe directories, not arbitrary context dependencies. Schema 2/3 recipes remain readable at their original paths; preserve recorded kind, never infer artifact recipes from legacy dependency notes. Reading/generating does not automatically migrate the KB.

## Generation and conflicts

User-requested `gen-experience` follows successful evidence, not the source task's kind alone: an image task may generate image recipes and verified reusable intermediate artifact recipes. Reuse existing compatible artifacts by reference rather than copying their full construction into every image recipe. If standalone evidence is incomplete, keep contextual notes/provenance instead.

Save README, actual build definitions and necessary adaptations; do not invent a separate build for something produced only in a Dockerfile stage. A reusable stage-built artifact recipe may retain that exact stage-based producer and extraction steps when verified. Internal `files.sha256` identifies recipe content; it is not an added build verification step.

Within one identity, identical data is a no-op and complementary compatible targets may merge. Changed commits, conflicting commands/options/outputs or normalized-version collisions require a conflict report and task-local staging, not overwrite. `kb_index.py` validates metadata, saved files and references before rebuilding indexes; it does not prove semantic portability or rerun builds.
