import os
import queue
import tempfile
import unittest
from unittest.mock import patch

from abs_kids_player import oled_service, player_control, setup_server
from abs_kids_player.appliance_io import InputEvent, Sh1122Display, Ssd1322Display
from abs_kids_player.config import AppConfig, valid_deep_sleep_minutes
from abs_kids_player.wifi import WifiStatus


class DeepSleepTest(unittest.TestCase):
    def test_only_when_quiet_and_set_up(self):
        ready = AppConfig(server_url="https://a", token="t")
        self.assertEqual(ready.deep_sleep_minutes, 15)
        self.assertFalse(oled_service.may_sleep_deeply(ready, 899, 0, True))
        self.assertTrue(oled_service.may_sleep_deeply(ready, 900, 0, True))
        self.assertFalse(oled_service.may_sleep_deeply(ready, 900, 0, False))
        self.assertFalse(oled_service.may_sleep_deeply(AppConfig(), 9000, 0, True))
        ready.deep_sleep_minutes = 0
        self.assertFalse(oled_service.may_sleep_deeply(ready, 90000, 0, True))

    def test_a_press_wakes_a_turn_does_not(self):
        for names, awake in ((("nav", "volume"), False), (("nav", "nav_click"), True), (("volume_click",), True), ((), False)):
            events = queue.SimpleQueue()
            for name in names:
                events.put(InputEvent(name, 1))
            self.assertEqual(oled_service.pressed_awake(events), awake)
            self.assertTrue(events.empty())

    def test_command_from_the_web_page_is_seen_but_not_taken(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {"ABS_KIDS_PLAYER_STATE_DIR": folder}):
            self.assertFalse(player_control.web_player_command_waits())
            player_control.queue_web_player_command("play")
            self.assertTrue(player_control.web_player_command_waits())
            self.assertEqual([command.action for command in player_control.consume_web_player_commands()], ["play"])
            self.assertFalse(player_control.web_player_command_waits())

    def test_both_displays_have_a_switch(self):
        for kind in (Sh1122Display, Ssd1322Display):
            sent = []
            display = kind.__new__(kind)
            display.command = sent.append
            display.set_power(False)
            display.set_power(True)
            self.assertEqual(sent, [[0xAE], [0xAF]])

    def test_setting(self):
        self.assertEqual([valid_deep_sleep_minutes(value) for value in ("0", 30, "7", None)], [0, 30, 15, 15])

    def test_web_page_says_that_franz_sleeps(self):
        for asleep in (True, False):
            status = player_control.WebPlayerStatus(asleep=asleep)
            page = setup_server.render_status_panel(WifiStatus(True, "Z"), (True, "ok"), status)
            self.assertEqual('class="book-rest asleep"' in page, asleep)


if __name__ == "__main__":
    unittest.main()
