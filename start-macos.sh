#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
if [ "$(uname -s)" != Darwin ]; then
    printf '%s\n' 'start-macos.sh is for macOS Terminal, not Linux or WSL. / Запуск только в Terminal macOS, не Linux или WSL.' >&2
    exit 1
fi
# Prefer the self-contained native executable when provided by a release archive.
if [ -x ./runtime/FaraDesk ]; then
    exec ./runtime/FaraDesk "$@"
fi
# Source ZIP fallback: set up isolated local dependencies on first launch.
python=.venv/bin/python
check_version() { "$1" -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)' >/dev/null 2>&1; }
check_imports() { "$1" -c 'import mss, PIL.Image, Quartz, ApplicationServices, AppKit' >/dev/null 2>&1; }
if [ ! -x "$python" ] || ! check_version "$python"; then
    if ! command -v python3 >/dev/null 2>&1 || ! check_version python3; then
        printf '%s\n' 'Python 3.10+ is required for the source ZIP. Download a native macOS ZIP or install Python from python.org. / Для исходников нужен Python 3.10+. Скачай портативный ZIP или установи Python с python.org.' >&2
        exit 1
    fi
    printf '%s\n' 'Preparing the local FaraDesk Python environment… / Подготовка локального окружения Python…'
    if ! python3 -m venv .venv; then
        printf '%s\n' 'Unable to create .venv. Use a writable extracted folder, or download a native macOS ZIP. / Не удалось создать .venv: проверь права папки или скачай портативный ZIP.' >&2
        exit 1
    fi
fi
# A version/help check must not install optional dependencies.
for arg in "$@"; do
    case "$arg" in --help|-h|--version) exec "$python" desk.py --backend macos "$@";; esac
done
if ! check_imports "$python"; then
    printf '%s\n' 'Installing FaraDesk dependencies locally (first launch; internet is required)… / Установка зависимостей (при первом запуске нужен интернет)…'
    if ! "$python" -m pip install --disable-pip-version-check -r requirements-native.txt; then
        printf '%s\n' 'Dependency installation failed. Check your internet connection, then launch FaraDesk again. No screen access was requested. / Ошибка установки: проверь интернет и повтори запуск. Доступ к экрану не запрашивался.' >&2
        exit 1
    fi
fi
# Recheck with the exact interpreter that will run FaraDesk.
if ! check_imports "$python"; then
    printf '%s\n' 'Installed dependencies could not be imported: / Не удалось импортировать зависимости:' >&2
    "$python" -c 'import mss, PIL.Image, Quartz, ApplicationServices, AppKit' || true
    printf '%s\n' 'Try the native macOS ZIP or install Python 3.12 from python.org and unpack a fresh source ZIP. / Используй портативный ZIP или установи Python 3.12 и распакуй исходники заново.' >&2
    exit 1
fi
exec "$python" desk.py --backend macos "$@"
