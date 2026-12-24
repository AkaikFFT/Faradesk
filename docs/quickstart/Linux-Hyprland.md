# FaraDesk 1.0.4 — Linux Hyprland (experimental)

При запуске выберите 1 — English или 2 — Русский. / On startup choose 1 — English or 2 — Russian. Use `--lang en` or `--lang ru` to skip this prompt.

GNOME не нужен. Требуется собственный сеанс **Hyprland Wayland**, один активный монитор, XDG ScreenCast Portal и явно предоставленное локальное разрешение ввода.

Запуск `bash start-hyprland.sh` проверит зависимости и предложит их установку с подтверждением. Разрешение на /dev/uinput настраивается отдельно. Ручной вариант на Arch Linux:
```bash
sudo pacman -S --needed python-gobject python-evdev gstreamer pipewire gst-plugin-pipewire gst-plugins-base gst-plugins-good xdg-desktop-portal xdg-desktop-portal-hyprland
```

Доступ на запись к `/dev/uinput` требуется для виртуального ввода. **Не запускайте FaraDesk от root и не открывайте устройство всем пользователям.** Настройте доступ только доверенному пользователю через администратора системы, следуя политике компьютера. Такой доступ позволяет эмулировать ввод, поэтому не выдавайте его непроверенным программам; отзывайте, когда он не нужен.

```bash
bash start-hyprland.sh
```

Откройте адрес из терминала в локальном Codex Browser, введите код, нажмите «Подключить экран». Подтвердите ввод в терминале Y + Enter, затем выберите монитор в системном диалоге Hyprland. Доступ отключается по кнопке «Отключить» или Ctrl+C.

**English:** Run inside your own Hyprland Wayland session with one enabled monitor, XDG Screencast portal, PipeWire/GStreamer, python-evdev and explicitly granted /dev/uinput access. Never run as root. Run `bash start-hyprland.sh`, pair in the local browser, approve with Y+Enter in the terminal and select the monitor in the portal.

Экспериментально: реальный захват, ввод и перетаскивание в Hyprland не проверены. GNOME не требуется. / Experimental: live Hyprland desktop capture/control and drag have not yet been verified. No GNOME dependency.

[Full platform guide](docs/GUIDE.platforms.md) · [Project documentation](README.all-platforms.md)
