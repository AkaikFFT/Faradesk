#!/bin/sh
# Double-click in Finder to start in a local Terminal session.
cd -- "$(dirname -- "$0")" || exit 1
exec /bin/sh ./start-macos.sh "$@"
