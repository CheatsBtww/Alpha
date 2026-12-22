#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
if [[ "$(uname -s)" != Darwin ]]; then
    echo "This script requires macOS." >&2
    exit 1
fi
if [[ ! -x .venv/bin/python ]]; then
    bash setup_mac.sh
fi
exec .venv/bin/python -X utf8 -m alpha
