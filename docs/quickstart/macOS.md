# FaraDesk 1.0.4 — macOS

При запуске выберите 1 — English или 2 — Русский. / On startup choose 1 — English or 2 — Russian. Use `--lang en` or `--lang ru` to skip this prompt.

1. Скачайте архив arm64 (Apple Silicon) либо x86_64 (Intel), распакуйте целиком, не удаляйте runtime.
2. Дважды нажмите `start-macos.command` или запустите `bash start-macos.sh` из этой папки в Terminal. В портативной сборке Python и библиотеки включены; ручной pip не нужен.
3. Разрешите приложению захват экрана и управление в «Конфиденциальность и безопасность» macOS (Screen Recording, Accessibility). Перезапустите, если система попросит. Сборка не нотарифицирована Apple; возможны системные предупреждения. Не отключайте защитные механизмы.
4. Откройте указанный localhost в локальном Codex Browser, введите код, нажмите «Подключить экран». Подтвердите Y + Enter в локальном терминале.
5. Отключите сеанс или нажмите Ctrl+C.

Исходники требуют Python 3.10+; запуск автоматически создаст локальное .venv и скачает зависимости при необходимости. Реальный захват и ввод — экспериментально.

**English:** Choose arm64 for Apple Silicon, x86_64 for Intel. Extract fully, keep runtime, double-click start-macos.command or run bash start-macos.sh. The portable builds include Python and dependencies. Grant Screen Recording and Accessibility in System Settings; relaunch if required. Builds are not Apple-notarized; OS warnings are possible. Do not disable security protection. Pair in local Codex Browser, click Connect screen, approve Y + Enter. Source checkout bootstrap requires Python 3.10+ and internet for first-run setup. Native interactive desktop operation is experimental.
