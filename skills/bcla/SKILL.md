---
name: bcla
description: "Start or resume BCLA LoongArch64 image or artifact builds in the current conversation when the user explicitly invokes BCLA. Skills choose the route; the task store saves facts without scheduling."
---

# BCLA

Use the current Agent conversation and model. The Agent owns the agent loop; Skills guide technical decisions, and tools persist facts and execute commands.

Use this plugin's MCP tools and sibling Skills. Before creating or resuming a task, apply [task selection and checkpoints](../../docs/task-protocol.md#task-selection-and-checkpoints); consult other protocol sections as needed.

Reapply static rules at every trigger, including nested dependencies. Reuse complete, current guidance in context; load only missing, changed or uncertain sections, including after context loss. Links identify the governing guidance, not a requirement to reopen files. Never substitute remembered rules for fresh task state, resource evidence or checks of changed inputs.

Follow [server routing](../../docs/architecture.md#服务器路由) for every task and derived operation. New tasks use an explicit server, then the configured default; otherwise list servers and ask. Probe actual identity/readiness before building. Resume only the original server/instance; never fall back to the client machine or change a global current-server. Server paths, knowledge and images belong to that server; use service tools and explicit transfers, not client shell/file tools, for them.

If installed, apply the sibling `no-extra-checksums` Skill throughout task execution, file generation and result reporting. Its absence does not block work. The gateway selects helper networking per command. Never set generic proxy variables manually or forward them into Docker builds, smoke tests, deliverables, recipes or exports. Check final images for leaks before acceptance.

## Enter or resume

Activate task execution only when explicitly requested. Ordinary conversation may read and discuss logs without continuing builds.

For an explicit request to generate experience, follow [gen-experience](../gen-experience/SKILL.md) instead of starting a build. For a request to export a completed build as a standalone Makefile/Dockerfile project, follow [gen-maker](../gen-maker/SKILL.md), including its task-selection rules, instead of entering the build/resume steps below.

1. Read the selected task or list tasks for the actual session identity when available. Do not fabricate a thread ID. If multiple tasks could match, ask for the task ID; never silently select the newest global task.
2. For a new task, establish canonical repository, requested revision, `goal.kind` (`image` or `artifact`), targets, output format/compatibility constraints and supplied build source/environment. Existing tasks without kind remain image tasks unless the recorded request clearly says otherwise. Resolve ambiguity before costly work; persist with `task_open(action=create)`.
3. For a waiting task, validate the user's response against its wait contract. For artifact inputs, check that the supplied path exists and meets version, format, completeness and architecture requirements, then copy validated inputs into the task workspace. Missing or invalid inputs leave the task waiting; "continue" alone does not satisfy a pending choice or artifact requirement.
4. If the user reports that a recorded manual CI cannot produce the requested version, record that evidence and resume the source fallback under `fix-pkg-miss`. Do not repeat the same CI recommendation.
5. Resume interrupted commands by reading their execution records and container state. Do not rerun a still-running command or an UNKNOWN/TIMED_OUT execution without determining whether the container workload remains active.

## Confirm the build route

During initial analysis, inspect the requested version's upstream documentation and build/packaging entrypoints, plus Dockerfiles for image tasks. If multiple supported output formats or artifact-to-image routes fit the task and the user has not selected one, save `WAITING_FOR_USER` with the options, brief differences and resume point, then ask the user to choose. A supplied build definition or explicit constraints may already determine a single route; helper images and KB availability do not establish user preference. Do not invent packaging routes.

Record the selected route in task constraints before acquisition/build execution; changing it requires user agreement. Resource-first acquisition still applies within that route: choosing a package format does not require compiling it.

## Decide acquisition before construction

Users may explicitly skip knowledge-base, prebuilt-artifact or CI searches, individually or all together, for the task or specified inputs. Record the scope in task constraints and honor it throughout the task, including newly discovered dependencies within that scope; mark omitted searches as user-skipped, not absent. This overrides the corresponding search requirements below and in sibling Skills, not necessary source/build inspection, image lookup, compatibility/ABI checks, validation or user-decision pauses.

Before choosing compilation, adding a build stage or installing a compiler stack, apply [fix-pkg-miss](../fix-pkg-miss/SKILL.md) and the applicable [sources](../fix-pkg-miss/references/sources.md) to each unresolved non-image input. Include the project's own distribution even when upstream compiles it or downloads an amd64 archive. Lightweight inspection is enough to trigger acquisition; do not force a failed build.

Save the acquisition conclusion and evidence in the checkpoint before compilation. Reuse matching assessments on resume; a plan, a KB miss or an incompatible upstream archive is not evidence that other sources lack usable artifacts.

Apply the same decision independently to new dependencies at every depth. `fix-pkg-miss` chooses acquisition; `building-first` implements justified adaptations. Do not restart unrelated searches or discard verified outputs.

An explicit source-build requirement settles acquisition only for the named artifact. Record it instead of searching for stock substitutes. An image request, Alpine constraint or repository URL alone does not qualify. Do not rebuild completed tasks merely to correct historical search omissions.

## Decision checkpoints

| Observed need | Apply before choosing the route |
| --- | --- |
| Known repository, kind and targets, before broad analysis | `use-experience`; match runtime or artifact format/ABI independently of helper choices |
| Initial helper, different toolchain/libc, any external image | `get-container-image`, before project commands |
| Unresolved non-image input, including generated frontend files | `fix-pkg-miss`; configured LoongArch sources precede upstream artifacts |
| Project-owned source/build failure or a verified image/dependency mapping requiring tracked changes | `building-first`; do not deliberately reproduce a known incompatible base |
| User requests recipe after verified completion | `gen-experience` |
| User requests a standalone Makefile/Dockerfile project after verified completion | `gen-maker` |

Briefly identify the applicable Skill and why. Naming it does not perform its checks. Network errors do not prove missing packages or source defects.

- For every container created directly during a build (including tests and extraction), pass `--label "bcla.task=$BCLA_TASK_ID" --label bcla.role=temporary` in helpers. Follow [container lifecycle](../../docs/task-protocol.md#environment-cleanup); remove temporary containers after use.
- All project analysis, fetching, modifications, generation, compilation and tests run inside helpers. Host operations may handle task files, KB metadata, Docker lifecycle and input transfer.
- For image tasks, find the official Dockerfile, including cross-repository references, or use the user-supplied source. Record URL/repository, commit, path and exact original bytes; ask and wait if unavailable. Artifact tasks use upstream/user build and packaging definitions, not a mandatory Dockerfile. Do not invent a replacement build route.
- When adapting or finalizing a Dockerfile, apply [Dockerfile guidelines](../../docs/dockerfile-guidelines.md): preserve upstream stages and layout while allowing verified prebuilt resources to replace compilation inside the same stage.
- Before using downloaded Java distributions, JARs or WARs, apply the [native-library check](../fix-pkg-miss/references/java-native.md), including nested JARs. Official download instructions and filenames without architecture classifiers do not exempt them.
- When a project involves LuaJIT 2.1, whether missing, bundled, or downloaded/compiled by existing build scripts, first read the [LuaJIT source rule](../fix-pkg-miss/references/sources.md#luajit-21) before choosing its acquisition or adaptation route. This applies even without a missing-package error.

## Working memory

Use task-level records as working memory. Keep the goal stable except explicit user revisions or factual clarification, with a note explaining any change.

- Use the latest matching task response's `context`. On resume or context loss obtain fresh state; call `task_context` only if not already supplied. Fetch [full records](../../docs/task-protocol.md#task-working-memory) for missing or truncated facts before acting.
- Save progress and next action in `checkpoint`, choices in `decisions` and acquisition/consumer evidence in `resources` at milestones, route changes and handoff, not after every inspection.
- Interpret finished results with `execution_reviews` referencing execution IDs. Reading a log does not save its interpretation. Group routine inspections at the next checkpoint.
- Bundle a checkpoint into the next `environment_exec` when convenient, following the task protocol's atomic-save and retry semantics. Avoid concurrent workspace modifications; reread and merge after a revision conflict.
- After obtaining an input, rerun its real consumer. A producer's own test does not establish consumer compatibility; record both results separately.
- On route changes, replace current decisions and mark obsolete resources clearly. Events retain the previous record. Do not report abandoned work as verified.
- Inspect outstanding commands before stopping; status alone does not stop them. For user input, save the [waiting contract](../../docs/task-protocol.md#task-selection-and-checkpoints).

If `legacy_notes_available` is true, recover relevant historical facts via `task_open(get)` before resuming.

## Route changes and pauses

Record a current decision with its evidence and conditions for reconsidering it. If an architecture-independent artifact is assigned to external generation, immediately save `WAITING_FOR_USER` and stop the build. Do not first resolve its native generator dependencies, attempt native generation, mark the artifact unnecessary, or continue a build requiring that artifact.

Reassess the parent when native prerequisites, growing adaptation scope or compiler/plugin substitutions change feasibility. Compare existing resources, native generation and concrete external production under the same acceptance criteria. Apply `fix-pkg-miss` to new blockers unless external generation is already justified; then pause immediately. A frontend label alone determines neither route.

When confirmed target-machine disk/memory exhaustion blocks progress and cannot reasonably be resolved within current authorization, stop new builds, inspect outstanding work and stop only this task's resource-consuming commands as needed. Save the checkpoint, cause and resume point with status `PAUSED`, not `CANCELLED`; preserve workspace and artifacts. Explain the task ID, failure evidence, recovery requirements and how to resume after resources are restored. Exit 137 or a timeout alone does not prove OOM. Do not blindly retry, clean other tasks or change host configuration without authorization.

If saving a pause fails, report the persistence error and stop the current build activity. Preserve the intended wait contract in the user response. Storage failure is never evidence to change the technical route.

On repeated equivalent failures, compare new evidence and scope. Stop repeating commands without a changed hypothesis; reassess or pause with a concrete reason. No hard attempt count or wall-time budget is imposed by BCLA. User-provided limits still apply.

For helper transport failures, use [my-proxy](../my-proxy/SKILL.md) if installed and server_probe reports a configured proxy. Otherwise use an available legitimate alternative; if required work remains blocked, save PAUSED with evidence and resume point, noting when no proxy is configured. Keep TLS verification. Never change host/daemon/global settings. SSH, service tools and Docker daemon pulls are outside helper routing; only retry a service tool directly if its own proxy caused the failure.

## Completion

Finish required work before success. Use a standalone `task_checkpoint` for success or explicit cancellation; check `container_stop` for failures. Pause/wait preserves helpers. Only call [environment cleanup](../../docs/task-protocol.md#environment-cleanup) on explicit request.

Continue while useful work remains within the user's request. End on a real pause, cancellation, interruption or verified completion; BCLA does not force Agent to continue after a turn ends.

For build outcomes use [result output](../../docs/result-output.md): common rules, matching build status and truthfulness exceptions. Keep cleanup and ordinary discussion separate.

Before recording `SUCCEEDED`, verify every requested deliverable, not just compilation exit status:

- Image tasks: compare the exact final Dockerfile with its baseline under [Dockerfile guidelines](../../docs/dockerfile-guidelines.md), then build/test that file. Verify immutable image identities, Linux LoongArch64 architecture and required startup/smoke behavior without helper overlays.
- Artifact tasks: record accepted output paths, versions, formats, architecture/libc/ABI (or evidence of architecture independence), necessary companion files and successful execution/install/link/consumer tests. No final image or Dockerfile is required. Preserve outputs beyond temporary container storage; do not silently replace an explicitly requested source build with a download.

Record allowed omissions and validation limits. Image-task intermediates stay resources, not automatically separate tasks; a validated artifact can later have its own recipe without implying image success.

Before success, [save exact evidence](../../docs/task-protocol.md#evidence-and-reads): final definitions, patches, successful execution IDs, provenance, outputs and tests. The store records your conclusion, not certification; allow factual corrections.

Capture temporary generator/config changes before restoration and link them to the producing execution and accepted output. A clean checkout is not proof of the successful build. Exclude failed attempts from the result.

Preserve required setup, path variables, input/output and consumer relationships, plus concise reasons for LoongArch-specific changes. Record actual production tests and any fresh-workspace reproduction separately so experience generation can explain the effective build without reconstructing it from conversation.

Never generate or publish experience automatically; the success summary includes the reminder defined in result output.

## Delegation

Use subagents only for bounded investigations that benefit from parallel work: locating official Dockerfiles, checking specified artifact sources, or analyzing one failure. Give them exact inputs and scope. They return evidence; the main agent merges task records and owns the build route. Avoid concurrent modifications of the same workspace.
