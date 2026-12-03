# Dockerfile adaptation and export

Use the exact official or user-supplied Dockerfile for the requested version and variant as the baseline. Preserve its stage structure/names, stage transfers, instruction order, variable names, comments, indentation and line wrapping wherever compatible with the accepted resource route. Do not reformat, regroup RUN commands or redesign stages for personal preference. Update comments made inaccurate by an adaptation.

Resource-first acquisition still applies, including to artifacts compiled by upstream stages. If `fix-pkg-miss` finds a compatible prebuilt output and the real consumer validates it, retain the producing stage and replace its compilation with acquisition of that output. Preserve the paths expected by later stages. Remove only now-unused source inputs, compiler packages and commands in that stage; do not retain them as decoration. Keep compilation in the stage when it remains the justified route.

For upstream downloads, package installs or context copies with no compatible LoongArch output, obtain the needed resource through `fix-pkg-miss`. A separately built or user-generated output may be copied locally into the corresponding stage. Preserve system-package installation when compatible packages exist. Do not turn package installation into arbitrary archive extraction without preserving required runtime files and setup.

Make broader changes only when concrete compatibility, functionality or export constraints require them. Record the reason and verification in existing task decisions/build definitions. A major change need not trigger user approval unless it changes the requested version, features, deliverables or confirmed route. Preserve the authentic baseline even when the successful adaptation differs substantially.

Before task success, compare the final Dockerfile against that baseline, remove trial-only commands and complete any intended formatting cleanup. Build and test using this exact final file and its actual arguments/inputs, then save it as accepted evidence. Later edits are not covered by an earlier build's success.

## Export with gen-maker

Follow [gen-maker](../skills/gen-maker/SKILL.md#decide-what-belongs-in-the-project) for export comparison, provenance-based download/COPY selection and the Java distribution exception. These export rules do not relax the build task's official/user Dockerfile requirement.
