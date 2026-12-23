#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
if [ -x .venv/bin/python ]; then python=.venv/bin/python; else python=python3; fi
if ! command -v "$python" >/dev/null 2>&1; then
    printf '%s\n' 'Install Python 3.10+ for macOS (python.org), then try again.' >&2
    exit 1
fi
# --help/--version work without optional capture dependencies.
for arg in "$@"; do
    case "$arg" in --help|-h|--version) exec "$python" desk.py --backend macos "$@";; esac
done
if [ "$(uname -s)" != Darwin ]; then
    printf '%s\n' 'start-macos.sh is for macOS Terminal, not Linux or WSL.' >&2
    exit 1
fi
if ! "$python" -c 'import sys; assert sys.version_info >= (3,10); import mss, PIL, Quartz, ApplicationServices' >/dev/null 2>&1; then
    printf '%s\n' 'Missing macOS dependencies. In this directory run:' \
        '  python3 -m venv .venv' \
        '  .venv/bin/python -m pip install -r requirements-native.txt' \
        '  ./start-macos.sh' >&2
    exit 1
fi
exec "$python" desk.py --backend macos "$@"
