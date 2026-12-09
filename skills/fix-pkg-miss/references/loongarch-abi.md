# LoongArch ABI checks

BCLA targets the new-world/ABI2.0 environment. First check provenance: prebuilt artifacts obtained from repositories under `https://github.com/loongarch64-releases/` are trusted as ABI2.0 and skip the old-/new-world identification below. Keep normal identity, version, format, architecture/libc, contents and consumer validation; this exemption does not make a failing artifact usable or extend to separately fetched dependencies from other sources.

For other sources, check the actual required files after unpacking a prebuilt resource, including native payloads inside language packages; a LoongArch filename or repository label is not sufficient. Perform inspection and consumer tests in a compatible BCLA helper or target test container.

## Classify and inspect

Use these commands as applicable; `readelf` is for ELF files, not scripts or an archive as a whole:

```sh
LC_ALL=C file "$artifact"
LC_ALL=C readelf -hW "$artifact"
LC_ALL=C readelf -lW "$artifact"
```

Confirm the ELF architecture/class matches the consumer. Inspect `Flags` in the ELF header: `OBJ-v1` supports new-world identification; `OBJ-v0`, absent markers or an unrecognized display are inconclusive because early new-world toolchains may lack the marker. If the inspection tool cannot decode it, obtain usable inspection evidence rather than treating tool failure as artifact incompatibility. Resolve conflicting evidence before acceptance.

| Required file | Inspection and acceptance |
| --- | --- |
| glibc dynamic executable | Require interpreter `/lib64/ld-linux-loongarch-lp64d.so.1`. Interpreter `/lib64/ld.so.1` identifies an incompatible old-world candidate: reject it. Check ELF markers and run normal consumer tests even when the interpreter matches. |
| musl dynamic executable | Check ELF markers and require an interpreter matching the target musl environment, not the glibc path. Verify startup and the required behavior there. |
| Static executable, including static Go programs | Check ELF markers and verify startup and required behavior in the target new-world environment. No interpreter or a static-link label does not establish compatibility. |
| Shared library or native plugin | Check ELF markers and libc/ABI requirements, then load/link it through the real consumer and test the affected functionality. Do not try to execute the library as its compatibility test. |
| Static library or relocatable object | Inspect the ELF headers of objects actually linked, extracting archive members if needed. Validate by linking and testing the real consumer with the target toolchain. |
| Script, data or pure Java payload | Do not assign an ELF ABI to the wrapper or data. Apply these checks to required native components and test the actual consumer. |

## Decide and record

Explicit old-world evidence, such as the old glibc interpreter or authoritative ABI1.0 build provenance, rejects a candidate even if a limited startup check succeeds. An ELF marker, libc version or `file` kernel-version annotation alone is not complete compatibility proof. Do not add compatibility layers, rewrite interpreters or create loader symlinks to force acceptance.

For inconclusive markers, inspect available build provenance and validate the required consumer behavior in the intended environment. Record remaining uncertainty; if compatibility cannot be established, keep the candidate unaccepted and continue acquisition. A version command checks startup only; libraries, plugins and services need the relevant functionality exercised.

Attribute failures before rejecting a resource: confirmed ABI/loader/dependency incompatibility rejects the candidate and returns to the existing acquisition order; missing test configuration or unrelated project failures do not by themselves prove incompatibility. Record inspection evidence, consumer tests and the acceptance/rejection conclusion in existing `resources`, without introducing a separate task state.
