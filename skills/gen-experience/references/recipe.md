# BCLA recipe format

Use schema 4, `producer: bcla`, `status: verified`, and `kind: image` or `artifact`. Context-only dependency notes may use `kind: dependency`; see [knowledge layout](../../../docs/knowledge-layout.md).

Common fields:

- `repository`, exact `requested_version`, `resolved_commit`.
- `targets`: nonempty unique names of outputs covered here.
- `build`: successful `{cwd, command, environment, execution_id}` entries, with explained reproducible variables instead of ephemeral paths.
- `tests`: actual `{command, execution_id, result: passed}` evidence. State validation limits; do not invent commands from prose.
- `files`: nonempty `{path, sha256}` entries for recipe-relative accepted definitions, patches and documentation; exclude experience.json itself and do not invent mandatory publisher checksums.
- `dependencies`: resource provenance or `{recipe: <relative-directory>, kind, ...consumer requirements}` references. Source-built reusable outputs belong to their own project's artifact recipes; embedded notes stay flat under the owning recipe's dependencies directory.
- `applicability`: files/entrypoints, compatible targets and environment assumptions; `provenance`: task ID/revision and actual production context.
- `route`: confirmed packaging route where relevant.

Image recipes require `variant` (final runtime family) and nonempty `images`. Each image has target, immutable id, architecture loong64/loongarch64, accepted dockerfile path, official/user source and `runtime_base={family, reference, libc}`. Images cover exactly the declared targets and match variant. Store under `<version>/images/<variant>`.

Artifact recipes require `artifact_type`, `variant`, `compatibility={architecture, libc, abi, ...}` and nonempty `artifacts`. Each artifact records target, name, version, source and accepted output identity/location plus relevant production evidence. Output target coverage matches targets; compatibility describes actual native ABI or evidence of architecture independence. No images or mandatory Dockerfile. Store under `<version>/artifacts/<artifact_type>/<variant>`.

An artifact recipe preserves standalone producer and consumer evidence, even if generated from an image task. A final image smoke test alone does not establish an undocumented standalone build. Downloaded resources without production/preparation are provenance, not source recipes.

References may span projects but remain within the checkout, resolve to real recipes and have no cycles. Local execution IDs identify historical evidence, not public URLs; README and files must explain reproduction. Indexes are derived; old schema 2/3 remains readable, while new generation uses schema 4.
