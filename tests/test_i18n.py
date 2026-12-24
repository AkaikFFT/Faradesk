import io
import unittest
from unittest.mock import patch
import i18n
from desk import select_backend
from native import terminal_consent
import threading

class LocalizationTests(unittest.TestCase):
    def tearDown(self):
        i18n.set_language("en")

    def test_cli_precedence_and_no_terminal_prompt(self):
        with patch.dict("os.environ",{"FARADESK_LANG":"ru"}):
            self.assertEqual(i18n.configure_language(["--lang","en"]), "en")
            self.assertEqual(i18n.configure_language([],interactive=False), "ru")

    def test_interactive_menu_accepts_both_languages(self):
        for choice,lang in (("bad\n2\n","ru"),("1\n","en"),("\n","en")):
            stdin,stdout=io.StringIO(choice),io.StringIO()
            stdin.isatty=stdout.isatty=lambda:True
            with patch.dict("os.environ",{},clear=True),patch("sys.stdin",stdin),patch("sys.stdout",stdout):
                self.assertEqual(i18n.configure_language([]),lang)
                self.assertIn("Language / Язык",stdout.getvalue())

    def test_noninteractive_input_is_not_consumed(self):
        with patch.dict("os.environ",{},clear=True),patch("sys.stdin",io.StringIO("y\n")):
            import sys
            self.assertEqual(i18n.configure_language([]),"en")
            self.assertEqual(sys.stdin.readline(),"y\n")

    def test_localized_platform_errors_and_consent_refusal(self):
        for lang,expected,consent in (
            ("en","Unsupported operating system","interactive local terminal"),
            ("ru","Неподдерживаемая ОС","интерактивном локальном терминале")):
            i18n.set_language(lang)
            with self.assertRaisesRegex(ValueError,expected):
                select_backend(system="other")
            with patch("sys.stdin",io.StringIO()),self.assertRaisesRegex(RuntimeError,consent):
                terminal_consent(threading.Event())
