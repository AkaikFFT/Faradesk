"""Portable Windows adapter regression tests; never touch a real desktop."""
import unittest
from unittest.mock import Mock
from native import WindowsInput, windows_primary_monitor, draw_windows_cursor, win_scan


class WindowsTest(unittest.TestCase):
    def test_select_primary_monitor_not_virtual_or_first(self):
        monitors = [
            {"left": -1920, "top": 0, "width": 4480, "height": 1440},
            {"left": -1920, "top": 0, "width": 1920, "height": 1080},
            {"left": 0, "top": 0, "width": 2560, "height": 1440},
        ]
        self.assertEqual(windows_primary_monitor(monitors), monitors[2])
        self.assertEqual(windows_primary_monitor(monitors[:2]), monitors[1])
        with self.assertRaises(RuntimeError):
            windows_primary_monitor(monitors[:1])

    def test_native_cursor_marker(self):
        image = Mock(width=1280,height=720)
        draw = Mock()
        monitor = {"left": -100, "top": 20, "width": 2560, "height": 1440}
        draw_windows_cursor(image, (1180, 740), monitor, draw)
        args, kwargs = draw.Draw.return_value.polygon.call_args
        self.assertEqual(args[0][0], (640,360))
        self.assertEqual(kwargs["fill"], "white")
        draw.reset_mock()
        draw_windows_cursor(image, None, monitor, draw)
        draw_windows_cursor(image, (-101, 20), monitor, draw)
        draw.Draw.assert_not_called()

    def test_pause_uses_virtual_key_not_unsupported_scan(self):
        b = WindowsInput.__new__(WindowsInput)
        b.Key = lambda *args: args
        b.send = Mock()
        b.key(119, True)
        b.key(119, False)
        self.assertEqual([x.args for x in b.send.call_args_list],
                         [(1,(0x13,0,0,0,0)),(1,(0x13,0,2,0,0))])

    def test_extended_and_physical_scancodes(self):
        for code, scan in [(96,28),(97,29),(98,53),(99,55),(100,56),(111,83),(125,91)]:
            self.assertEqual(win_scan(code), (scan,True))
        self.assertEqual(win_scan(30), (30,False))
        self.assertEqual(win_scan(54), (54,False))
