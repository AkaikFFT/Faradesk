# Changelog

## 1.4

- Production entry points now require the real platform capture backend and local consent. Removed the obsolete alternative capture mode and sample screen assets; automated checks use isolated test fixtures.

- Added experimental Windows and macOS launchers/native adapters in the source distribution; actual operation on those OS remains unverified.

- Full-viewport desktop viewer and compact bottom toolbar; no page scrolling.
- Agent-oriented guide under **Info**, covering safe pairing, screenshot-to-action workflow, multi-select drag, delayed frames, and RU/EN input.
- On-screen keyboard, settings and guide open over the viewer without resizing it.
- Added layout regression checks for 813×842, 1280×850 and mobile emulation.

## 1.3

- Physical keycode-based Russian and English typing with configurable active layout and an optional on-screen keyboard.
- GNOME input-source shortcut and paced key presses; reject mixed-layout text rather than silently typing the wrong characters.
- Tests for physical keycodes, modifiers and key release.

## 1.2

- Three drag timing presets for GNOME: fast, standard and slow.
- Two intermediate pointer movements to cross the GNOME drag threshold; waits before moving to the target and releasing.

## 1.1

- Two-click drag with cancellation and timeout.
- Group selection via Ctrl+click; improved coordinate handling.

## 1.0

- Explicit GNOME portal sessions, PipeWire video, private localhost service with pairing and timeout.
- Browser mouse, touch and keyboard controls, settings and tests.
