# Changelog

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
