"""Non-elevated Linux launcher: check actual runtime deps, optionally install
distro packages with explicit foreground-terminal approval, then launch desk.py.
Never grants permission, starts services or installs anything silently.
"""
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys


PACKAGES = {
    "apt": {
        "common": ("python3-gi", "gir1.2-gstreamer-1.0", "gstreamer1.0-pipewire",
                   "gstreamer1.0-plugins-base", "gstreamer1.0-plugins-good",
                   "xdg-desktop-portal", "pipewire"),
        "linux": ("xdg-desktop-portal-gnome",),
        "hyprland": ("python3-evdev", "xdg-desktop-portal-hyprland"),
    },
    "pacman": {
        "common": ("python-gobject", "gstreamer", "gst-plugin-pipewire",
                   "gst-plugins-base", "gst-plugins-good", "xdg-desktop-portal", "pipewire"),
        "linux": ("xdg-desktop-portal-gnome",),
        "hyprland": ("python-evdev", "xdg-desktop-portal-hyprland"),
    },
}


def distro():
    result = {}
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                key, value = line.split("=", 1)
                result[key] = " ".join(shlex.split(value))
    except (OSError, ValueError):
        return None
    ids = {result.get("ID", ""), *result.get("ID_LIKE", "").split()}
    if "ubuntu" in ids and shutil.which("apt"):
        return "apt"
    if "arch" in ids and shutil.which("pacman"):
        return "pacman"
    return None


def install_command(backend, manager):
    packages = PACKAGES[manager]["common"] + PACKAGES[manager][backend]
    if manager == "apt":
        return ["sudo", "apt", "install", *packages]
    # Do NOT refresh only the package database (partial Arch upgrades).
    return ["sudo", "pacman", "-S", "--needed", *packages]


def preflight(backend):
    packages, blockers = [], []
    if os.geteuid() == 0:
        return [], ["Never run FaraDesk with sudo/root. Launch from your local desktop terminal."]
    if os.environ.get("XDG_SESSION_TYPE") != "wayland" or not os.environ.get("WAYLAND_DISPLAY"):
        blockers.append("Run in your local Wayland desktop session, not X11 or SSH.")
    if backend == "hyprland":
        if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") or not shutil.which("hyprctl"):
            blockers.append("Run from an existing Hyprland session with hyprctl available.")
        if not os.access("/dev/uinput", os.W_OK):
            blockers.append("Hyprland input requires separately authorized /dev/uinput access. "
                            "See README; this launcher never changes device permissions.")
        try:
            import evdev  # noqa: F401
        except (ImportError, OSError):
            packages.append("Python evdev")
    else:
        desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").lower().split(":")
        if "gnome" not in desktop:
            blockers.append("Run in GNOME Wayland, or select the separate Hyprland launcher.")
    try:
        import gi
        gi.require_version("Gst", "1.0")
        from gi.repository import Gio, GLib, Gst
    except (ImportError, OSError, ValueError):
        packages.append("Python GI/GStreamer introspection")
        return packages, blockers
    try:
        Gst.init(None)
        for element in ("pipewiresrc", "queue", "videorate", "videoconvertscale", "jpegenc", "appsink"):
            if Gst.ElementFactory.find(element) is None:
                packages.append("GStreamer element " + element)
    except Exception as error:
        blockers.append("GStreamer initialization failed: " + str(error))
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        names = set()
        for method in ("ListNames", "ListActivatableNames"):
            result = bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus",
                                   "org.freedesktop.DBus", method, None,
                                   GLib.VariantType.new("(as)"), Gio.DBusCallFlags.NONE, 1500, None)
            names.update(result.unpack()[0])
        for name in ("org.freedesktop.portal.Desktop",
                     "org.freedesktop.impl.portal.desktop." + ("gnome" if backend == "linux" else "hyprland")):
            if name not in names:
                packages.append("D-Bus portal " + name)
    except GLib.Error:
        blockers.append("No usable desktop D-Bus session. Run in the local graphical session.")
    return packages, blockers


def launch(backend, args):
    argv = [sys.executable, str(Path(__file__).with_name("desk.py")), "--backend", backend, *args]
    if any(arg in ("--help", "-h", "--version") for arg in args):
        return subprocess.call(argv)
    if any(arg == "--backend" or arg.startswith("--backend=") for arg in args):
        print("Select a platform using its launcher, or invoke desk.py directly.", file=sys.stderr)
        return 2
    missing, blockers = preflight(backend)
    if missing:
        print("Missing dependencies / Не хватает зависимостей:", ", ".join(missing), file=sys.stderr)
        manager = distro()
        if manager:
            command = install_command(backend, manager)
            print("Install command / Команда установки:", shlex.join(command), file=sys.stderr)
            # Never initiate a privileged package transaction under root or
            # with no explicit reply from the interactive terminal.
            if blockers or not (sys.stdin.isatty() and sys.stderr.isatty() and shutil.which("sudo")):
                print("Run the command yourself and retry / Выполни команду и повтори запуск.", file=sys.stderr)
            else:
                print("Install the listed OS packages now? / Установить эти системные пакеты? [y/N]: ",
                      end="", flush=True, file=sys.stderr)
                if sys.stdin.readline().strip().lower() in ("y", "yes"):
                    try:
                        if subprocess.call(command) != 0:
                            return 1
                    except OSError as error:
                        print("Package installation failed: " + str(error), file=sys.stderr)
                        return 1
                    missing, blockers = preflight(backend)
                    if missing:
                        print("Dependencies still missing; retry after verifying installed packages: "
                              + ", ".join(missing), file=sys.stderr)
        else:
            print("Install dependencies for your distribution (see README).", file=sys.stderr)
    for problem in blockers:
        print(problem, file=sys.stderr)
    if missing or blockers:
        return 1
    os.execv(sys.executable, argv)
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("linux", "hyprland"):
        raise SystemExit("Use start.sh or start-hyprland.sh.")
    raise SystemExit(launch(sys.argv[1], sys.argv[2:]))
