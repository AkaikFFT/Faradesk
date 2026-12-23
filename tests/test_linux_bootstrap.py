import io
import unittest
from unittest.mock import patch, Mock

from linux_bootstrap import install_command, launch, preflight


class LinuxBootstrapTests(unittest.TestCase):
    def test_packages(self):
        for manager in ("apt", "pacman"):
            command = install_command("hyprland", manager)
            self.assertIn("xdg-desktop-portal-hyprland", command)
            self.assertNotIn("-Sy", command)
            self.assertNotIn("-y", command)
            self.assertNotIn("chmod", command)
            self.assertNotIn("xdg-desktop-portal-gnome", command)

    @patch("linux_bootstrap.subprocess.call", return_value=0)
    @patch("linux_bootstrap.preflight")
    def test_help_version_bypass(self, check, call):
        for arg in ("--help", "--version"):
            self.assertEqual(launch("linux", [arg]), 0)
            self.assertIn(arg, call.call_args.args[0])
        check.assert_not_called()

    @patch("linux_bootstrap.os.execv")
    @patch("linux_bootstrap.preflight", return_value=([], []))
    def test_ready_runs(self, check, execute):
        self.assertEqual(launch("hyprland", ["--port", "8766"]), 0)
        execute.assert_called_once()
        self.assertIn("hyprland", execute.call_args.args[1])
        self.assertIn("8766", execute.call_args.args[1])

    @patch("linux_bootstrap.os.geteuid", return_value=0, create=True)
    def test_root_refused(self, _uid):
        missing, blockers = preflight("linux")
        self.assertFalse(missing)
        self.assertIn("root", blockers[0])

    @patch("linux_bootstrap.os.execv")
    @patch("linux_bootstrap.distro", return_value="apt")
    @patch("linux_bootstrap.preflight", return_value=(["GI"], []))
    @patch("linux_bootstrap.subprocess.call")
    @patch("linux_bootstrap.shutil.which", return_value="/usr/bin/sudo")
    def test_piped_input_cannot_install(self, _which, call, check, distro, execute):
        with patch("linux_bootstrap.sys.stdin", io.StringIO("y\n")), patch("linux_bootstrap.sys.stderr", io.StringIO()):
            self.assertEqual(launch("linux", []), 1)
        call.assert_not_called()
        execute.assert_not_called()

    @patch("linux_bootstrap.os.execv")
    @patch("linux_bootstrap.distro", return_value="pacman")
    @patch("linux_bootstrap.preflight", side_effect=[(["GI"], []), ([], [])])
    @patch("linux_bootstrap.subprocess.call", return_value=0)
    @patch("linux_bootstrap.shutil.which", return_value="/usr/bin/sudo")
    def test_terminal_approved_install_then_launch(self, _which, call, check, distro, execute):
        stdin, stderr = Mock(), Mock()
        stdin.isatty.return_value = stderr.isatty.return_value = True
        stdin.readline.return_value = "y\n"
        with patch("linux_bootstrap.sys.stdin", stdin), patch("linux_bootstrap.sys.stderr", stderr):
            self.assertEqual(launch("linux", []), 0)
        self.assertEqual(call.call_args.args[0][:4], ["sudo", "pacman", "-S", "--needed"])
        self.assertEqual(check.call_count, 2)
        execute.assert_called_once()

    @patch("linux_bootstrap.os.execv")
    @patch("linux_bootstrap.distro", return_value="apt")
    @patch("linux_bootstrap.preflight", return_value=(["GI"], ["permission required"]))
    @patch("linux_bootstrap.subprocess.call")
    @patch("linux_bootstrap.shutil.which", return_value="/usr/bin/sudo")
    def test_blocker_prevents_install(self, _which, call, check, distro, execute):
        stdin, stderr = Mock(), Mock()
        stdin.isatty.return_value = stderr.isatty.return_value = True
        stdin.readline.return_value = "y\n"
        with patch("linux_bootstrap.sys.stdin", stdin), patch("linux_bootstrap.sys.stderr", stderr):
            self.assertEqual(launch("hyprland", []), 1)
        call.assert_not_called()
        execute.assert_not_called()


if __name__ == "__main__":
    unittest.main()
