# BCLA task protocol

All tools are supplied by `bcla`. They store facts or run commands and never select the next Skill. The model owns technical judgments and success verification.

## Task selection and checkpoints

Keep the [selected server and instance](architecture.md#服务器路由) with task/execution/file references. Never pass credentials in tool arguments.

Use `task_open(action=create, goal={...}, request_key=..., server_id=..., session_id=...)` to create. Include kind (`image` or `artifact`), repository, requested version, target names, selected packaging route and compatibility constraints; resolve commit when fetched. Artifact targets describe formats/files and required behavior, not a mandatory final image. Older goals without kind are interpreted from recorded requests (historical image tasks stay images). Options may include `release_ci_mode` (manual/auto, default manual) and `kb_publication` (local-commit/push-main, default local-commit). Omit unknown session identity rather than guessing. Reuse creation request_key on a lost response; changed inputs require a new key.

Use `task_open(action=get, task_id=...)` for the current record. `task_open(action=list)` uses explicit session_id or supplied MCP thread metadata; otherwise it returns all tasks. Listing order is creation order (newest first), not last-update order. Never assume a listed task belongs to the current conversation without matching evidence. Task selection follows the invoking Skill.

`task_checkpoint(task_id, expected_revision, changes, note)` is an atomic compare-and-save. Top-level fields replace previous values, except `execution_reviews` merges named reviews. Arrays replace previous values, not append. Reread and merge after REVISION_CONFLICT; do not blindly replay stale arrays.

Writable fields:

| Field | Meaning |
| --- | --- |
| goal | Repository, revision, targets, constraints, options |
| status | ACTIVE, WAITING_FOR_USER, PAUSED, SUCCEEDED, CANCELLED |
| checkpoint | Accomplishments, current problem, important executions, suggested next action |
| waiting | Need, reason, validation, resume_at; optional producer/location/version |
| decisions | Current choices with evidence and reconsideration conditions |
| resources | Concise searches, rejections, accepted artifacts and consumer evidence |
| build_definitions | Official/user source URL/commit/path and original/final file references |
| result | Final artifacts/images, tests, successful executions, accepted files, omissions |
| execution_reviews | Map of finished execution ID to nonempty interpretation text |

Goal changes require an explanatory note; reserve them for factual clarification or explicit user revisions. The store cannot verify user intent.

A WAITING_FOR_USER record requires all four waiting fields above. On valid resumption set status ACTIVE and waiting null together. Pausing or waiting does not stop running processes; inspect and intentionally stop obsolete work before pausing if necessary. SUCCEEDED is the model's recorded conclusion, not a tool-certified state.

If storage fails, report the failure and preserve the intended checkpoint in the response. Do not change technical routes because recording them failed.

## Task working memory

Task-bound responses normally include `context`: goal, revision, status, checkpoint, decisions, resources, waiting, running executions and up to ten unreviewed results. Use `task_context(task_id)` for a fresh summary when needed. For truncated fields or missing detail, use `task_open(get)` for the full record and `task_read` for history. Before replacing arrays, obtain their complete current values.

Each execution captures the task revision at reservation. Interpret finished results with `execution_reviews={"exec-...":"Missing generator binary; reassess output generation"}` and update the relevant task fields in the same checkpoint. Reviews cannot reference another task or a running execution. A changed status/exit/end time makes a result unreviewed again. Reading logs alone does not acknowledge results. Exit zero does not certify artifact validity.

When `legacy_notes_available` is true, recover historical node/path evidence from `task_open(get)` before resuming. Keep these notes read-only; save current facts in task-level fields.

## Environments and execution

Unless using a supplied local image, call `image_pull` and poll `execution_read` to completion. For a local Linux LoongArch64 image, `environment_ensure` creates/reuses a helper with same-path workspace mount, Docker socket and high nofile. Call `environment_bootstrap` for newly created helpers and verify completion before project commands. Adopt supplied running containers without package changes; require the exact workspace path mounted read-write.

environment_exec accepts task_id, environment_id, command, request_key, optional cwd, variables, network_route, direct and timeout_seconds. The shell is `/bin/sh`. It returns immediately with an execution record. Poll execution_read with bounded byte offsets; keep meaningful updates to the user while waiting. Commands can continue across an MCP restart or model turn.

environment_exec and image_pull also accept optional `checkpoint={"expected_revision":N,"changes":{...},"note":"..."}`. The checkpoint and new execution reservation commit in one transaction before launching the process. Invalid updates/conflicts launch nothing. Reusing a request_key returns the original execution and does not reapply the bundled checkpoint. Use task_checkpoint separately for a new decision about an existing execution. If reservation succeeds but process launch is interrupted, recover the existing record and inspect actual processes rather than assuming no side effects.

Choose a stable request_key before submission. Reusing it returns the same execution, even if that execution failed. Use a new key only for an intentional new attempt; the same key with a different command is rejected. A STARTING execution without an eventual worker or an UNKNOWN/TIMED_OUT result needs process inspection, not blind resubmission. Killing the Docker client on timeout cannot guarantee the container process stopped.

Gateway environment_exec and environment_bootstrap accept network_route=default|direct|proxy. Default follows [server policy](proxies.md); direct=true aliases direct. A route change requires a new request_key. Direct masks HTTP/HTTPS/ALL proxy variables, not Git config or daemon routes. Tools do not automatically retry. Never put secrets in commands or variables; execution records are local diagnostic data.

Apply the [file and tool boundaries](architecture.md#文件与工具归属) for helper, service and client operations. Helper Docker client config is isolated from host proxy forwarding.

## Evidence and reads

task_read returns events (after is an event sequence number), environments or execution summaries (after is an offset; use next_offset). limit defaults to 50 records. execution_read returns log slices. These read tools are available during ordinary non-BCLA conversation too.

Use task_file(action=save, name, content) for exact UTF-8 final Dockerfiles, patches or small reports (up to 2 MB). It returns an immutable hash/path reference. Keep binaries and large assets in the workspace or explicit artifact storage and record their paths and provenance. Read saved content using task_file(action=read, name, sha256); internal content hashes do not require extra manual hashing.

Before success, capture files actually used by the successful build, not a reconstructed approximation. Preserve exact workspace content when copying text. Record successful commands, test evidence and image IDs. gen-experience uses these facts and refuses to invent absent evidence.

For image targets, record effective runtime base reference, known digest, family and libc, resolving build arguments and stage inheritance. For artifacts, record accepted output paths, versions, formats, architecture/libc/ABI, producing commands and consumer tests. Helper identity is separate from target compatibility. These result/resources fields support schema 4 [image and artifact recipes](knowledge-layout.md).

Temporary generator changes must be saved before restoration if their outputs are accepted. Reference exact patch/config, producing execution, input commit and artifact in resources; include accepted file and execution references in the final result. A later clean checkout is not reproduction evidence. Before clearing waiting, validate the actual supplied artifact and save that evidence in resources, then return to its consumer. Persistence only checks record structure; these technical judgments belong to the model and Skills.

Data live at BCLA_HOME (default ~/.local/share/bcla). records.sqlite3 transactionally stores tasks/events/environments/executions; tasks/<id>/ contains workspace, accepted files, logs and a runtime lock. Retain the database and task directories together for backup.

## Environment cleanup

Runtime labels managed helpers with `bcla.task=<task_id>` and `bcla.role=helper`. Helper commands receive `BCLA_TASK_ID`. For direct Docker run/create during builds use `--label "bcla.task=$BCLA_TASK_ID" --label bcla.role=temporary`; names are unrestricted. Prefer --rm, explicitly stop background tests and remove extraction containers after use, including on errors. Use supported third-party label options without rewriting upstream workflows. Never label user-owned containers or bake task identity into images.

Use standalone task_checkpoint to enter SUCCEEDED or CANCELLED, never a bundled launch checkpoint. After commit the server stops matching running containers without requesting deletion (--rm may remove them). Check container_stop; errors do not undo the task outcome. Pause, waiting or loss of the Agent connection does not trigger this. Verify independent workloads separately.

Only on explicit request, resolve the task and call environment_cleanup(task_id). Check active workloads first. It stops and removes containers by exact task label, including older helpers without role, excluding adopted containers. Report failures/skips and returned workspace path. Never infer ownership of unlabeled containers. Cleanup is repeatable, preserves workspace, images, volumes and task status. After removal use a new helper name, bootstrap and fresh request keys.
