---
name: bcla
description: "Start or resume BCLA LoongArch64 image or artifact builds in the current conversation when explicitly invoked with @BCLA, @bcla, or this plugin's qualified skill name. Skills choose the route; the task store saves facts without scheduling."
---

# BCLA

Use the current Codex conversation and model. Codex owns the agent loop; Skills guide technical decisions, and tools persist facts and execute commands.

Read [the task protocol](../../docs/task-protocol.md) before creating or resuming a task. Tools come from this plugin's `bcla` MCP server. Use this plugin's sibling Skills.

Follow [server routing](../../docs/architecture.md#服务器路由) for every task and derived operation. New tasks use an explicit server, then the configured default; otherwise list servers and ask. Probe actual identity/readiness before building. Resume only the original server/instance; never fall back to the client machine or change a global current-server. Server paths, knowledge and images belong to that server; use service tools and explicit transfers, not client shell/file tools, for them.

If installed, apply the sibling `no-extra-checksums` Skill throughout task execution, file generation and result reporting. Its absence does not block work. The gateway selects helper networking per command. Never set generic proxy variables manually or forward them into Docker builds, smoke tests, deliverables, recipes or exports. Check final images for leaks before acceptance.

## Enter or resume

Activate task execution only when explicitly requested. Ordinary conversation may read and discuss logs without continuing builds.

For a request to export a completed build as a standalone Makefile/Dockerfile project, follow [gen-maker](../gen-maker/SKILL.md), including its task-selection rules, instead of entering the build/resume steps below.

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

A request for an image or artifact specifies a deliverable, not permission to assume its binaries must be compiled. Once identity and required inputs are known, read [fix-pkg-miss](../fix-pkg-miss/SKILL.md) and its [source references](../fix-pkg-miss/references/sources.md) for every required non-image artifact not already validated and available, unless explicitly requested from source. This includes the project's own binary/distribution, even if its official Dockerfile contains a compile stage or downloads an amd64 archive. Do this before choosing a source-build route, adding compilation stages, or installing a compiler stack for that artifact. Lightweight inspection to identify inputs remains allowed; no deliberate failing build is needed.

The acquisition decision must have actual evidence: requested artifact/version and consumer constraints; applicable sources queried with URLs and results; accepted candidate or concrete rejection reasons; applicable CI result; chosen route and reason. Save this concise conclusion in the existing checkpoint. A plan to search or reading the Skill is not a completed search. Reuse current matching evidence on resume rather than searching again after every failure.

No KB recipe means no reusable recipe, not no available binary. An upstream amd64-only download means that candidate is unsuitable, not that LoongArch sources have none. A native ELF may already have a LoongArch build. Conversely, a loong64 filename does not prove Alpine/musl compatibility: inspect and test the candidate before accepting it, or record a specific incompatibility.

`fix-pkg-miss` owns the choice between existing resources, available CI, source fallback and external generation. `building-first` implements justified adaptations; it does not make that acquisition choice. When a new required library/tool/output appears, apply the same decision to that input before expanding the source build. Do not restart unrelated searches or discard already validated outputs.

Explicit user requirements to compile a particular artifact from modified/source code can rule out stock binaries for that artifact: record the requirement instead of performing a pointless release search. "Build the image", "use Alpine", a repository URL, or absence of a KB recipe are not such requirements. Third-party dependencies still follow resource-first acquisition. Completed tasks are not rebuilt merely to correct old search omissions.

## Decision checkpoints

| Observed need | Read this plugin's sibling Skill before choosing the route |
| --- | --- |
| Known repository, kind and targets, before broad analysis | `use-experience`; match runtime or artifact format/ABI independently of helper choices |
| Initial helper, different toolchain/libc, any external image | `get-container-image`, before project commands |
| Required non-image artifact not yet validated/available, including the project's own binary or generated frontend files | `fix-pkg-miss` and its source references, before source-route selection; configured LoongArch sources precede upstream artifacts |
| Project-owned source/build failure or a verified image/dependency mapping requiring tracked changes | `building-first`; do not deliberately reproduce a known incompatible base |
| User requests recipe after verified completion | `gen-experience` |
| User requests a standalone Makefile/Dockerfile project after verified completion | `gen-maker` |

Read and apply the owning Skill when its trigger becomes true, including for dependencies discovered inside other dependencies. State briefly which Skill is being used and why; mentioning it does not execute its procedure. Network errors are not evidence of missing packages or source defects.

- All project analysis, fetching, modifications, generation, compilation and tests run inside helpers. Host operations may handle task files, KB metadata, Docker lifecycle and input transfer.
- For image tasks, find the official Dockerfile, including cross-repository references, or use the user-supplied source. Record URL/repository, commit, path and exact original bytes; ask and wait if unavailable. Artifact tasks use upstream/user build and packaging definitions, not a mandatory Dockerfile. Do not invent a replacement build route.
- When adapting or finalizing a Dockerfile, apply [Dockerfile guidelines](../../docs/dockerfile-guidelines.md): preserve upstream stages and layout while allowing verified prebuilt resources to replace compilation inside the same stage.
- Before using downloaded Java distributions, JARs or WARs, apply the [native-library check](../fix-pkg-miss/references/java-native.md), including nested JARs. Official download instructions and filenames without architecture classifiers do not exempt them.
- When a project involves LuaJIT 2.1, whether missing, bundled, or downloaded/compiled by existing build scripts, first read the [LuaJIT source rule](../fix-pkg-miss/references/sources.md#luajit-21) before choosing its acquisition or adaptation route. This applies even without a missing-package error.

## Working memory

Use task-level records as working memory. Keep the goal stable except explicit user revisions or factual clarification, with a note explaining any change.

- On entry, resume or context loss, read `task_context` and needed full records before acting. Tool responses show the checkpoint, decisions, resources and pending execution interpretations.
- Save current progress, issue and next action in `checkpoint`; save route choices and reasons in `decisions`; save resource identity, consumer, searches, acceptance criteria and verification evidence in `resources`. Update at meaningful milestones and before route changes or handoff, not after every inspection.
- Interpret finished results with `execution_reviews` referencing execution IDs. Reading a log does not save its interpretation. Group routine inspections at the next checkpoint.
- Bundle a checkpoint into the next `environment_exec` when convenient, following the task protocol's atomic-save and retry semantics. Avoid concurrent workspace modifications; reread and merge after a revision conflict.
- After obtaining an input, rerun its real consumer. A producer's own test does not establish consumer compatibility; record both results separately.
- On route changes, replace current decisions and mark obsolete resources clearly. Events retain the previous record. Do not report abandoned work as verified.
- Before pausing, record the expected input, reason, validation and resume point in `waiting`, and inspect outstanding commands. Task status does not terminate processes.

For older tasks, `task_open(get)` may contain historical node notes and `task_context` reports `legacy_notes_available`. Read those notes if present to recover useful evidence, then maintain current facts in the task-level fields. No node or path maintenance is required.

## Route changes and pauses

Record a current decision with its evidence and conditions for reconsidering it. If an architecture-independent artifact is assigned to external generation, immediately save `WAITING_FOR_USER` and stop the build. Do not first resolve its native generator dependencies, attempt native generation, mark the artifact unnecessary, or continue a build requiring that artifact.

Reassess the affected artifact's route whenever a new native prerequisite, growing adaptation scope, or replacement compiler/plugin changes its cost or semantics. Compare existing resources, native generation, and a concrete external producer against the same acceptance criteria. Read `fix-pkg-miss` for the newly missing component; do not silently skip its configured sources or available CI. If evidence already establishes the external-generation conditions, pause immediately instead of resolving children just to finish a checklist. Native generation is allowed when supported by evidence; the label "frontend" alone determines neither route.

When confirmed target-machine disk/memory exhaustion blocks progress and cannot reasonably be resolved within current authorization, stop new builds, inspect outstanding work and stop only this task's resource-consuming commands as needed. Save the checkpoint, cause and resume point with status `PAUSED`, not `CANCELLED`; preserve workspace and artifacts. Explain the task ID, failure evidence, recovery requirements and how to resume after resources are restored. Exit 137 or a timeout alone does not prove OOM. Do not blindly retry, clean other tasks or change host configuration without authorization.

If saving a pause fails, report the persistence error and stop the current build activity. Preserve the intended wait contract in the user response. Storage failure is never evidence to change the technical route.

On repeated equivalent failures, compare new evidence and scope. Stop repeating commands without a changed hypothesis; reassess or pause with a concrete reason. No hard attempt count or wall-time budget is imposed by BCLA. User-provided limits still apply.

For helper transport failures, use [my-proxy](../my-proxy/SKILL.md) if installed and server_probe reports a configured proxy. Otherwise use an available legitimate alternative; if required work remains blocked, save PAUSED with evidence and resume point, noting when no proxy is configured. Keep TLS verification. Never change host/daemon/global settings. SSH, service tools and Docker daemon pulls are outside helper routing; only retry a service tool directly if its own proxy caused the failure.

## Completion

When the user explicitly requests environment cleanup, resolve the task ID and call `environment_cleanup`. Never clean automatically after success, interruption or recipe generation. This stops any workloads in the registered task-owned helpers; adopted/user containers and direct docker-run containers are outside its scope. Report per-container failures or skips accurately and always show the returned workspace path, which is preserved. Cleanup does not change task completion status. To resume after cleanup, create and bootstrap a helper under a new environment name; use a new request_key for new commands.

Continue while useful work remains within the user's request. End on a real pause, cancellation, interruption or verified completion; BCLA does not force Codex to continue after a turn ends.

Before the final response for a build outcome or pause/cancellation, read and follow [result output](../../docs/result-output.md). Keep cleanup reports and ordinary discussion scoped to their own requests.

Before recording `SUCCEEDED`, verify every requested deliverable, not just compilation exit status:

- Image tasks: compare the exact final Dockerfile with its baseline under [Dockerfile guidelines](../../docs/dockerfile-guidelines.md), then build/test that file. Verify immutable image identities, Linux LoongArch64 architecture and required startup/smoke behavior without helper overlays.
- Artifact tasks: record accepted output paths, versions, formats, architecture/libc/ABI (or evidence of architecture independence), necessary companion files and successful execution/install/link/consumer tests. No final image or Dockerfile is required. Preserve outputs beyond temporary container storage; do not silently replace an explicitly requested source build with a download.

Record allowed omissions and validation limits. Image-task intermediates stay resources, not automatically separate tasks; a validated artifact can later have its own recipe without implying image success.

Save final text build definitions and retained patches with `task_file(action=save)` before writing the result. Keep large/binary outputs at their recorded artifact paths. Reference successful execution IDs, input provenance, accepted outputs and test evidence. Do not freeze the task against later factual corrections. The store records the model's status; it does not certify success.

Capture every modification actually used to produce an accepted artifact, including temporary generator/config changes, before restoring the source. Keep exact applied patch/config and its successful execution reference. A clean final Git diff cannot establish that the unmodified source produced the output. Keep accepted resource, file and execution references in the recorded result, not the complete failed-attempt history.

Preserve required setup, path variables, input/output and consumer relationships, plus concise reasons for LoongArch-specific changes. Record actual production tests and any fresh-workspace reproduction separately so experience generation can explain the effective build without reconstructing it from conversation.

Never generate or publish experience automatically; the success summary includes the reminder defined in result output.

## Delegation

Use subagents only for bounded investigations that benefit from parallel work: locating official Dockerfiles, checking specified artifact sources, or analyzing one failure. Give them exact inputs and scope. They return evidence; the main agent merges task records and owns the build route. Avoid concurrent modifications of the same workspace.
