# FaraDesk

![FaraDesk — Твой рабочий стол в браузере Codex / Your desktop in Codex Browser](docs/assets/faradesk-sakura-motion.gif)

![FaraDesk 1.0.4](https://img.shields.io/badge/version-1.0.4-86caa8)
![Python 3](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![Ubuntu Wayland](https://img.shields.io/badge/Ubuntu_GNOME_Wayland-verified-5865F2)
![Windows / macOS](https://img.shields.io/badge/Windows_%2F_macOS-native_experimental-BA8141)
![Hyprland](https://img.shields.io/badge/Hyprland-experimental-BA8141)
[![MIT](https://img.shields.io/badge/license-MIT-2ea44f)](LICENSE)

[Русский](#русский) · [English](#english)


> **RU:** FaraDesk работает с ChatGPT Dot через браузер Codex. Сам локальный сервер, передача изображения и ввод не выполняют запросов к ChatGPT API и не расходуют лимит сообщений ChatGPT. Использование Dot/Codex регулируется лимитами аккаунта.
>
> **EN:** FaraDesk works with ChatGPT Dot through Codex Browser. Local screen streaming and input do not make ChatGPT API requests or consume ChatGPT message allowance. Dot/Codex usage remains subject to your account’s applicable limits.

## Русский

### О проекте

**FaraDesk** — лёгкий транслятор рабочего стола с двусторонним управлением. Он передаёт изображение монитора во встроенный браузер Codex и возвращает команды мыши и клавиатуры на компьютер. Сервер работает локально; интерфейс открывается в Codex Browser. Другие совместимые браузеры можно подключать с разрешения владельца.

| Система | Запуск | Статус |
|---|---|---|
| Ubuntu GNOME Wayland | `start.sh` | Проверено на реальном рабочем столе |
| Windows 10/11 x64 | `start-windows.bat` | Портативная сборка и CI; реальный захват/ввод экспериментальны |
| macOS Intel / Apple Silicon | `start-macos.command` | Портативные сборки и CI; реальный захват/ввод экспериментальны |
| Linux Hyprland (Wayland) | `start-hyprland.sh` | Экспериментально, на реальном рабочем столе не проверено |

### Возможности

- Экран почти на всю страницу, компактная нижняя панель, сохранение пропорций.
- Мышь, тач, колесо, правый клик, модификаторы и настраиваемые сочетания клавиш.
- Перенос в два клика, в том числе группы файлов после выделения Ctrl.
- Полный интерфейс и гайд на русском или английском; отдельно выбирается раскладка ввода RU/EN.
- Физические коды клавиш, экранная клавиатура, поле ввода; встроенный гайд через кнопку **Инфо**.
- Без сторонних зависимостей интерфейса; настройка размера и частоты JPEG-кадров.

### Установка и запуск

Скачай архив именно для своей системы из [Releases](https://github.com/AkaikFFT/Faradesk/releases/latest). Внутри каждого архива есть свой файл запуска и короткая инструкция README.
**GNOME и Wayland не нужны в Windows/macOS.** Windows запускать в обычной Windows, не в WSL; macOS — в обычном Terminal. Не запускай Linux-скрипт `start.sh` на Windows или Mac.

**Ubuntu GNOME Wayland.** Запусти `bash start.sh`: если системных пакетов не хватает, установщик предложит команду и попросит подтверждение. При необходимости установить вручную:

```bash
sudo apt install python3-gi gir1.2-gstreamer-1.0 \
  gstreamer1.0-pipewire gstreamer1.0-plugins-base \
  gstreamer1.0-plugins-good xdg-desktop-portal xdg-desktop-portal-gnome pipewire
bash start.sh
```

**Windows 10/11 (x64).** Скачай портативный Windows-x64 ZIP, распакуй целиком и дважды нажми `start-windows.bat`. Python и библиотеки уже внутри; интернет для запуска не требуется. Не запускай от администратора. Для исходников тот же файл запуска автоматически подготовит локальное окружение при наличии Python 3.10+.

**macOS.** Выбери macOS-arm64 для Apple Silicon или macOS-x86_64 для Intel, распакуй целиком и запусти `start-macos.command` двойным кликом (либо `bash start-macos.sh`). Python и библиотеки уже внутри. На macOS разреши захват экрана и управление в «Конфиденциальность и безопасность». Сборки не нотарифицированы Apple; системное предупреждение возможно. Не отключай системную защиту. Для исходников запуск автоматически создаёт локальное окружение при наличии Python 3.10+.

**Hyprland (Linux Wayland).** Нужны XDG ScreenCast Portal для Hyprland, PipeWire/GStreamer, python-evdev, один активный монитор и явно предоставленный пользователю доступ к `/dev/uinput`. См. [отдельный гайд Hyprland](docs/quickstart/Linux-Hyprland.md). Запуск: `bash start-hyprland.sh`; подтверди ввод Y+Enter в терминале и выбор монитора в портале. Не запускай сервер от root.

### Подключение ChatGPT Dot через Codex

При запуске в терминале выбери **1 — English** или **2 — Русский**. Язык применяется к терминалу, браузерному интерфейсу, гайду и сообщениям приложения. Для автоматического запуска укажи `--lang en` или `--lang ru`; без интерактивного терминала используется английский. Это не меняет раскладку удалённой клавиатуры.

1. Запусти FaraDesk с помощью файла запуска для своей ОС. Оставь терминал открытым: в нём появятся адрес и временный код подключения.
2. Открой приложение **Codex** на этом же компьютере и перейди в чат со своим **ChatGPT Dot**.
3. В этом чате открой **встроенный браузер Codex**. Создай вкладку, введи в её адресную строку точный адрес **http://127.0.0.1:8765** и нажми Enter. Если при запуске выбран другой порт, используй адрес из терминала.
4. На странице FaraDesk введи временный код из терминала, нажми «Войти», затем «Подключить экран». Подтверди запрос на экране своего компьютера или в локальном терминале.
5. Когда появится изображение рабочего стола и статус «Подключён», попроси Dot открыть эту вкладку и нажать **Инфо** для чтения инструкции.
6. Теперь Dot может выполнять разрешённые действия через панель FaraDesk. По завершении нажми «Отключить» или останови сервер.

Важно: адрес `127.0.0.1` означает компьютер, на котором работает браузер. Используй локальный Codex Browser на компьютере с FaraDesk, а не удалённый облачный браузер.

Если код отклонён, сравни **ID экземпляра** на странице и в терминале. Открой точный адрес из текущего терминала, скопируй весь код (дефисы и пробелы необязательны, регистр не важен). После пяти неверных попыток действует десятисекундная задержка. Не публикуй код.

Если порт занят предыдущим запуском, останови свой старый экземпляр либо запусти `bash start.sh --port 8766` и открой новый адрес. Для снижения нагрузки: `bash start.sh --fps 8 --width 960` (обычно 12 FPS / до 1280 пикселей).

**Групповой перенос:** включи Ctrl, выбери файлы, выключи Ctrl. Нажми «Перенос в 2 клика», выбери один выделенный файл и затем свободную точку назначения. Esc отменяет перенос. Предустановки: 565, 755 или 1145 мс внутренних задержек.

**Ввод на русском:** сначала выбери соответствующую системную раскладку, затем RU в FaraDesk; для английского — EN. Кнопка ⇄ использует Win/Super+Space на Windows/GNOME и Ctrl+Space на macOS; на Hyprland сочетание зависит от конфигурации. Системная раскладка определяет фактический ввод.

### Безопасность

- Сервер слушает только `127.0.0.1` по умолчанию. Временный код, проверка Host/Origin и защищённые параметры cookie.
- Владелец явно подтверждает каждый реальный сеанс. FaraDesk не сохраняет код или токены разрешений и не добавляет автозапуск; системные разрешения macOS могут сохраняться в настройках ОС.
- Кадры и команды находятся в памяти; видео не записывается. При отключении сеанс закрывается, если браузер перестаёт опрашивать состояние, захват прекращается примерно через 10 секунд.
- Не публикуй код подключения и порт в интернете. Для второго устройства используй только отдельно разрешённый приватный HTTPS-туннель, например Tailscale Serve, не Funnel.
- Не обходи экран блокировки и системные разрешения. Используй приложение только на своём компьютере или с разрешения владельца.

### Архитектура и тесты

Codex Browser → локальный HTTP-сервер Python → системный интерфейс захвата и ввода. Linux использует XDG Portal, PipeWire и GStreamer; Hyprland дополнительно использует evdev и /dev/uinput. Windows/macOS используют нативный ввод и MSS. Звук, передача файлов через сеть и управление экраном блокировки не реализованы.

```bash
python3 -m unittest discover -s tests -v
npm ci
npx playwright install chromium
npm run test:browser
```

Тесты проверяют вход, валидацию команд, отключение, перенос и интерфейс с изолированной тестовой подстановкой. Реальный GNOME Wayland проверен с согласия владельца. CI проверяет обе локализации, запуск сервера, нативные зависимости, целостность архивов и HTTP после распаковки на Windows/macOS; это не подтверждает реальный захват/ввод на Windows, macOS, Hyprland или реальном iPhone.

### Документация и связь

- [Полный гайд для агента](docs/GUIDE.ru.md)
- [Гайд по платформам](docs/GUIDE.platforms.md)
- [История версий](CHANGELOG.md)

Вопросы, предложения и обратная связь: [Telegram @AkaikFFT](https://t.me/AkaikFFT).

Участники проекта: [CONTRIBUTORS.md](CONTRIBUTORS.md).

Лицензия: [MIT](LICENSE).

---

## English

### About

**FaraDesk** is a lightweight desktop streamer with bidirectional control. It sends a monitor feed to the built-in Codex browser and relays mouse and keyboard commands to the computer. Its server runs locally; Codex Browser provides the viewer and control panel. Other compatible browsers can connect with the owner's permission.

| System | Launcher | Status |
|---|---|---|
| Ubuntu GNOME Wayland | `start.sh` | Verified on a real desktop |
| Windows 10/11 x64 | `start-windows.bat` | Portable build and CI; live capture/input experimental |
| macOS Intel / Apple Silicon | `start-macos.command` | Portable builds and CI; live capture/input experimental |
| Linux Hyprland (Wayland) | `start-hyprland.sh` | Experimental, not verified on a real desktop |

### Features

- Full-window monitor viewer and compact bottom toolbar; preserves aspect ratio.
- Mouse, touch, wheel, right-click, modifiers and remappable keyboard shortcuts.
- Two-click drag-and-drop, including groups of files selected using Ctrl.
- Complete English or Russian interface and guide; separate RU/EN input layout, physical keycodes, on-screen keyboard and text input.
- Built-in **Info** guide for the agent.
- No external frontend dependencies; configurable JPEG frame size and rate.

### Installation

Download the archive for your operating system from [Releases](https://github.com/AkaikFFT/Faradesk/releases/latest). Every archive includes its own launcher and a short README.
**Windows and macOS do not require GNOME or Wayland.** Run inside Windows itself, not WSL; on macOS, use its regular Terminal. Do not run Linux’s `start.sh` on Windows or Mac.

**Ubuntu GNOME Wayland.** Run `bash start.sh`: if system packages are missing, the launcher offers installation with explicit confirmation. Manual fallback in a regular user terminal:

```bash
sudo apt install python3-gi gir1.2-gstreamer-1.0 \
  gstreamer1.0-pipewire gstreamer1.0-plugins-base \
  gstreamer1.0-plugins-good xdg-desktop-portal xdg-desktop-portal-gnome pipewire
bash start.sh
```

**Windows 10/11 (x64).** Download the portable Windows-x64 ZIP, extract the entire folder and double-click `start-windows.bat`. Python and dependencies are included; no internet is required to launch. Do not run as Administrator. In a source checkout the same launcher installs local dependencies automatically if Python 3.10+ is installed.

**macOS.** Choose macOS-arm64 for Apple Silicon or macOS-x86_64 for Intel, extract the whole folder and double-click `start-macos.command` (or run `bash start-macos.sh`). Python and dependencies are included. Grant Screen Recording and Accessibility in Privacy & Security. Builds are not Apple-notarized; an OS warning may appear. Do not disable system security. In a source checkout the launcher sets up dependencies locally if Python 3.10+ is installed.

**Hyprland (Linux Wayland).** Requires Hyprland's XDG ScreenCast Portal, PipeWire/GStreamer, python-evdev, one enabled monitor, and explicitly granted user access to `/dev/uinput`. See the [Hyprland quickstart](docs/quickstart/Linux-Hyprland.md). Run `bash start-hyprland.sh`; approve input with Y+Enter in the terminal and select the monitor in the portal. Do not run the server as root.

### Connect ChatGPT Dot through Codex

At launch, choose **1 — English** or **2 — Русский** in the terminal. The selected language applies to the terminal, browser interface, agent guide and application messages. For scripts, use `--lang en` or `--lang ru` with the launcher; noninteractive launches default to English. This is separate from the remote keyboard layout.

1. Run the FaraDesk launcher for your operating system. Keep the terminal open: it prints the URL and a temporary pairing code.
2. On the same computer, open the **Codex** application and go to your **ChatGPT Dot** conversation.
3. Open the **built-in Codex Browser** inside that conversation. Create a tab, type **http://127.0.0.1:8765** into its address bar, and press Enter. If you selected another port, use the URL printed in the terminal instead.
4. On the FaraDesk page, enter the temporary code from the terminal, click Sign in, then Connect screen. Approve the request on your computer or in the local terminal.
5. Once the desktop image and Connected status appear, ask Dot to open this tab and read the **Info** guide.
6. Dot can now use the FaraDesk controls for authorized tasks. Disconnect or stop the server when finished.

Important: `127.0.0.1` points to the computer running the browser. Use the local Codex Browser on the computer running FaraDesk, not a remote cloud browser.

If pairing fails, compare the **Instance ID** on the page and in the terminal. Open the exact address printed by the current server and copy the full code (hyphens, whitespace and case do not matter). Five failed attempts trigger a ten-second cooldown. Do not share the code.

If the port is occupied by a previous instance, stop your own old instance or use `bash start.sh --port 8766` and open the new URL. For a lower-rate stream: `bash start.sh --fps 8 --width 960` (default: 12 FPS / up to 1280 pixels wide).

**Group transfer:** enable Ctrl, select files, disable Ctrl, then select Two-click drag, select one of the files and an empty destination. Esc cancels. Internal timing presets: 565, 755 or 1145 ms.

**Russian typing:** select the corresponding OS input source first, then RU in FaraDesk; use EN for English. The ⇄ button uses Win/Super+Space on Windows/GNOME, Ctrl+Space on macOS; on Hyprland the actual shortcut depends on your configuration. The system layout determines actual input.

### Security

- The server binds to `127.0.0.1` by default. Temporary pairing code, Host/Origin validation and secure cookie settings.
- The owner explicitly approves each real session. FaraDesk does not save pairing codes or permission tokens or add autostart; macOS may retain OS privacy grants.
- Frames and input stay in memory; no video recording. Disconnect closes the session; if the browser stops polling status, capture stops after about 10 seconds.
- Do not publish pairing codes or expose the port to the internet. Use only a separately authorized private HTTPS tunnel for another device, such as Tailscale Serve, not Funnel.
- Do not bypass lock screens or OS permissions. Use only your own machine or a machine whose owner explicitly approves access.

### Architecture and tests

Codex Browser → local Python HTTP server → OS screen capture and input. Linux uses XDG Portal, PipeWire and GStreamer; Hyprland additionally uses evdev and /dev/uinput. Windows/macOS use native input and MSS. Audio, network file transfer and lock-screen control are not implemented.

```bash
python3 -m unittest discover -s tests -v
npm ci
npx playwright install chromium
npm run test:browser
```

Tests cover pairing, input validation, disconnects, transfers and the browser UI with an isolated test-only fixture. Real GNOME Wayland access has been verified with owner approval. CI checks both languages, server startup, native dependencies, archive integrity and HTTP after unpacking on Windows/macOS. It does not establish live capture/input on Windows, macOS, Hyprland or a real iPhone.

### Documentation and contact

- [Full agent guide (English)](docs/GUIDE.en.md)
- [Platform guide](docs/GUIDE.platforms.md)
- [Changelog](CHANGELOG.md)

Questions, suggestions and feedback: [Telegram @AkaikFFT](https://t.me/AkaikFFT).

Project credits: [CONTRIBUTORS.md](CONTRIBUTORS.md).

License: [MIT](LICENSE).

