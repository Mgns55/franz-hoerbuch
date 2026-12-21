"""Language chosen on the web page: German (default on the device) or English."""
import json
import os
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from abs_kids_player import config, i18n, mqtt_bridge
from abs_kids_player.player_control import WebPlayerStatus


class LanguageTestCase(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "config.json"
        patcher = mock.patch.dict(os.environ, {"ABS_KIDS_PLAYER_CONFIG_PATH": str(self.path)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.directory.cleanup)
        self.addCleanup(i18n.forget_language)
        i18n.forget_language()

    def choose(self, language):
        config.save_config(replace(config.load_config(), language=language))


class ChosenLanguageTest(LanguageTestCase):
    def test_valid_language(self):
        self.assertEqual(config.valid_language("EN"), "en")
        self.assertEqual(config.valid_language("de-DE"), "de")
        self.assertEqual(config.valid_language("fr"), "")
        self.assertEqual(config.valid_language(None), "")
        self.assertEqual(config.AppConfig().language, "")

    def test_service_language_until_somebody_chooses(self):
        with mock.patch.dict(os.environ, {"CHAPTER_LANGUAGE": "de"}):
            self.assertEqual(i18n.language(), "de")
            self.assertEqual(i18n.display("No books"), "Keine Bücher")

    def test_choice_beats_the_service_language_and_needs_no_restart(self):
        with mock.patch.dict(os.environ, {"CHAPTER_LANGUAGE": "de"}):
            self.choose("en")
            self.assertEqual(i18n.language(), "en")
            self.assertEqual(i18n.display("No books"), "No books")
            self.assertEqual(i18n.web_text("Settings"), "Settings")
            self.choose("de")
            self.assertEqual(i18n.display("No books"), "Keine Bücher")
            self.assertEqual(json.loads(self.path.read_text())["language"], "de")

    def test_other_process_sees_the_change_within_a_second(self):
        with mock.patch.dict(os.environ, {"CHAPTER_LANGUAGE": "de"}):
            self.assertEqual(i18n.language(), "de")
            data = {"language": "en"}
            self.path.write_text(json.dumps(data))        # written by the web service
            later = i18n.time.monotonic() + i18n.CONFIG_CHECK_SECONDS + 0.1
            with mock.patch.object(i18n.time, "monotonic", return_value=later):
                self.assertEqual(i18n.language(), "en")

    def test_broken_config_falls_back(self):
        self.path.write_text("{ nope")
        with mock.patch.dict(os.environ, {"CHAPTER_LANGUAGE": "de"}):
            self.assertEqual(i18n.language(), "de")


class WebPageLanguageTest(LanguageTestCase):
    def test_card_is_bilingual_and_marks_the_current_language(self):
        from abs_kids_player.setup_server import render_language_card

        with mock.patch.dict(os.environ, {"CHAPTER_LANGUAGE": "de"}):
            card = render_language_card(config.load_config())
        self.assertIn("Sprache · ", card)
        self.assertIn("Language", card)
        self.assertIn('action="/settings/language"', card)
        self.assertIn("data-reload", card)
        self.assertIn('value="de" checked', card)
        self.assertNotIn('value="en" checked', card)

    def test_posting_english_saves_it(self):
        from abs_kids_player.setup_server import SetupHandler

        handler = object.__new__(SetupHandler)
        handler.post_fields = mock.Mock(return_value={"language": ["en"]})
        handler.redirect_home = mock.Mock()
        handler.handle_language_setting_post()
        self.assertEqual(config.load_config().language, "en")
        handler.redirect_home.assert_called_once_with()

        handler.post_fields = mock.Mock(return_value={"language": ["klingonisch"]})
        handler.handle_language_setting_post()
        self.assertEqual(config.load_config().language, "en")

    def test_whole_page_follows_the_choice(self):
        from abs_kids_player import setup_server

        page = "<html lang=\"en\"><h2>Settings</h2></html>"
        with mock.patch.dict(os.environ, {"CHAPTER_LANGUAGE": "de"}):
            self.assertIn("Einstellungen", i18n.html_page(page))
            self.choose("en")
            self.assertEqual(i18n.html_page(page), page)
            self.assertIn("cannot be reached", setup_server.service_worker_script())
            self.assertEqual(setup_server.web_app_manifest()["lang"], "en")
            self.choose("de")
            self.assertIn("nicht erreichbar", setup_server.service_worker_script())
            self.assertEqual(setup_server.web_app_manifest()["description"], "Franz und Franz Pro")


class HomeAssistantLanguageTest(LanguageTestCase):
    def test_names_follow_the_choice_but_ids_stay(self):
        status = WebPlayerStatus(headphones_available=True, output="headphones")
        german = dict(mqtt_bridge.discovery_messages(status))
        self.assertEqual(mqtt_bridge.status_payload(status, 0)["output"], "Kopfhörer")
        self.choose("en")
        english = dict(mqtt_bridge.discovery_messages(status))
        self.assertEqual(mqtt_bridge.status_payload(status, 0)["output"], "Headphones")
        self.assertEqual(set(german), set(english))
        volume = next(topic for topic in english if topic.endswith("/volume/config"))
        self.assertEqual(german[volume]["name"], "Lautstärke")
        self.assertEqual(english[volume]["name"], "Volume")
        self.assertEqual(german[volume]["unique_id"], english[volume]["unique_id"])
        with mock.patch("abs_kids_player.mqtt_bridge.queue_web_player_command") as queue:
            mqtt_bridge.handle_message(f"{mqtt_bridge.base_topic()}/output/set", "Kopfhörer")
            mqtt_bridge.handle_message(f"{mqtt_bridge.base_topic()}/output/set", "Headphones")
        self.assertEqual([c.kwargs["text"] for c in queue.call_args_list], ["headphones", "headphones"])


class DisplayLanguageTest(LanguageTestCase):
    def test_display_redraws_when_the_language_changes(self):
        from PIL import Image, ImageDraw
        from abs_kids_player import appliance_io
        from abs_kids_player.rotary_ui import TwoLineFrame

        display = object.__new__(appliance_io.Ssd1322Display)
        display.image = Image.new("L", (256, 64), 0)
        display.draw = ImageDraw.Draw(display.image)
        display.font_screen_saver = None
        display.font_top = None
        display.flush = lambda: None
        display.battery = (80, False)
        display.flipped = False
        frame = TwoLineFrame("No books", "Check connection")
        with mock.patch.dict(os.environ, {"CHAPTER_LANGUAGE": "de"}):
            display.show(frame)
            german = display.image.tobytes()
            self.choose("en")
            display.show(frame)
            self.assertNotEqual(display.image.tobytes(), german)


if __name__ == "__main__":
    unittest.main()
