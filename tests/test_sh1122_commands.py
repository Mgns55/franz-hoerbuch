from __future__ import annotations

import unittest

from PIL import Image, ImageDraw

from abs_kids_player.appliance_io import Sh1122Display
from abs_kids_player.boot_splash import BootSplashDisplay


class Panel:
    """Reads commands as the SH1122 does: some take a second byte, whatever that byte is."""

    TWO_BYTES = {0x81, 0xA8, 0xAD, 0xB0, 0xD3, 0xD5, 0xD9, 0xDB, 0xDC}

    def __init__(self):
        self.waiting = None
        self.on = True
        self.contrast = 0x80
        self.lit = False

    def command(self, values):
        for value in values:
            if self.waiting is not None:
                if self.waiting == 0x81:
                    self.contrast = value
                self.waiting = None
            elif value in self.TWO_BYTES:
                self.waiting = value
            elif value in (0xAE, 0xAF):
                self.on = value == 0xAF

    def data(self, values):
        self.lit = any(values)


class Sh1122CommandTest(unittest.TestCase):
    def setUp(self):
        self.panel = Panel()
        self.display = object.__new__(Sh1122Display)
        self.display.image = Image.new("L", (256, 64), 255)
        self.display.draw = ImageDraw.Draw(self.display.image)
        self.display.command = self.panel.command
        self.display.data = self.panel.data

    def test_panel_goes_off_after_a_picture_and_comes_back(self):
        self.display.flush()
        self.assertTrue(self.panel.lit)
        self.display.set_power(False)
        self.assertEqual((self.panel.on, self.panel.lit), (False, False))
        self.display.set_power(True)
        self.assertTrue(self.panel.on)

    def test_no_picture_leaves_a_command_half_said(self):
        self.display.flush()
        self.assertIsNone(self.panel.waiting)
        self.display.command([0x81, 0x04])
        self.assertEqual(self.panel.contrast, 0x04)

    def test_boot_splash_leaves_no_command_half_said(self):
        splash = object.__new__(BootSplashDisplay)
        splash.display_type = "sh1122"
        splash.command, splash.data = self.panel.command, self.panel.data
        splash.show(None)
        self.assertIsNone(self.panel.waiting)


if __name__ == "__main__":
    unittest.main()
