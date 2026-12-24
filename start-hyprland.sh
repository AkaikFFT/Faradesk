#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
if [ -x /usr/bin/python3 ]; then
  exec /usr/bin/python3 linux_bootstrap.py hyprland "$@"
fi
if command -v python3 >/dev/null 2>&1; then
  exec python3 linux_bootstrap.py hyprland "$@"
fi
printf '%s\n' 'Python 3 required / Требуется Python 3. Ubuntu: sudo apt install python3 / Arch: sudo pacman -S --needed python' >&2
exit 1
