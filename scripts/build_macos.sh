#!/bin/bash
# Run only on a native macOS runner. Produces a standalone, console-based
# distribution (no Python installation by the user; no TCC bypass).
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "$(uname -s)" == Darwin ]] || { echo "A native macOS builder is required." >&2; exit 1; }
python="${PYTHON:-python3}"
"$python" -m pip install -r requirements-native.txt 'pyinstaller>=6.15,<7'
arch="$(uname -m)"
version="$("$python" desk.py --version | awk '{print $NF}')"
mkdir -p dist
bundle="dist/FaraDesk-v$version-macOS-$arch"
mkdir -p "$bundle/runtime"
"$python" -m PyInstaller --noconfirm --clean --console --onedir \
  --name FaraDesk --paths . --add-data "$PWD/web:web" --hidden-import mss.darwin \
  --distpath "$bundle/runtime" --workpath "$bundle/build" \
  --specpath "$bundle" scripts/macos_entry.py
# Flatten the one-directory bundle to match launcher lookup.
mv "$bundle/runtime/FaraDesk" "$bundle/runtime-app"
rmdir "$bundle/runtime"
mv "$bundle/runtime-app" "$bundle/runtime"
rm -rf "$bundle/build" "$bundle/FaraDesk.spec"
cp start-macos.sh start-macos.command LICENSE "$bundle/"
cp docs/quickstart/macOS.md "$bundle/README.md"
chmod +x "$bundle/start-macos.sh" "$bundle/start-macos.command"
"$python" scripts/smoke_portable.py "$bundle/runtime/FaraDesk"
"$bundle/start-macos.sh" --version
# Archive with mode bits so Finder can open the .command launcher.
ditto -c -k --keepParent "$bundle" "$bundle.zip"
unzip -t "$bundle.zip"

# Exercise the exact downloaded ZIP, including executable mode bits and symlinks.
check_dir="$(mktemp -d)"
trap 'rm -rf "$check_dir"' EXIT
ditto -x -k "$bundle.zip" "$check_dir"
unpacked="$check_dir/$(basename "$bundle")"
test -x "$unpacked/start-macos.command"
"$python" scripts/smoke_portable.py "$unpacked/runtime/FaraDesk"
"$unpacked/start-macos.command" --version
