"""Backend tool contracts shared with the routing gateway."""

from protocol import schema, STRING, OBJECT, INTEGER, BOOLEAN, TASK


TOOLS = [
    ("server_info", "Read BCLA instance identity, API version, paths and Docker readiness. No ABI installation check.", schema({})),
    ("service_file", "Operate on server-local UTF-8 files, not client paths. Writes exclude task records and accepted evidence. Project edits belong in helpers.",
     schema(dict(action={"enum": ["stat", "list", "read", "write", "mkdir"]}, path=STRING, content=STRING, overwrite=BOOLEAN, limit=INTEGER), ["action", "path"])),
    ("service_exec", "Asynchronous server metadata/knowledge/export operation. Not a build shell. BCLA_PLUGIN_ROOT identifies shared scripts. Poll execution_read.",
     schema(dict(**TASK, command=STRING, purpose={"enum": ["metadata", "knowledge", "export"]}, request_key=STRING, cwd=STRING, timeout_seconds=INTEGER),
            ["task_id", "command", "purpose", "request_key"])),
    ("environment_cleanup", "Only on explicit user request: stop and remove task-labeled helper and temporary containers. Excludes adopted containers. Preserves workspace, images and volumes; returns per-container results and workspace path. Does not change task status.",
     schema(TASK, ["task_id"])),
    ("task_open", "Create, read, or list BCLA tasks. Never selects a task automatically.",
     schema(dict(action={"enum": ["create", "get", "list"]}, task_id=STRING, goal=OBJECT, session_id=STRING, request_key=STRING), ["action"])),
    ("task_checkpoint", "Save decisions with revision checking. Entering SUCCEEDED or CANCELLED stops task-labeled containers; check container_stop for failures. execution_reviews maps finished execution IDs to interpretations. Other fields replace.",
     schema(dict(**TASK, expected_revision=INTEGER, changes=OBJECT, note=STRING), ["task_id", "expected_revision", "changes"])),
    ("task_context", "Read goal, checkpoint, decisions, resources and unreviewed execution reminders. No mutation or scheduling; use on resume and after context loss.",
     schema(TASK, ["task_id"])),
    ("task_read", "Read events, environment records, or execution summaries; no task mutation.",
     schema(dict(**TASK, kind={"enum": ["events", "environments", "executions"]}, after=INTEGER, limit=INTEGER), ["task_id", "kind"])),
    ("task_file", "Save exact final text as immutable content-addressed evidence, or read an existing accepted file.",
     schema(dict(**TASK, action={"enum": ["save", "read"]}, name=STRING, content=STRING, sha256=STRING), ["task_id", "action", "name"])),
    ("image_pull", "Start a recoverable asynchronous Docker pull for linux/loong64. Poll execution_read; image existence and source selection remain model responsibilities.",
     schema(dict(**TASK, image=STRING, request_key=STRING, checkpoint=OBJECT), ["task_id", "image", "request_key"])),
    ("environment_ensure", "Create/reuse a helper from a locally available LoongArch image. Mounts workspace and Docker socket, sets high nofile. Then call environment_bootstrap for new helpers. BCLA_TASK_ID is provided on exec. Label direct docker run/create with bcla.task=$BCLA_TASK_ID and bcla.role=temporary. variables are transient exec overlays; never supply secrets.",
     schema(dict(**TASK, name=STRING, image=STRING, variables=OBJECT, container=STRING), ["task_id", "name", "image"])),
    ("environment_bootstrap", "Asynchronously install git, ca-certificates, curl and docker-cli; apt/apk helpers also receive ripgrep. Poll exit status before use. No daemon/buildx/compose packages.",
     schema(dict(**TASK, environment_id=STRING, request_key=STRING, direct=BOOLEAN, variables=OBJECT), ["task_id", "environment_id", "request_key"])),
    ("environment_exec", "Run asynchronously with the task revision recorded. Optional checkpoint {expected_revision,changes,note} commits before launch. Reuse request_key to recover, new key to retry.",
     schema(dict(**TASK, environment_id=STRING, command=STRING, request_key=STRING, cwd=STRING,
                 variables=OBJECT, direct=BOOLEAN, timeout_seconds=INTEGER, checkpoint=OBJECT), ["task_id", "environment_id", "command", "request_key"])),
    ("execution_read", "Read execution status and bounded log bytes. A client timeout does not prove a container command stopped. offset and next_offset are byte offsets.",
     schema(dict(**TASK, execution_id=STRING, offset=INTEGER, limit=INTEGER), ["task_id", "execution_id"])),
]
