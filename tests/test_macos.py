"""Portable macOS event/permission regression tests; never touch a real desktop."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from native import MacInput, require_macos_permissions


class MacPermissionsTest(TestCase):
    def services(self, screen, accessibility):
        quartz = SimpleNamespace(
            CGPreflightScreenCaptureAccess=Mock(return_value=screen),
            CGRequestScreenCaptureAccess=Mock(return_value=False),
        )
        ax = SimpleNamespace(
            AXIsProcessTrusted=Mock(return_value=accessibility),
            AXIsProcessTrustedWithOptions=Mock(return_value=False),
            kAXTrustedCheckOptionPrompt="AXPrompt",
        )
        return quartz, ax

    def test_existing_grants_do_not_prompt(self):
        q, ax = self.services(True, True)
        require_macos_permissions(q, ax)
        q.CGRequestScreenCaptureAccess.assert_not_called()
        ax.AXIsProcessTrustedWithOptions.assert_not_called()

    def test_missing_grants_registered_and_session_refused(self):
        q, ax = self.services(False, False)
        with self.assertRaisesRegex(RuntimeError, r"macOS permissions required: .*Screen.*Accessibility"):
            require_macos_permissions(q, ax)
        q.CGRequestScreenCaptureAccess.assert_called_once_with()
        ax.AXIsProcessTrustedWithOptions.assert_called_once_with({"AXPrompt": True})

    def test_grants_after_request_allow_start(self):
        q, ax = self.services(False, False)
        q.CGPreflightScreenCaptureAccess.side_effect = [False, True]
        ax.AXIsProcessTrusted.side_effect = [False, True]
        require_macos_permissions(q, ax)
        q.CGRequestScreenCaptureAccess.assert_called_once()
        ax.AXIsProcessTrustedWithOptions.assert_called_once()


class MacClickTest(TestCase):
    def make_input(self):
        driver = MacInput.__new__(MacInput)
        driver.q = SimpleNamespace(
            kCGEventLeftMouseDown=1, kCGEventLeftMouseUp=2, kCGMouseButtonLeft=0,
            kCGEventRightMouseDown=3, kCGEventRightMouseUp=4, kCGMouseButtonRight=1,
            kCGEventOtherMouseDown=5, kCGEventOtherMouseUp=6, kCGMouseButtonCenter=2,
            kCGMouseEventClickState=10,
            CGEventCreateMouseEvent=Mock(side_effect=lambda *a: list(a)),
            CGEventSetIntegerValueField=Mock(),
        )
        driver.post = Mock()
        driver.point = (100,100)
        driver.buttons = set()
        driver.clicks = {}
        driver.click_interval = .5
        return driver

    def test_quartz_click_count_for_double_click_and_reset(self):
        driver = self.make_input()
        with patch("native.time.monotonic", side_effect=[1.0,1.05,1.2,1.25,2.0,2.05]):
            for _ in range(3):
                driver.button(272, True)
                driver.button(272, False)
        self.assertEqual(
            [x.args[-1] for x in driver.q.CGEventSetIntegerValueField.call_args_list],
            [1,1,2,2,1,1],
        )
        self.assertEqual(driver.post.call_count,6)
        self.assertFalse(driver.buttons)

    def test_far_apart_clicks_not_double_click(self):
        driver = self.make_input()
        with patch("native.time.monotonic",side_effect=[1.0,1.05,1.2,1.25]):
            driver.button(272,True)
            driver.button(272,False)
            driver.point=(150,100)
            driver.button(272,True)
            driver.button(272,False)
        self.assertEqual(
            [x.args[-1] for x in driver.q.CGEventSetIntegerValueField.call_args_list],
            [1,1,1,1],
        )
