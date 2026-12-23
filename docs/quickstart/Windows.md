# FaraDesk 1.0.1 — Windows 10/11

**Запускается в обычной Windows.** GNOME, Linux и Wayland не нужны. Не запускайте через WSL или Linux VM.

1. Установите [Python 3.10+ для Windows](https://www.python.org/downloads/windows/).
2. Распакуйте архив и дважды нажмите `start-windows.bat`. При первом запуске согласитесь установить зависимости в локальное `.venv`. Не запускайте от администратора.
3. Откройте Dot в Codex на этом компьютере, встроенный браузер, адрес **http://127.0.0.1:8765**. Введите код из терминала → Войти → Подключить экран.
4. Подтвердите запрос клавишей Y в **локальном терминале Windows**. По окончании нажмите «Отключить» или Ctrl+C.

**English:** Install native Windows Python 3.10+, extract, run `start-windows.bat`, approve installation of missing dependencies in the private virtual environment. Do not run in WSL or as Administrator. Open the Codex Browser on the same host, enter the printed localhost address and code, click Connect screen and approve with Y in the local Windows console. Disconnect when done.

Experimental native adapter; automated tests do not establish interactive desktop compatibility. No UAC or lock-screen bypass.

[Full platform guide](docs/GUIDE.platforms.md) · [Project documentation](README.all-platforms.md)
