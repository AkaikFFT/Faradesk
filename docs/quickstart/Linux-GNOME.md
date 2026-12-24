# FaraDesk 1.0.4 — Ubuntu GNOME Wayland

При запуске выберите 1 — English или 2 — Русский. / On startup choose 1 — English or 2 — Russian. Use `--lang en` or `--lang ru` to skip this prompt.

Запустите `bash start.sh` из собственного сеанса GNOME Wayland. Если пакетов не хватает, будет предложена установка с подтверждением. Ручной вариант:
```bash
sudo apt install python3-gi gir1.2-gstreamer-1.0 gstreamer1.0-pipewire gstreamer1.0-plugins-base gstreamer1.0-plugins-good xdg-desktop-portal xdg-desktop-portal-gnome pipewire
bash start.sh
```
В Dot откройте Codex Browser на том же компьютере, http://127.0.0.1:8765, код подключения, затем подтвердите системный диалог.

**English:** Run in your own Ubuntu GNOME Wayland session. If dependencies are missing, the launcher offers explicit installation; manual fallback is shown above. Run `bash start.sh`, open localhost in Codex Browser and approve the system prompt. No sudo for the server.

[Full guide](docs/GUIDE.ru.md) · [Project documentation](README.all-platforms.md)
