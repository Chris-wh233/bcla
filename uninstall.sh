#!/usr/bin/env bash
set -euo pipefail

if [[ $# -eq 1 && ( "$1" == --help || "$1" == -h ) ]]; then
    printf '%s\n' \
        'Usage: uninstall.sh' \
        'Uninstall bcla@bcla-local and remove its Codex installation cache.' \
        'Keep the local marketplace, packages, task records, logs and knowledge base.' \
        'Run as the same user and with the same CODEX_HOME used for installation.'
    exit 0
fi
if [[ $# -ne 0 ]]; then
    printf '%s\n' 'Error: unexpected arguments. Use --help for usage.' >&2
    exit 2
fi
plugin_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "$plugin_root/scripts/check_codex.sh"
check_codex uninstall

codex plugin remove bcla@bcla-local
printf '%s\n' \
    'BCLA uninstalled. Local marketplace, packages and build data were retained.' \
    'Start a new Codex session to stop loading the plugin.'
