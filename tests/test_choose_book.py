import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from abs_kids_player import library_cache, oled_service, player_control, setup_server
from abs_kids_player.config import AppConfig
from abs_kids_player.models import Book
from abs_kids_player.rotary_ui import CommandType


class ChooseBookTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for patcher in (
            patch.dict(os.environ, {"ABS_KIDS_PLAYER_STATE_DIR": folder.name}),
            patch.dict(oled_service.PENDING_BOOK, {"id": ""}),
            patch.dict(oled_service.NEXT_BOOK, {"id": "", "title": ""}),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.books = [
            Book("b1", "Eins", "A", 100, "", current_time=40, progress=0.4),
            Book("b2", "Zwei", "B", 100, "", current_time=100, progress=1.0),
            Book("podcast:x", "Mikado", "NDR", 0, ""),
        ]
        self.log = []
        self.menu = SimpleNamespace(
            books=self.books, update_playback=lambda *_: None, set_session=lambda *_, **__: self.log.append("screen"),
            set_books=lambda books: None, reset_to_library=lambda: None,
        )
        self.playback = SimpleNamespace(
            session=None, is_playing=False, current_time=0, stop=lambda: None,
            pause=lambda sync: self.log.append("pause"), resume=lambda **_: self.log.append("resume"),
            set_volume_state=lambda *state: self.log.append(state),
        )

    def send(self, action, item="", volume=30, muted=False):
        player_control.queue_web_player_command(action, text=item)
        return oled_service.handle_web_player_commands(self.playback, self.menu, volume, muted)

    def start(self):
        return oled_service.pending_book_command(self.menu, self.playback)

    def test_starts_where_it_was_left(self):
        self.send("play_book", "b1")
        command = self.start()
        self.assertEqual((command.type, command.book_id, command.resume_time, command.start_over),
                         (CommandType.PLAY_BOOK, "b1", 40, False))
        self.assertIsNone(self.start())

    def test_finished_book_starts_from_the_beginning(self):
        self.send("play_book", "b2")
        self.assertTrue(self.start().start_over)

    def test_unknown_book_is_ignored(self):
        self.send("play_book", "nope")
        self.assertIsNone(self.start())

    def test_present_book_keeps_its_place_or_goes_on(self):
        self.playback.session, self.playback.is_playing = SimpleNamespace(library_item_id="b2"), True
        self.send("play_book", "b1")
        self.assertIsNotNone(self.start())
        self.assertEqual(self.log, ["pause"])
        self.playback.is_playing = False
        self.send("play_book", "b2")
        self.assertIsNone(self.start())
        self.assertEqual(self.log, ["pause", "resume", "screen"])

    def test_chosen_while_muted_can_be_heard(self):
        self.assertEqual(self.send("play_book", "b1", volume=0, muted=True)[:2],
                         (oled_service.DEFAULT_UNMUTE_VOLUME_PERCENT, False))

    def test_next_book_is_remembered_and_forgotten(self):
        self.send("next_book", "b1")
        self.assertEqual(player_control.load_next_book(), ("b1", "Eins"))
        self.send("play_book", "b1")
        self.start()
        self.assertEqual(player_control.load_next_book(), ("", ""))
        self.send("next_book", "b2")
        self.send("next_book", "")
        self.assertEqual(oled_service.NEXT_BOOK["id"], "")

    def test_list_for_the_phone(self):
        config = AppConfig(server_url="https://a", token="t")
        library_cache.save_cached_books(config, self.books)
        with patch.object(setup_server, "load_config", return_value=config):
            books = setup_server.library_payload()["books"]
        self.assertEqual([book["position"] for book in books], [40, 0, 0])
        self.assertEqual([book["finished"] for book in books], [False, True, False])
        self.assertEqual([book["cover"] for book in books], ["/player/cover?id=b1&small=1", "/player/cover?id=b2&small=1", ""])

    def test_series_are_folders_like_in_the_menu(self):
        books = [
            Book("a", "Bande: Zehn", "A", 9, "", series_name="Bande", series_sequence="10"),
            Book("x", "Solo", "A", 9, "", series_name="Allein", series_sequence="1"),
            Book("b", "Bande: Zwei", "A", 9, "", series_name="Bande", series_sequence="2"),
        ]
        for grouped, expected in (
            (True, [("b", "Bande", "Zwei"), ("a", "Bande", "Zehn"), ("x", "", "")]),
            (False, [("a", "", ""), ("x", "", ""), ("b", "", "")]),
        ):
            config = AppConfig(server_url="https://a", token="t", group_series=grouped)
            library_cache.save_cached_books(config, books)
            with patch.object(setup_server, "load_config", return_value=config):
                listed = setup_server.library_payload()["books"]
            self.assertEqual([(book["id"], book["series"], book["short"]) for book in listed], expected)


if __name__ == "__main__":
    unittest.main()
