# Result output

Use this format for the closing summary of a BCLA build, pause/cancellation or generation operation, not ordinary discussion or progress updates. Report actual outcomes from task/execution evidence; this document controls presentation, not task state or execution.

Use one item per line: **Chinese label:** normal text, with Markdown links or code formatting for paths/references. No tables, ANSI colors, empty fields, package inventories or failed-attempt history. Multiple outputs/options may use continuation lines. Omit optional items without relevant facts. Usually the summary is the whole final response; put indispensable usage/build-order instructions before it without repeating its fields.

## Build tasks

The first summary line is `任务状态：` with the mapping below. Bold labels in the actual response; templates show content only. Use recorded paths, never construct a workspace path from an assumed layout. For remote tasks identify the server_id alongside paths/local image references; do not imply remote paths or images belong to the Agent machine. A workspace path normally identifies the task; add an explicit task ID only when needed to disambiguate or when no workspace is available.

### SUCCEEDED: 完成

```text
任务状态：完成
交付物：<image tags and local-only/unpublished or actual publication status; artifact path/directory>
验证：<key checks actually passed>
限制：<build-induced omissions or important verification gaps; omit if none>
后续：可使用 @BCLA $bcla:gen-experience 为本任务生成构建经验。
工作空间：<absolute path>
```

List all requested deliverables. Link a single artifact directly; use directories with necessary names for multiple files. Keep the experience reminder brief and before the last workspace line; never generate automatically. Smoke tests do not imply full integration coverage.

### PAUSED: 暂停

```text
任务状态：暂停
原因：<user request, confirmed resource exhaustion, unresolved failure, or other concrete cause>
进度：已完成 <work>；当前停在 <step>，用于 <purpose>。
恢复：<requirements and how to continue; for a user pause, request continuation of this task>
工作空间：<absolute path>
```

Summarize progress, not the troubleshooting chronology. Do not invent a BCLA budget; user-provided limits still apply.

### CANCELLED: 取消

```text
任务状态：取消
工作空间：<absolute path>（已保留）
```

An explicit temporary stop is a pause, not cancellation. Neither status implies cleanup.

### WAITING_FOR_USER: 等待用户

For a decision:

```text
任务状态：等待用户
请选择 <decision>：
A. <supported option and brief difference>（建议）
B. <supported option and brief difference>
也可说明其他选择。
```

Mark a recommendation only when evidence supports it. Do not add workspace or unrelated summary fields. Save the options and resume point before asking; a custom choice must still satisfy task constraints, not silently change them.

For an artifact, environment or other input:

```text
任务状态：等待用户
需要：<exact input/version/format/capabilities; concrete producer suggestion if available>
恢复：准备完成后，提供 <valid path/image reference/environment details>，并要求继续本任务。
```

Do not imply users must build an input themselves if a suitable existing one can be supplied. Validate the response before resuming, as required by the task protocol.

## Generation operations

Report the operation's result, not a new state for the original build. Do not pause/cancel a successful build because generation failed.

### Experience

```text
经验生成：完成
保存位置：<recipe directories, with necessary shared recipe references>
验证：<recipe/index checks actually performed>
提交：<local commit or pending/no-change state; pushed or not pushed>
```

For partial/failed generation use `经验生成：未完成`, give `原因：` and necessary next action, plus a staging path if one exists. Files written without the required commit are not a fully completed operation; distinguish preserved files from committed/published recipes. An identical existing recipe may be reported as complete with no changes, not as a new commit.

### Flat project

```text
扁平项目生成：完成
保存位置：<export directory; independent child projects if present>
验证：<static/preparation/dry-run or authorized real-build results>
限制：<unresolved prerequisites or important verification gaps; omit if none>
```

For an incomplete export use `扁平项目生成：未完成`, give `原因：` and the necessary next action, retaining any staging/output location. Do not equate the original build's success or a make dry run with a real build of the exported project.

## Truthfulness exceptions

- On pause, cancellation or waiting, if task work is still running or its stop state is unknown, add `后台执行：` before the workspace line, or after the wait request. Report what remains or could not be confirmed; do not infer process termination from task status. Do not invent stopped/completed states after a forced interruption that left no opportunity to check.
- If persistence fails, add `记录保存：未成功；<failure and intended checkpoint/resume information>`. Distinguish the actual execution outcome from the unsaved intended status; never claim the saved state changed.
- If automatic stopping failed or is unconfirmed, add `环境提示：` before the workspace line with the issue and next action. Preserve the actual task outcome; avoid duplicating background details.
- Never claim cleanup or publication without evidence. Necessary failure details override brevity; otherwise keep technical evidence and internal execution IDs in task records rather than the closing summary.
