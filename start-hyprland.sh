#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
if [ "$(id -u)" -eq 0 ]; then
  echo 'FaraDesk must be launched by the interactive Hyprland user, not root.' >&2
  exit 1
fi
if [ -x /usr/bin/python3 ]; then
  exec /usr/bin/python3 desk.py --backend hyprland "$@"
fi
exec python3 desk.py --backend hyprland "$@"
