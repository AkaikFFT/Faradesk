"""Portable adapter logic tests; no desktop or permission is accessed."""
import unittest
from native import Native, mac_key, win_scan

class FakeInput:
    def __init__(self):
        self.events=[]
    def move(self,*a):self.events.append(("move",*a))
    def key(self,*a):self.events.append(("key",*a))
    def button(self,*a):self.events.append(("button",*a))
    def wheel(self,*a):self.events.append(("wheel",*a))

class NativeTest(unittest.TestCase):
    def test_windows_scancode(self):
        self.assertEqual(win_scan(19),(19,False))
        self.assertEqual(win_scan(125),(91,True))
        self.assertEqual(win_scan(111),(83,True))
        with self.assertRaises(ValueError):win_scan(200)
    def test_mac_physical_map(self):
        self.assertEqual(mac_key(30),0)
        self.assertEqual(mac_key(42),56)
        self.assertEqual(mac_key(48),11)
        self.assertEqual(mac_key(29),59)
        with self.assertRaises(ValueError):mac_key(200)
    def test_relative_monitor_and_release(self):
        b=Native(12,1280);b.driver=FakeInput()
        b.monitor={"left":100,"top":-40};b.size=(101,201)
        b.event(("move",.5,.5))
        b.event(("button",272,1));b.event(("key",42,1))
        b.event(("wheel",0,2))
        b.dispose()
        self.assertEqual(b.driver.events[:4],[("move",150,60),("button",272,1),("key",42,1),("wheel",0,2)])
        self.assertIn(("button",272,0),b.driver.events)
        self.assertIn(("key",42,0),b.driver.events)
        self.assertFalse(b.pressed)
        with self.assertRaises(RuntimeError):b.event(("key",30,1))
