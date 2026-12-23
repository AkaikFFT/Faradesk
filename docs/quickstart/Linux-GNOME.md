# FaraDesk 1.0.2 — Ubuntu GNOME Wayland

Запустите `bash start.sh` из собственного сеанса GNOME Wayland. Если пакетов не хватает, будет предложена установка с подтверждением. Ручной вариант:
```bash
sudo apt install python3-gi gir1.2-gstreamer-1.0 gstreamer1.0-pipewire gstreamer1.0-plugins-base gstreamer1.0-plugins-good xdg-desktop-portal xdg-desktop-portal-gnome
bash start.sh
```
В Dot откройте Codex Browser на том же компьютере, http://127.0.0.1:8765, код подключения, затем подтвердите системный диалог.

**English:** Run in your own Ubuntu GNOME Wayland session. Install dependencies above, run `bash start.sh`, open localhost in Codex Browser and approve the system prompt. No sudo for the server.

[Full guide](docs/GUIDE.ru.md) · [Project documentation](README.all-platforms.md)
