"""Hyprland adapter logic; real compositor/portal tests require Linux session."""
import sys
import types
import unittest
from unittest.mock import Mock, patch

from hyprland import Hyprland, monitor_geometry


def monitor(**kwargs):
    return dict(name="DP-1", x=-100, y=12, width=1920, height=1080,
                scale=1, transform=0, **kwargs)


@unittest.skipUnless(sys.platform.startswith("linux"), "Hyprland is Linux-specific")
class HyprlandTests(unittest.TestCase):
    def setUp(self):
        self.backend = Hyprland(8, 960)
        self.backend.geometry = monitor_geometry([monitor()])
        self.backend.layout = Mock(return_value=self.backend.geometry)
        self.backend.cli = Mock(return_value="ok")
        self.backend.keyboard = Mock()
        self.backend.mouse = Mock()
        self.backend.ec = types.SimpleNamespace(EV_KEY=1, EV_REL=2,
                                                REL_WHEEL=8, REL_HWHEEL=6)

    def test_monitor_single_geometry(self):
        m = monitor()
        m.update(transform=1, scale=1.5)
        self.assertEqual(monitor_geometry([m]),
                         ("DP-1", -100, 12, 720, 1280, 1, 1.5))
        with self.assertRaises(RuntimeError):
            monitor_geometry([m, m])

    def test_move_clamps_to_monitor(self):
        self.backend.event(("move", 1, 1))
        self.backend.cli.assert_called_once_with("dispatch", "movecursor", "1819", "1091")
        self.backend.event(("move", 0, 0))
        self.backend.cli.assert_called_with("dispatch", "movecursor", "-100", "12")

    def test_input_released_on_stop(self):
        b = self.backend
        keyboard, mouse = b.keyboard, b.mouse
        b.event(("key", 30, 1))
        b.event(("button", 272, 1))
        b.event(("wheel", 0, 2))
        mouse.write.assert_called_with(2, 8, -2)
        b.stop()
        keyboard.write.assert_called_with(1, 30, 0)
        mouse.write.assert_called_with(1, 272, 0)
        keyboard.close.assert_called_once()
        mouse.close.assert_called_once()
        self.assertTrue(b.closed.is_set())
        with self.assertRaises(RuntimeError):
            b.event(("move", .5, .5))

    def test_monitor_change_cancels(self):
        b = self.backend
        keyboard, mouse = b.keyboard, b.mouse
        b.event(("key", 30, 1))
        b.layout.return_value = ("other", 0, 0, 1920, 1080, 0, 1)
        with self.assertRaisesRegex(RuntimeError, "monitor changed"):
            b.event(("button", 272, 1))
        keyboard.write.assert_called_with(1, 30, 0)
        self.assertTrue(b.closed.is_set())
        mouse.close.assert_called_once()

    @patch("hyprland.os.geteuid", return_value=1000)
    @patch.dict("hyprland.os.environ", {
        "XDG_SESSION_TYPE":"wayland", "WAYLAND_DISPLAY":"wayland-0",
        "HYPRLAND_INSTANCE_SIGNATURE":"test"}, clear=True)
    @patch("hyprland.shutil.which", return_value="/usr/bin/hyprctl")
    @patch("hyprland.os.access", return_value=True)
    @patch("hyprland.terminal_consent", side_effect=RuntimeError("Denied"))
    def test_denial_prevents_capture_and_input(self, consent, _access, _which, _uid):
        gi = types.ModuleType("gi")
        gi.require_version = Mock()
        repo = types.ModuleType("gi.repository")
        repo.Gio, repo.GLib, repo.Gst = Mock(), Mock(), Mock()
        evdev = types.ModuleType("evdev")
        evdev.UInput = Mock()
        b = Hyprland(8, 960)
        b.layout = Mock(return_value=monitor_geometry([monitor()]))
        with patch.dict(sys.modules, {"gi":gi, "gi.repository":repo, "evdev":evdev}):
            with self.assertRaisesRegex(RuntimeError, "Denied"):
                b.start()
        consent.assert_called_once()
        evdev.UInput.assert_not_called()
        repo.Gio.bus_get_sync.assert_not_called()
        self.assertIsNone(b.keyboard)

    @patch("hyprland.os.geteuid", return_value=0)
    @patch("hyprland.terminal_consent")
    def test_root_refused(self, consent, _uid):
        b = Hyprland(8, 960)
        with self.assertRaisesRegex(RuntimeError, "root"):
            b.start()
        consent.assert_not_called()
        self.assertIsNone(b.keyboard)

    @patch("hyprland.os.geteuid", return_value=1000)
    @patch.dict("hyprland.os.environ", {
        "XDG_SESSION_TYPE":"wayland", "WAYLAND_DISPLAY":"wayland-0",
        "HYPRLAND_INSTANCE_SIGNATURE":"test"}, clear=True)
    @patch("hyprland.shutil.which", return_value="/usr/bin/hyprctl")
    @patch("hyprland.os.access", return_value=False)
    @patch("hyprland.terminal_consent")
    def test_missing_permission_refused(self, consent, _access, _which, _uid):
        b = Hyprland(8, 960)
        with self.assertRaisesRegex(RuntimeError, "/dev/uinput"):
            b.start()
        consent.assert_not_called()
        self.assertIsNone(b.keyboard)


if __name__ == "__main__":
    unittest.main()
