# FaraDesk 1.0.1 — macOS

**Нативный macOS-запуск.** GNOME и Wayland не нужны.

1. Установите [Python 3.10+](https://www.python.org/downloads/macos/). В Terminal откройте распакованную папку.
2. Выполните:
   ```bash
   python3 -m venv .venv
   .venv/bin/python -m pip install -r requirements-native.txt
   bash start-macos.sh
   ```
3. В системных настройках Privacy & Security разрешите Screen Recording (захват экрана) и Accessibility (управление) для Terminal/Python. При необходимости перезапустите.
4. Откройте Dot → Codex Browser на том же Mac → http://127.0.0.1:8765. Введите код, нажмите «Подключить экран» и подтвердите запрос Y + Enter в локальном Terminal. По окончании отключите сеанс.

**English:** Install Python 3.10+, create the private venv, install dependencies, and run `bash start-macos.sh`. Grant Screen Recording and Accessibility to the actual host, then quit/relaunch if requested. Open the localhost URL and pair in Codex Browser, click Connect screen, approve with Y + Enter in Terminal.

Experimental adapter; automated tests are not proof of interactive desktop support. No permission bypass.

[Full platform guide](docs/GUIDE.platforms.md) · [Project documentation](README.all-platforms.md)
