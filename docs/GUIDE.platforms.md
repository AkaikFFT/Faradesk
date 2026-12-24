# Platform guide / Запуск на разных ОС

## First connection in Codex Browser

1. Start FaraDesk on your computer using the launcher for your operating system. Choose 1 — English or 2 — Russian; keep the terminal open.
2. In Codex on that same computer, open the conversation with your ChatGPT Dot.
3. Open the built-in Codex Browser in that conversation, create a tab and enter `http://127.0.0.1:8765` (or the address printed by the server).
4. Enter the temporary pairing code, click Sign in and Connect screen; approve the local consent prompt.
5. When Connected and a monitor image appear, ask Dot to use that tab and read the Info guide.

127.0.0.1 refers to the computer running the browser. Do not enter this URL in an unrelated cloud browser.

## Support status

| Platform | Desktop capture & input | Test status |
|---|---|---|
| Ubuntu GNOME Wayland | XDG RemoteDesktop / ScreenCast, PipeWire | **Verified in a real GNOME session with owner approval**; regression suite also passed |
| Windows 10/11 | Native Windows SendInput + MSS screenshots | **Portable startup and CI verified; live capture/input experimental** |
| macOS | CoreGraphics/Quartz events + MSS screenshots | **Portable startup and CI verified; live capture/input experimental** |
| Hyprland Wayland | Hyprland ScreenCast portal + explicit user input permission | **Experimental; not run on a real Hyprland desktop** |
| All platforms | Isolated test fixtures (development only) | CI runs unit and bilingual browser tests on Linux, Windows and macOS without operating-system input |

Windows captures the primary monitor, macOS the first monitor reported by MSS, and Hyprland requires one enabled monitor. Window selection, audio, multiple monitors and high-frame-rate gaming are not implemented. They cannot bypass secure desktops, lock screens, UAC, macOS privacy permissions, or system shortcuts. Some OS-specific shortcuts and layouts may differ.

## Windows — native; no GNOME or Wayland

Use ordinary Windows, not WSL; do not run the Linux launcher.

1. Download the Windows-x64 portable ZIP, extract the full folder, and double-click `start-windows.bat`. Python and dependencies are bundled; do not remove runtime.
2. For a source checkout only, install Python 3.10+; the same launcher prepares local dependencies automatically on first launch.

3. Open http://127.0.0.1:8765 and pair using the local terminal code. Click Connect screen, then in the **local** terminal press Y for the particular session if you recognize the request (N to refuse). Native Windows input is subject to normal privilege boundaries.
4. Use **Disconnect** or Ctrl+C in the terminal to stop.


## macOS — native; no GNOME or Wayland

Use the macOS Terminal, not a Linux VM or container.

1. Download the macOS-arm64 (Apple Silicon) or macOS-x86_64 (Intel) portable ZIP, extract fully, then open `start-macos.command` or run `bash start-macos.sh` from Terminal. Python and dependencies are bundled. Source checkout fallback requires Python 3.10+; the launcher installs dependencies locally on first run. Builds are not Apple-notarized; do not disable system security.

2. For real capture and input, grant **Screen Recording** and **Accessibility** in System Settings → Privacy & Security to the app that actually hosts Python (Terminal/Python as shown by macOS). If requested, quit and relaunch the program. These permissions are not granted automatically, and the program refuses to start without them.
3. Open http://127.0.0.1:8765, pair and click Connect screen. Approve the particular session in the local terminal with **Y then Enter**. Stop with Disconnect or Ctrl+C. You can revoke the OS permissions in System Settings afterward.


## Hyprland — separate Linux Wayland adapter

See the [Hyprland quickstart](quickstart/Linux-Hyprland.md) for packages, monitor requirements, consent and /dev/uinput access.

## Безопасность и подключение

Используй только свой компьютер или тот, на управление которым владелец явно дал разрешение. Терминал должен быть открыт локально, а владелец подтверждает каждый запуск захвата/ввода самостоятельно. Не используй автозапуск, повышенные привилегии, публичные порты или попытки обойти экран блокировки. Для другого устройства используй только отдельно включённый приватный HTTPS согласно основной инструкции.

## Platform notes

The browser’s EN/RU selection describes the OS's current physical input source; select the source manually using the OS indicator. Windows uses Win+Space; macOS uses Ctrl+Space, if enabled. Hyprland uses the system-configured shortcut; always verify the selected layout. macOS Control and Command are distinct; use Cmd for Command. Existing mouse and keyboard permissions apply. The private network and session rules are identical to the Linux backend. UI language and keyboard layout are independent.

References: [Microsoft SendInput](https://learn.microsoft.com/windows/win32/api/winuser/nf-winuser-sendinput), [Apple screen recording settings](https://support.apple.com/guide/mac-help/control-access-to-screen-recording-mchld6aa7d23/mac), [MSS](https://python-mss.readthedocs.io/).
