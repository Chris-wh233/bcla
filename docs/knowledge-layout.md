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

## Recipe files and readers

Each generated image, artifact or context dependency recipe contains:

| File | Language | Responsibility |
| --- | --- | --- |
| `experience.json` | English keys and authored descriptions | Structured identity, compatibility, build/test facts, dependencies and file references |
| `README.md` | Chinese prose and brief command comments | Human quick-build guide: prerequisites, required inputs, commands, outputs and important limits |
| `recipe.md` | English prose | Model reuse: applicability, input/output relationships, execution order, effective adaptations and validation boundaries |
| Actual build definitions, scripts, patches and small inputs | Preserve source content | Executable implementation shared by both guides |

The three documents describe the same verified build. Keep executable changes in consumed patches, scripts or build definitions, not prose alone. Keep large binaries at recorded artifact locations.

## Image recipes

`kind: image` lives at `<project>/<version>/images/<variant>`. Variant is the actual final runtime family, not the helper/builder: debian, alpine, loongnix, scratch, etc. Resolve actual build arguments, stage ancestry and runtime evidence. Each image records `runtime_base={family, reference, libc}`; include known digest/distribution versions. Scratch does not prove absence of copied libc. Do not invent missing base facts.

Group accepted targets by runtime family. Each recipe contains only its own image targets, exact accepted Dockerfiles, build/test evidence and necessary dependencies; preserve cross-image relationships. Record the confirmed packaging route when relevant. Different routes in one family are not interchangeable: report incompatible recipes as conflicts rather than overwriting or manufacturing tag suffixes.

## Artifact recipes

`kind: artifact` lives at `<project>/<version>/artifacts/<artifact_type>/<variant>`. Type describes the actual deliverable, such as rpm, deb, generic, binary, library or jar. Variant is an evidence-based compatibility profile, such as debian, loongnix, glibc or musl; use a meaningful qualified name when verified build features produce incompatible outputs. Neither field substitutes for exact `compatibility` metadata: architecture, libc, ABI, distribution/toolchain requirements and relevant build options.

These recipes describe actual production and validation, whether from an artifact task or an image task's intermediate build. Record outputs, effective build/preparation commands, tests, patches and consumers. Download-only resources remain provenance entries, not fabricated source-build recipes. An actually adapted/repacked distribution may have an artifact recipe if its preparation and consumer are verified; describe that method honestly.

Store third-party artifacts under their own repository/version, not the consuming project's identity. Shared artifact recipes are canonical: image and artifact recipes reference them through `dependencies[].recipe`, relative to the referring recipe directory. A reference may cross projects but must stay in the checkout. Record the required outputs and compatibility; consumers still validate integration. Cyclic recipe dependencies are not supported.

Only independently reproducible outputs become shared artifact recipes. A module built solely inside another product, or a record missing standalone reproduction context, may remain `kind: dependency` in the owning recipe's flat `dependencies/<name>-<version>/`. Such context notes name the required parent setup in both guides and are not indexed as standalone candidates. Do not promote them based only on compilation or a filename.

## Indexes

The global schema 4 index points to project directories. A project index lists both kinds with relative paths, exact version, kind, targets and variant; artifact entries also include artifact_type/compatibility, and route when recorded. Example entries:

```json
[
  {"kind":"image","version":"8.4.0","variant":"debian","path":"8.4.0/images/debian","targets":["server"]},
  {"kind":"artifact","version":"8.4.0","artifact_type":"deb","variant":"debian","path":"8.4.0/artifacts/deb/debian","targets":["server-packages"]}
]
```

Indexes are derived hints. `experience.json` and its referenced files are authoritative. For selection see [use-experience](../skills/use-experience/SKILL.md); for writing and conflicts see [gen-experience](../skills/gen-experience/SKILL.md).
