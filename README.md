# FaraDesk

> **RU:** FaraDesk работает с ChatGPT Dot через браузер Codex. Сам локальный сервер, передача изображения и ввод не выполняют запросов к ChatGPT API и не расходуют лимит сообщений ChatGPT. Использование самого Dot/Codex регулируется отдельными правилами и лимитами аккаунта.
>
> **EN:** FaraDesk works with ChatGPT Dot through Codex Browser. Local screen streaming and input do not make ChatGPT API requests or consume ChatGPT message allowance. Dot/Codex agent usage remains subject to your account’s applicable limits.

**A lightweight desktop streaming and remote-input bridge for ChatGPT Dot in Codex Browser.**

FaraDesk streams your own monitor into the built-in Codex browser and relays mouse and keyboard input through supported operating-system interfaces. The native server runs on your own computer; Codex Browser is the viewer and control panel. Other compatible browsers can also connect when explicitly authorized.

![FaraDesk 1.4](https://img.shields.io/badge/version-1.4-86caa8)
![Python 3](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![Ubuntu](https://img.shields.io/badge/Ubuntu_GNOME_Wayland-verified-5865F2)
![Windows / macOS](https://img.shields.io/badge/Windows_%2F_macOS-experimental-BA8141)
[![License: MIT](https://img.shields.io/badge/license-MIT-2ea44f)](LICENSE)
![Local-first](https://img.shields.io/badge/Local--first-127.0.0.1-343a44)

[English](#english) · [Русский](#русский) · [Full guide / Полная инструкция](docs/GUIDE.ru.md)

## Codex Browser / Браузер Codex

1. Start the server on your own computer using the launcher for your operating system.
2. Open the local URL printed in the terminal in the built-in **Codex Browser**. Enter the temporary pairing code.
3. Click Connect screen and explicitly approve access on your computer. The monitor stream fills the browser; the toolbar provides mouse, keyboard, layout and quick transfer controls.

**FaraDesk — транслятор рабочего стола с двусторонним управлением:** передаёт изображение монитора во встроенный браузер Codex, а команды мыши и клавиатуры возвращает на компьютер. Сервер запускается локально; сам интерфейс открывается в Codex Browser.

![FaraDesk interface with live-view toolbar](docs/screenshots/controls.png)

*FaraDesk browser interface: verified Chromium screenshot with a neutral test frame (not the owner's private desktop). The same controls are available in Codex Browser. / Интерфейс FaraDesk с нейтральным тестовым кадром; штатный режим использует реальный рабочий стол.*

## English

### Platform status

| System | Start file | Real desktop status |
|---|---|---|
| Ubuntu GNOME Wayland | `start.sh` | **Verified on a real Ubuntu GNOME Wayland session** |
| Windows 10/11 | `start-windows.bat` | Experimental native backend; Windows execution not verified |
| macOS | `start-macos.sh` | Experimental native backend; macOS execution not verified |

See the [platform installation guide](docs/GUIDE.platforms.md) for native dependencies and consent. The Windows/macOS adapters require separate local terminal approval each session. On macOS, the owner must also explicitly grant Screen Recording and Accessibility in System Settings.

### ChatGPT Dot / Codex workflow

1. You run the server locally and grant authorized access to your computer. If your assistant uses a different computer/browser, you may opt into a private HTTPS tunnel; do not make the server public.
2. Open the allowed URL in the assistant’s browser and complete pairing through your own trusted interaction. Never put the temporary code into a repository, screenshot, or public message.
3. Start capture explicitly, confirm the local GNOME dialog or native terminal request, then open the **Инфо** button for the assistant’s operational guide.
4. Work from fresh frames, target the visible desktop coordinates, group clear input actions when appropriate, and verify the outcome before proceeding.
5. Stop or disconnect when done. A browser without an active lease loses access automatically.

### Features

- Full-viewport monitor viewer with a compact bottom toolbar; preserves aspect ratio.
- Mouse, touch, wheel, right-click, keyboard modifiers and remappable shortcuts.
- Two-click drag-and-drop: pick a source, then a destination. GNOME-oriented timing presets and safe cancellation.
- Physical keycode-based **EN (US) / RU (ЙЦУКЕН)** text input and an optional on-screen keyboard.
- A built-in **Info** guide for controlled, step-by-step agent assistance.
- No external frontend dependencies. Configurable frame size and rate; JPEG frames, not a high-FPS gaming stream.

### Install on Ubuntu GNOME Wayland

Run from a regular terminal in your own graphical GNOME Wayland session (not as root):

```bash
sudo apt install python3-gi gir1.2-gstreamer-1.0 \
  gstreamer1.0-pipewire gstreamer1.0-plugins-base \
  gstreamer1.0-plugins-good xdg-desktop-portal xdg-desktop-portal-gnome

./start.sh
```

Open **http://127.0.0.1:8765**, enter the code, click Connect screen and explicitly approve screen sharing and keyboard/mouse access in the local GNOME dialog. For a lower-rate stream, try `./start.sh --fps 8 --width 960` (defaults: 12 FPS / up to 1280 pixels wide).

### Common workflows

**Move files in two clicks:** to move a group, enable Ctrl in the toolbar, select the files with ordinary clicks and disable Ctrl. Click **Перенос в 2 клика**, then one selected file and finally its destination. Press Esc or Cancel before choosing the destination to abort. Presets: fast 565 ms, standard GNOME 755 ms, slow GNOME 1145 ms of internal pauses (excluding network and rendering).

**Type Russian:** select the standard Russian input source in GNOME, then RU in FaraDesk. Select the corresponding US input source and EN for English. Caps Lock should be off. Type in the toolbar field and press **Печатать** (Type). The system layout is authoritative; the ⇄ button sends Super+Space, which depends on your configured GNOME shortcut. Mixed-language text can be submitted in separate runs. Typing does not use a clipboard or shell.

**Phone over a private HTTPS connection:** see the [complete guide](docs/GUIDE.ru.md#safari-на-iphone-по-желанию) for opt-in Tailscale Serve access. Do not expose the port to the public internet or use Funnel.

### Security model

- Local-only listening on `127.0.0.1` by default, explicit pairing, HttpOnly/SameSite cookies, Origin and Host checks.
- Every real session requires local GNOME consent or native local terminal approval; no saved permission tokens or unattended startup.
- Screen frames and input are kept in memory, not recorded; only authorized clients can retrieve them.
- Explicit disconnect closes the portal session; logging out invalidates the current web session. An inactive browser lease expires in approximately 10 seconds.
- Do not share pairing codes, expose the service to the public internet, or use it to bypass the lock screen. FaraDesk is intended for your own machine and authorized remote sessions.

### Development

Linux screen capture requires GNOME, its portal and GStreamer/PipeWire. Experimental Windows/macOS capture requires the packages in requirements-native.txt. Run the tests without accessing a real desktop:

```bash
python3 -m unittest discover -s tests -v
npm ci
npx playwright install chromium
npm run test:browser
```

The Python suite checks authentication, input validation, disconnects, key release and drag ordering. Chromium tests the browser interface against an isolated test-only mock, including viewport fit (desktop, narrow and mobile), controls and the help panel. The mock never runs as part of the application. The simulated mobile run is not real iOS Safari testing. Compatibility and latency in a real GNOME session can vary with its version, desktop extension and display configuration.

## Русский

**FaraDesk** — лёгкий локальный веб-интерфейс для использования ChatGPT Dot / Codex при управлении собственным компьютером. Реальный доступ подтверждён на Ubuntu GNOME Wayland; отдельные Windows/macOS-адаптеры экспериментальные и ещё не проверены на настоящих ОС. Экран занимает почти всю страницу, кнопки собраны в нижней панели. Нет облачного видеосервиса, автозапуска и фонового доступа без разрешения владельца.

Возможности:

- Мышь, тач, правый клик, скролл, клавиатура и переназначаемые сочетания.
- Перенос в два клика, в том числе группы файлов после выделения Ctrl.
- Русская и английская раскладки (физические коды клавиш), экранные буквы и поле ввода текста.
- Минимальный интерфейс и гайд для агента через кнопку **Инфо**.

### Быстрый старт

Установи зависимости из раздела [Install](#install-on-ubuntu-gnome-wayland), запусти `./start.sh` и явно подтверди доступ в системном диалоге GNOME. Сервер по умолчанию слушает только `127.0.0.1`. Для iPhone или второго устройства допустим отдельный приватный HTTPS-туннель, например Tailscale Serve (не Funnel).

[Полная инструкция на русском](docs/GUIDE.ru.md) · [Windows и macOS](docs/GUIDE.platforms.md) · [История версий](CHANGELOG.md)

## Architecture

```text
Safari / Chromium
        │   private HTTP localhost / opt-in HTTPS proxy
        ▼
Python HTTP service ── pairing, session, input validation, lease
        │
        ├── Linux: GNOME Portal, PipeWire, GStreamer
        └── Experimental Windows/macOS: native input + MSS → JPEG
```

GNOME controls permission and screen selection; no compositor protections are bypassed.

## References

- [XDG Desktop Portal – Remote Desktop](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.RemoteDesktop.html)
- [XDG Desktop Portal – ScreenCast](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.ScreenCast.html)
- [GNOME keyboard layouts](https://help.gnome.org/gnome-help/keyboard-layouts.html.en)
- [Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve)

## Contact / Связь

Questions, feedback or help getting started? Contact the project author on [Telegram @AkaikFFT](https://t.me/AkaikFFT).

Возникли вопросы по запуску или использованию? Пиши автору проекта в [Telegram @AkaikFFT](https://t.me/AkaikFFT).

## License

Released under the [MIT License](LICENSE).
