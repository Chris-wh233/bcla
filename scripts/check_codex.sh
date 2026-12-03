#!/usr/bin/env bash

check_codex() {
    local action=$1 codex_path file_type answer
    local hint="PATH=/path/to/codex:\$PATH ./$action.sh"
    codex_path=$(type -P codex) || {
        printf 'Error: codex is not in PATH. Use the real Codex binary:\n  %s\n' "$hint" >&2
        return 1
    }

    if command -v file >/dev/null 2>&1; then
        if ! file_type=$(LC_ALL=C file -L -b --mime-type -- "$codex_path"); then
            printf 'Error: could not inspect %s. Use the real Codex binary:\n  %s\n' "$codex_path" "$hint" >&2
            return 1
        fi
        case "$file_type" in
            application/x-executable|application/x-pie-executable|application/x-mach-binary|application/x-dosexec) return 0 ;;
            *)
                printf 'Error: %s is not a native Codex executable (%s). Scripts/wrappers are not supported.\nUse the real Codex binary:\n  %s\n' "$codex_path" "$file_type" "$hint" >&2
                return 1
                ;;
        esac
    fi

    printf '%s\n' \
        'The install/uninstall script requires the real Codex binary.' \
        'The file tool is unavailable; manually confirm PATH points to the real Codex binary.' >&2
    printf 'Continue? [y/n] ' >&2
    if IFS= read -r answer && [[ "$answer" == y || "$answer" == Y ]]; then
        return 0
    fi
    printf 'Cancelled. Use the real Codex binary:\n  %s\n' "$hint" >&2
    return 1
}
