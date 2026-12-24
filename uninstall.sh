#!/usr/bin/env bash
set -euo pipefail

if [[ $# -eq 1 && ( "$1" == --help || "$1" == -h ) ]]; then
    printf '%s\n' \
        'Usage: uninstall.sh [--home DIR]' \
        'Remove bcla@bcla-local, its marketplace and installed packages.' \
        'Use the installation --home (default: BCLA_HOME or ~/.local/share/bcla).' \
        'Keep connection settings, task records, logs and knowledge base.' \
        'Run as the same user and with the same CODEX_HOME used for installation.'
    exit 0
fi
if [[ $# -ne 0 && !( $# -eq 2 && "$1" == --home && -n "$2" ) ]]; then
    printf '%s\n' 'Error: unexpected arguments. Use --help for usage.' >&2
    exit 2
fi
plugin_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "$plugin_root/scripts/check_codex.sh"
check_codex uninstall

python3 "$plugin_root/scripts/uninstall.py" "$@"
printf '%s\n' \
    'BCLA uninstalled. Connection settings and build data were retained.' \
    'Start a new Codex session to stop loading the plugin.'
