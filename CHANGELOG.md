# Changelog

## 1.0.4 — Reliable pairing

- Unambiguous 200-bit pairing codes tolerate case, separators and clipboard whitespace.
- Public instance ID identifies the exact running server; separate format, incorrect-code and cooldown feedback.
- Frozen Windows/macOS builds now test pairing with the actual code printed by the executable. Owner approval remains mandatory for capture/input.

## 1.0.3 — English and Russian

- English/Russian session interface, terminal prompts, errors and agent guide.
- Select English or Russian at startup; use `--lang en` or `--lang ru` for direct launch.
- Both languages covered by automated HTTP and browser tests.


## 1.0.2 — One-click startup

- Portable Windows and macOS binaries include Python and capture dependencies.
- Source launchers automatically prepare local dependencies on first launch.
- Native permission and owner approval remain mandatory.

## 1.0.1 — Platform-specific startup

- Separate platform launchers and OS-specific permission messages, no GNOME requirements on Windows or macOS. Reject WSL when trying to control Windows.
- Improved Windows monitor and cursor handling; improved macOS permission diagnostics and click handling.
- Separate experimental Hyprland backend with ScreenCast portal, one-monitor input and explicit local permission.
- Native adapters remain experimental until real Windows/macOS/Hyprland desktop sessions are verified.
- Release archives now include a platform-specific quick-start README and only the appropriate launcher/backend.

## 1.0.0 — First public release

- Local desktop streaming and remote input via explicitly approved GNOME RemoteDesktop and ScreenCast portal sessions, PipeWire video and GStreamer JPEG frames.
- Windows and macOS experimental native adapters and launchers; actual operation on those systems remains unverified.
- Private localhost service with pairing, Origin/Host checks, input validation, disconnect and session timeout. Local consent is required; automated checks use isolated test fixtures.
- Full-viewport browser viewer, compact bottom toolbar and built-in agent guide under **Info**.
- Mouse, touch, scroll, keyboard modifiers, right click, custom key bindings and optional on-screen key panel.
- Group selection and two-click drag with safe cancellation, two intermediate moves and GNOME timing presets.
- Physical keycode-based Russian and English typing, input-source shortcut, paced key presses and rejection of mismatched or mixed-layout text.
- Full-window fit for desktop, narrow browser and mobile, without page scrolling.
- Regression tests cover authentication, frame access, input, key release, drag sequencing, typing, browser layout and controls.
