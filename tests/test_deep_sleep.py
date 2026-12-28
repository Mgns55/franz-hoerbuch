import os
import queue
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from abs_kids_player.oled_service import make_way_for_update
from abs_kids_player import oled_service, player_control, setup_server
from abs_kids_player.appliance_io import InputEvent, Sh1122Display, Ssd1322Display
from abs_kids_player.config import AppConfig, valid_deep_sleep_minutes
from abs_kids_player.models import AudioTrack, PlaybackSession
from abs_kids_player.playback import GStreamerPlayback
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
            display.clear = lambda: None
            display.set_power(False)
            display.set_power(True)
            self.assertEqual(sent, [[0xAE], [0xAF]])

    def test_setting(self):
        self.assertEqual([valid_deep_sleep_minutes(value) for value in ("0", 30, "7", None)], [0, 30, 15, 15])

    def test_web_page_says_that_franz_sleeps(self):
        for asleep in (True, False):
            status = player_control.WebPlayerStatus(asleep=asleep)
            page = setup_server.render_status_panel(WifiStatus(True, "Z"), (True, "ok"), status)
            self.assertEqual('data-asleep="1"' in page, asleep)
            self.assertEqual("/assets/franz/sleep-dark.png" in page.split("data-buddy")[1].split("</button>")[0], asleep)
            self.assertNotIn("data-wake", page)


class MakeWayForUpdateTest(unittest.TestCase):
    def test_book_is_closed_and_the_download_waits(self):
        calls = []
        playback = SimpleNamespace(released=False, audio_cache=SimpleNamespace(on_hold=False))

        def release():
            calls.append("release")
            playback.released = True

        playback.release = release
        make_way_for_update(playback, True)
        make_way_for_update(playback, True)
        self.assertEqual((calls, playback.audio_cache.on_hold), (["release"], True))
        make_way_for_update(playback, False)
        self.assertFalse(playback.audio_cache.on_hold)


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        self.playback = playback = GStreamerPlayback()
        self.states = []
        playback.Gst = SimpleNamespace(State=SimpleNamespace(NULL="null", PLAYING="playing", PAUSED="paused"))
        playback.playbin = SimpleNamespace(set_state=self.states.append, set_property=lambda *_: None)
        tracks = [AudioTrack(1, 0, 100, "file:///1", ""), AudioTrack(2, 100, 100, "file:///2", "")]
        playback.session = PlaybackSession("s", "b", "T", "A", 200, 0, "", tracks, [])
        playback.current_time = 80
        self.switched = []
        playback.switch_track_in_background = self.switched.append

    def test_long_pause_closes_the_file_and_keeps_the_place(self):
        self.playback.is_playing = True
        self.playback.release()
        self.assertEqual(self.states, [])                    # never while something plays
        self.playback.pause(sync=False)
        self.playback.current_time = 150                     # the silent stream ran on
        self.playback.release()
        self.playback.release()
        self.assertEqual((self.states, self.playback.current_time), (["null"], 80))
        self.playback.resume()
        self.assertEqual(self.switched, [0])
        self.assertTrue(self.playback.is_playing)
        self.assertAlmostEqual(self.playback.current_time, 80, delta=9)
        self.assertFalse(self.playback.released)

    def test_jump_during_the_long_pause(self):
        self.playback.pause(sync=False)
        self.playback.release()
        self.playback.seek_global(130)
        self.assertEqual(self.switched, [])
        self.playback.resume()
        self.assertEqual((self.switched, self.playback.current_time), ([1], 130))


if __name__ == "__main__":
    unittest.main()
