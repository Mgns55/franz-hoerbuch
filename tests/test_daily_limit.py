from __future__ import annotations

import os
import tempfile
import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch

from abs_kids_player import daily_limit, mqtt_bridge, oled_service, setup_server
from abs_kids_player.config import AppConfig, valid_daily_limit_minutes
from abs_kids_player.listening_log import record_listening
from abs_kids_player.player_control import WebPlayerStatus


def book(place=0.0, chapters=(), playing=True, item="b"):
    marks = [SimpleNamespace(start=a, end=b) for a, b in chapters]
    return SimpleNamespace(session=SimpleNamespace(library_item_id=item, chapters=marks, duration=9000.0),
                           current_time=place, is_playing=playing)


class DailyLimitTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        environment = patch.dict(os.environ, {"ABS_KIDS_PLAYER_STATE_DIR": folder.name})
        environment.start()
        self.addCleanup(environment.stop)
        self.limit = daily_limit.DailyLimit()
        self.now = 0.0

    def listen(self, minutes, profile="Mia"):
        for _ in range(round(minutes)):
            record_listening("b", "Buch", 60, profile=profile)

    def ask(self, playback, minutes=30, profile="Mia"):
        self.now += 10
        return self.limit.update(self.now, minutes, profile, playback)

    def test_off_never_interferes(self):
        self.listen(500)
        self.assertEqual(self.ask(book(), minutes=0), "")
        self.assertFalse(self.limit.active)
        self.assertEqual(self.limit.left, -1)

    def test_warning_once_then_the_end_and_no_more_play(self):
        self.listen(20)
        self.assertEqual(self.ask(book()), "")
        self.assertEqual(self.limit.left, 600)
        self.listen(6)
        self.assertEqual([self.ask(book()), self.ask(book())], ["warn", ""])
        self.listen(4)
        self.assertEqual(self.ask(book()), "reached")
        self.assertEqual(self.ask(book(playing=False)), "")
        self.assertEqual(self.ask(book()), "blocked")
        self.assertEqual(self.ask(book(item="another")), "blocked")

    def test_chapter_that_is_nearly_over_may_end(self):
        self.listen(30)
        self.assertEqual(self.ask(book(800, [(0, 1000), (1000, 2000)])), "")
        self.assertEqual(self.ask(book(990, [(0, 1000), (1000, 2000)])), "")
        self.assertEqual(self.ask(book(1000, [(0, 1000), (1000, 2000)])), "reached")
        # going back is no way to go on
        self.assertEqual(self.ask(book(800, [(0, 1000), (1000, 2000)])), "blocked")

    def test_going_back_during_the_last_minutes_ends_it(self):
        self.listen(30)
        self.assertEqual(self.ask(book(1900, [(0, 2000)])), "")
        self.assertEqual(self.ask(book(100, [(0, 2000)])), "reached")

    def test_every_child_has_an_account_of_its_own(self):
        self.listen(30)
        self.assertEqual(self.ask(book()), "reached")
        self.assertEqual(self.ask(book(), profile="Ben"), "")
        self.assertEqual(self.limit.left, 1800)

    def test_more_time_counts_from_now(self):
        self.listen(50)
        self.assertEqual(self.ask(book()), "reached")
        self.limit.give_more(15)
        self.assertEqual(self.ask(book()), "")
        self.assertEqual(self.limit.left, 15 * 60)
        self.limit.give_more(0)
        self.assertEqual(self.ask(book()), "")
        self.assertFalse(self.limit.active)

    def test_more_time_is_for_today_only(self):
        daily_limit.add_extra("Mia", 30, "2026-01-01")
        self.assertEqual(daily_limit.load_extra("Mia", "2026-01-01"), 30)
        self.assertEqual(daily_limit.load_extra("Mia", date.today().isoformat()), 0)
        self.assertEqual(daily_limit.load_extra("Ben", "2026-01-01"), 0)

    def test_setting_page_and_home_assistant(self):
        self.assertEqual([valid_daily_limit_minutes(v) for v in ("60", 7, None)], [60, 0, 0])
        page = setup_server.render_daily_limit_card(AppConfig(daily_limit_minutes=90), WebPlayerStatus(), "")
        self.assertIn('<option value="90" selected>1:30 h</option>', page)
        self.assertIn('data-on="1"', page)
        full = mqtt_bridge.status_payload(WebPlayerStatus(limit_minutes=60, limit_left=0), 3600)
        self.assertEqual((full["limit_left"], full["limit_reached"]), (0, "ON"))
        off = mqtt_bridge.status_payload(WebPlayerStatus(), 3600)
        self.assertEqual((off["limit_left"], off["limit_reached"]), (None, "OFF"))
        topics = [topic for topic, _payload in mqtt_bridge.discovery_messages(WebPlayerStatus())]
        self.assertTrue(any(topic.endswith("/limit_reached/config") for topic in topics))
        with patch.object(mqtt_bridge, "queue_web_player_command") as queue:
            mqtt_bridge.handle_message(f"{mqtt_bridge.base_topic()}/command", "more_time")
        queue.assert_called_once_with("more_time", 15)
        self.assertEqual(oled_service.LIMIT_FRAME.top, "Enough for today!")


if __name__ == "__main__":
    unittest.main()
