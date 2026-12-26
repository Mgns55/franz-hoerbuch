from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from abs_kids_player import player_control, setup_server
from abs_kids_player.api import AudiobookshelfClient
from abs_kids_player.config import AppConfig
from abs_kids_player.models import Book, Chapter
from abs_kids_player.oled_service import current_chapter, current_chapter_title
from abs_kids_player.wifi import WifiStatus


def book(number: int, place: float, heard: float, **more) -> Book:
    return Book(f"b{number}", f"Buch {number}", "A", 1000, "", current_time=place, progress=place / 1000, last_played=heard, **more)


class StartPageTest(unittest.TestCase):
    def recent(self, books):
        with patch.object(setup_server, "load_config", return_value=AppConfig()), \
             patch.object(setup_server, "load_cached_books", return_value=books):
            return [entry["id"] for entry in setup_server.recent_books_payload()["books"]]

    def test_begun_books_the_last_heard_first(self):
        books = [book(1, 100, 5), book(2, 0, 0), book(3, 200, 9), book(4, 1000, 10), book(5, 300, 7),
                 book(6, 40, 1), book(7, 50, 2), book(8, 60, 11, is_finished=True)]
        self.assertEqual(self.recent(books), ["b3", "b5", "b1", "b7"])
        self.assertEqual(self.recent([book(2, 0, 0)]), [])

    def test_time_of_last_listening_comes_from_audiobookshelf(self):
        client = AudiobookshelfClient("http://example.test", "t")
        answers = {
            "/api/me": {"mediaProgress": [{"libraryItemId": "b", "currentTime": 9, "progress": .1, "lastUpdate": 1_700_000_000_000}]},
            "/api/libraries/l/series": {"results": []},
            "/api/libraries/l/items": {"results": [{"id": "b", "media": {"duration": 90, "metadata": {"title": "T"}}}]},
        }
        with patch.object(client, "request", lambda _method, path, **_: answers[path]):
            self.assertEqual(client.get_books("l")[0].last_played, 1_700_000_000)

    def test_end_of_the_present_chapter(self):
        chapters = [Chapter(1, "Eins", 0, 60), Chapter(2, "Zwei", 60, 200)]
        playback = SimpleNamespace(session=SimpleNamespace(chapters=chapters), current_time=70)
        self.assertEqual((current_chapter(playback).end, current_chapter_title(playback)), (200, "Zwei"))
        self.assertIsNone(current_chapter(SimpleNamespace(session=None)))
        status = player_control.WebPlayerStatus(title="T", chapter_end=200)
        self.assertEqual(setup_server.player_status_payload(status)["chapterEnd"], 200)

    def test_one_line_says_whether_all_is_well(self):
        for wifi, server, ok in ((True, True, "1"), (False, True, "0"), (True, False, "0")):
            page = setup_server.render_status_panel(WifiStatus(wifi, "Z"), (server, "x"))
            self.assertIn(f'data-health data-ok="{ok}"', page)


if __name__ == "__main__":
    unittest.main()
