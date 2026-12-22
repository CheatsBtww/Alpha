#!/usr/bin/env bash
# Install in the repository's local virtual environment; never use sudo.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

if [[ "$(uname -s)" != Darwin ]]; then
    echo "This script is for macOS. On Windows run Setup.cmd." >&2
    exit 1
fi

if ! command -v python3.12 >/dev/null 2>&1; then
    echo "Install Python 3.12 with Tcl/Tk (python.org), or use Homebrew: brew install python@3.12 python-tk@3.12." >&2
    exit 1
fi
arch="$(uname -m)"
python_arch="$(python3.12 -c 'import platform; print(platform.machine())')"
if [[ "$arch" != "$python_arch" ]] || [[ "$(sysctl -in sysctl.proc_translated 2>/dev/null || true)" == 1 ]]; then
    echo "Use a native Terminal and native Python 3.12 (arm64 on Apple Silicon), not Rosetta." >&2
    exit 1
fi
mac_version="$(sw_vers -productVersion)"
if [[ "${mac_version%%.*}" -lt 14 ]]; then
    echo "The macOS preview targets macOS 14 or newer." >&2
    exit 1
fi
echo "Installing Alpha for $arch on macOS $mac_version"
if ! python3.12 -c 'import tkinter' >/dev/null 2>&1; then
    echo "Python needs Tcl/Tk. Install python-tk@3.12 with Homebrew or the python.org installer." >&2
    exit 1
fi

if [[ ! -x .venv/bin/python ]]; then
    if [[ -e .venv ]]; then
        echo "Existing .venv is not a macOS environment. Rename it and rerun setup." >&2
        exit 1
    fi
    python3.12 -m venv .venv
fi
if ! .venv/bin/python -c 'import sys, platform; assert sys.version_info[:2] == (3, 12) and platform.machine() == sys.argv[1]' "$arch"; then
    echo "The existing .venv uses a different Python/architecture. Rename it and rerun setup." >&2
    exit 1
fi

.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m playwright install --no-shell chromium
.venv/bin/python -m alpha.extension

# Native macOS speech is the default. Kokoro is optional on Mac.
if [[ "${ALPHA_MAC_KOKORO:-0}" == 1 ]]; then
    .venv/bin/python -m pip install kokoro-onnx==0.6.1
    .venv/bin/python -m alpha.voices
fi

.venv/bin/python -c 'import tkinter, numpy, sounddevice, faster_whisper, Quartz, AppKit, lingua, PIL; print("Python imports OK")'
if ! .venv/bin/python -c 'from alpha.config import codex_executable; print(codex_executable())'; then
    echo "Codex is optional for local commands. For AI features install Codex CLI, run codex login, then codex login status."
fi
echo "Ready. Run bash launch_mac.sh"
