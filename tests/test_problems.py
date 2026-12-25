import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image, ImageDraw

from abs_kids_player import appliance_io, i18n, oled_art, problems, setup_server
from abs_kids_player.api import AudiobookshelfError
from abs_kids_player.oled_service import problem_frame


class ProblemsTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        environment = {"ABS_KIDS_PLAYER_STATE_DIR": directory.name, "CHAPTER_LANGUAGE": "de",
                       "ABS_KIDS_PLAYER_CONFIG_PATH": directory.name + "/config.json"}
        for patcher in (mock.patch.dict(os.environ, environment),
                        mock.patch.object(problems, "live_problems", return_value={}),
                        mock.patch.object(problems.socket, "gethostname", return_value="franz")):
            patcher.start()
            self.addCleanup(patcher.stop)
        i18n.forget_language()
        self.addCleanup(i18n.forget_language)

    def test_every_problem_is_complete_in_both_languages(self):
        for code, kind in problems.KINDS.items():
            self.assertIn(kind.mood, oled_art.MOODS)
            for words in (kind.de, kind.en):
                with self.subTest(code=code, title=words.title):
                    self.assertTrue(words.title and words.explanation and words.steps)
                    self.assertTrue(words.headline or not kind.serious)

    def test_headlines_fit_the_display_without_being_cut(self):
        for code, kind in problems.KINDS.items():
            for words in (kind.de, kind.en):
                lines = oled_art.wrap_two(words.headline, oled_art.font("bold", 15), 177)
                self.assertNotIn("…", "".join(lines), (code, words.headline))

    def test_errors_are_told_apart(self):
        cases = {
            "Could not reach Audiobookshelf: [Errno 113]": "server",
            "Audiobookshelf request timed out.": "server",
            "Audiobookshelf returned 502: Bad gateway": "server",
            "Audiobookshelf login failed with 401: Unauthorized": "login",
            "Audiobookshelf returned 401: Unauthorized": "login",
            "No accessible libraries were found for this token.": "no_books",
            "GStreamer: could not decode stream": "playback",
        }
        for message, code in cases.items():
            self.assertEqual(problems.classify(AudiobookshelfError(message)), code, message)

    def test_reported_until_resolved(self):
        frame = problem_frame("server", "Could not reach Audiobookshelf")
        self.assertEqual((frame.code, frame.bottom), ("server", "franz.local"))
        page = problems.render_problems()
        self.assertIn("Audiobookshelf ist nicht erreichbar", page)
        self.assertIn("Das hilft", page)
        self.assertIn("server · Could not reach Audiobookshelf", page)
        problems.resolve("server")
        self.assertEqual(problems.render_problems(), "")

    def test_old_reports_disappear(self):
        problems.report("internal", "x", now=1000)
        self.assertTrue(problems.current_problems(now=1500))
        self.assertFalse(problems.current_problems(now=1000 + 3601))

    def test_same_problem_does_not_wear_out_the_card(self):
        problems.report("server", "x", now=1000)
        with mock.patch.object(problems, "_save") as save:
            problems.report("server", "x", now=1100)
            save.assert_not_called()

    def test_secrets_and_markup_never_reach_the_page(self):
        problems.report("playback", '<script>alert(1)</script> http://x/a?token=abc123&b=1 Bearer eyJhbGc.xyz "password": "geheim"')
        page = problems.render_problems()
        for secret in ("abc123", "eyJhbGc", "geheim", "<script"):
            self.assertNotIn(secret, page)

    def test_broken_file_and_unwritable_card_are_survived(self):
        problems.problems_path().write_text("{nope")
        self.assertEqual(problems.current_problems(), [])
        with mock.patch.object(problems, "_save", side_effect=OSError("read-only")):
            problems.report("server", "x")

    def test_device_itself(self):
        real = Path.exists
        with mock.patch.object(problems, "on_raspberry_pi", return_value=True), \
             mock.patch.object(problems, "sound_card_missing", return_value=True), \
             mock.patch.object(problems, "uptime_seconds", return_value=9999.0), \
             mock.patch.object(Path, "exists", lambda p: False if str(p) == "/dev/spidev0.0" else real(p)):
            found = problems.look_around()
        self.assertGreaterEqual(set(found), {"display", "sound"})
        self.assertFalse([code for code in problems.KINDS if "power" in code])     # nobody can act on it
        self.assertNotIn("player", found)            # explained by the missing display

    def test_page_has_the_cards(self):
        problems.report("login", "Audiobookshelf returned 401")
        self.assertIn("{problems}", setup_server.PAGE)
        self.assertIn("Anmeldung bei Audiobookshelf", problems.render_problems())
        self.assertEqual(json.loads(problems.problems_path().read_text())["login"]["detail"], "Audiobookshelf returned 401")

    def test_display_shows_every_problem(self):
        display = object.__new__(appliance_io.Sh1122Display)
        display.image = Image.new("L", (256, 64), 0)
        display.draw = ImageDraw.Draw(display.image)
        display.flush = lambda: None
        display.battery = display.covers = None
        for code in problems.KINDS:
            display.show(problem_frame(code))
            self.assertGreater(sum(v > 100 for v in display.image.crop((75, 0, 256, 64)).tobytes()), 100)


if __name__ == "__main__":
    unittest.main()
