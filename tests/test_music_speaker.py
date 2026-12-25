import os
import queue
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from abs_kids_player import i18n, music_speaker as M, oled_service, player_control, setup_server, vitals
from abs_kids_player.appliance_io import InputEvent
from abs_kids_player.config import AppConfig
from abs_kids_player.models import Chapter
from abs_kids_player.rotary_ui import VolumeFrame

SERVER = M.Server("10.0.0.2", "Music Assistant", 9000)


class Clock:
    now = 100.0

    def __call__(self):
        return self.now


class FakeProcess:
    returncode = None

    def __init__(self, command):
        self.command, self.pid = command, 4711

    def poll(self):
        return self.returncode

    def terminate(self):
        self.returncode = 0

    def wait(self, timeout=None):
        return 0


class SpeakerTest(unittest.TestCase):
    def setUp(self):
        self.clock, self.started, self.sent = Clock(), [], []
        self.status = {"mode": "stop", "mixer volume": 30}
        self.server, self.open, self.gone = SERVER, False, False

        def rpc(server, player, *words):
            if self.gone:
                raise OSError("gone")
            self.sent.append(words)
            return dict(self.status) if words[0] == "status" else {}

        def start(command):
            self.started.append(FakeProcess(command))
            return self.started[-1]

        self.speaker = M.MusicSpeaker(
            "Franz", find=lambda: self.server, rpc=rpc, start_process=start,
            sound_open=lambda pid: self.open, binary=lambda: "/usr/bin/squeezelite", clock=self.clock,
        )
        self.speaker._thread = SimpleNamespace(join=lambda *_: None)       # steps by hand
        self.speaker.configure(True)

    def step(self, seconds=0.5, times=1):
        for _ in range(times):
            self.clock.now += seconds
            self.speaker.step()
        return self.speaker.state

    def play(self, title="Lied"):
        self.status = {"mode": "play", "mixer volume": 30, "playlist_loop": [{"title": title, "artist": "Band"}]}
        self.open = True
        return self.step(times=4)

    def test_nothing_runs_while_switched_off(self):
        self.speaker.configure(False)
        self.assertEqual(self.step().phase, M.OFF)
        self.assertEqual(self.started, [])

    def test_missing_program_is_said(self):
        self.speaker._binary = lambda: None
        self.assertEqual(self.step().phase, M.MISSING)

    def test_searches_until_the_server_answers(self):
        self.server = None
        self.assertEqual(self.step().phase, M.SEARCHING)
        self.server = SERVER
        self.step(M.SEARCH_EVERY_SECONDS)
        self.assertEqual(self.speaker.state.phase, M.READY)
        command = self.started[0].command
        self.assertEqual(command[command.index("-s") + 1], "10.0.0.2")
        self.assertEqual(command[command.index("-r") + 1], "44100")

    def test_title_and_artist(self):
        state = self.play()
        self.assertEqual((state.phase, state.title, state.artist, state.volume), (M.PLAYING, "Lied", "Band", 30))

    def test_pause_counts_at_once_and_until_the_server_agrees(self):
        self.play()
        self.speaker.pause()
        self.assertEqual(self.speaker.state.phase, M.PAUSED)
        self.assertEqual(self.step().phase, M.PAUSED)                       # server still says "play"
        self.assertIn(("pause", 1), self.sent)
        self.status["mode"] = "stop"                                        # radio: stopped, not paused
        self.assertEqual(self.step(1.1).phase, M.PAUSED)
        self.speaker.play()
        self.assertEqual(self.step().phase, M.PLAYING)
        self.assertIn(("play",), self.sent)

    def test_pause_that_cannot_be_sent_ends_the_player(self):
        self.play()
        self.gone = True
        self.speaker.pause()
        self.assertEqual(self.step().phase, M.READY)
        self.assertEqual(self.started[0].returncode, 0)
        self.step(M.RESTART_SECONDS + 0.1)
        self.assertEqual(len(self.started), 2)

    def test_volume_is_kept_below_the_headphone_limit(self):
        self.speaker.configure(True, "headphones", 40)
        self.play()
        self.assertEqual(self.speaker.change_volume(50), 40)
        self.step()
        self.assertIn(("mixer", "volume", 40), self.sent)
        self.status["mixer volume"] = 90
        self.step(5, times=2)
        self.assertEqual(self.sent[-1], ("mixer", "volume", 40))

    def test_headphones_restart_the_player_on_the_other_device(self):
        self.play()
        self.speaker.configure(True, "headphones", 60)
        self.step()
        self.assertEqual(self.started[0].returncode, 0)
        self.assertIn("headphones", self.started[1].command)

    def test_lost_server_is_searched_again(self):
        self.step(times=3)
        self.gone, self.server = True, None
        self.step(5, times=M.LOST_AFTER_FAILURES + 1)
        self.assertEqual(self.speaker.state.phase, M.SEARCHING)

    def test_server_without_remote_control_still_plays(self):
        self.server = M.Server("10.0.0.2", "LMS", 0)
        self.open = True
        self.assertEqual(self.step(times=2).phase, M.PLAYING)
        self.speaker.pause()
        self.assertEqual(self.step().phase, M.READY)

    def test_search_answer(self):
        data = b"EIPAD\x0810.0.0.2NAME\x0fMusic AssistantJSON\x049000"
        self.assertEqual(M.parse_search_answer(data, "10.0.0.2"), SERVER)
        self.assertIsNone(M.parse_search_answer(b"Dxyz", "10.0.0.2"))
        self.assertEqual(M.parse_search_answer(b"EJSON\x03abc", "1.1.1.1").json_port, 0)


class BookOrMusicTest(unittest.TestCase):
    def setUp(self):
        self.both = M.MusicAndBook()
        self.music, self.silence = M.MusicState(M.PLAYING), M.MusicState(M.READY)

    def test_whoever_starts_last_is_heard(self):
        self.assertEqual(self.both.update(0, self.silence, True), "")
        self.assertEqual(self.both.update(1, self.music, True), "pause_book")
        self.assertEqual(self.both.update(2, self.music, False), "")
        self.assertEqual(self.both.update(3, self.music, True), "pause_music")
        self.assertEqual(self.both.update(4, M.MusicState(M.PAUSED), True), "")

    def test_book_goes_on_after_an_announcement(self):
        self.both.update(0, self.silence, True)
        self.both.update(1, self.music, True)
        self.both.update(2, self.music, False)
        self.assertEqual(self.both.update(9, self.silence, False), "resume_book")
        self.assertEqual(self.both.update(10, self.silence, True), "")

    def test_book_stays_paused_after_music_or_when_somebody_paused_it(self):
        for ending, touched in ((200, False), (9, True)):
            both = M.MusicAndBook()
            both.update(0, self.silence, True)
            both.update(1, self.music, True)
            both.update(2, self.music, False, touched=touched)
            self.assertEqual(both.update(ending, self.silence, False), "")

    def test_knobs(self):
        speaker = SimpleNamespace(state=M.MusicState(M.PLAYING, volume=30), toggles=0)
        speaker.toggle = lambda: setattr(speaker, "toggles", speaker.toggles + 1)
        speaker.change_volume = lambda difference: 30 + difference
        self.both.update(0, speaker.state, False)

        def turn(*events, now=1.0):
            events_queue = queue.SimpleQueue()
            for event in events:
                events_queue.put(event)
            seen, others = oled_service.take_music_input(events_queue, speaker, self.both, False, now)
            return seen, others.qsize()

        self.assertEqual(turn(InputEvent("volume", 2)), (VolumeFrame(40), 0))
        self.assertEqual(turn(InputEvent("nav_click", 0)), (True, 0))
        self.assertEqual(speaker.toggles, 1)
        self.assertEqual(turn(InputEvent("nav", 1)), (True, 0))             # back to the books ...
        self.assertEqual(turn(InputEvent("nav", 1), InputEvent("nav_click", 0)), (None, 2))
        self.assertEqual(turn(InputEvent("volume", -1))[0], VolumeFrame(25))  # ... the music goes on
        self.assertTrue(self.both.in_front(60, speaker.state, False))

    def test_night_timer_without_a_book(self):
        timer = oled_service.ManualSleepTimer()
        timer.set("15", None, 0, music=True)
        self.assertFalse(timer.tick(800, None, 0, True))
        self.assertTrue(timer.tick(101, None, 0, True))
        timer.set("chapter", None, 0, music=True)
        self.assertFalse(timer.active)


class ChapterTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        environment = patch.dict(os.environ, {"ABS_KIDS_PLAYER_STATE_DIR": self.folder.name})
        environment.start()
        self.addCleanup(environment.stop)
        self.jumps = []
        self.playback = SimpleNamespace(
            session=SimpleNamespace(library_item_id="b1", chapters=[Chapter(0, "Eins", 0, 60.5), Chapter(1, "Zwei", 60.5, 120)]),
            is_playing=False, current_time=0, seek_global=self.jumps.append,
            resume=lambda **_: setattr(self.playback, "is_playing", True),
        )

    def run_command(self, index, item):
        player_control.queue_web_player_command("chapter", index, text=item)
        menu = SimpleNamespace(update_playback=lambda *_: None)
        return oled_service.handle_web_player_commands(self.playback, menu, 30, False)

    def test_jump_to_the_exact_start_and_play(self):
        self.assertEqual(self.run_command(1, "b1"), (30, False, True, False))
        self.assertEqual(self.jumps, [60.5])
        self.assertTrue(self.playback.is_playing)

    def test_list_of_another_book_or_wrong_number_does_nothing(self):
        self.run_command(1, "b2")
        self.run_command(7, "b1")
        self.assertEqual(self.jumps, [])

    def test_list_for_the_phone(self):
        player_control.save_web_player_chapters("b1", self.playback.session.chapters)
        data = player_control.load_web_player_chapters()
        self.assertEqual(data["chapters"][1], {"title": "Zwei", "start": 60.5, "end": 120})
        (Path(self.folder.name) / player_control.CHAPTERS_NAME).write_text("[broken")
        self.assertEqual(player_control.load_web_player_chapters()["chapters"], [])


class VitalsTest(unittest.TestCase):
    def test_memory_and_temperature(self):
        with tempfile.TemporaryDirectory() as folder:
            memory, heat = Path(folder) / "meminfo", Path(folder) / "temp"
            memory.write_text("MemTotal: 430080 kB\nMemFree: 10240 kB\nMemAvailable: 215040 kB\nSwapTotal: 409600 kB\nSwapFree: 307200 kB\n")
            heat.write_text("71400\n")
            with patch.object(vitals, "MEMINFO", memory), patch.object(vitals, "TEMPERATURE", heat):
                self.assertEqual(vitals.vitals(), {"memoryUsed": 210, "memoryTotal": 420, "swapped": 100, "temperature": 71, "heat": "warn"})
                tiles = setup_server.render_vital_tiles(AppConfig(music_speaker_enabled=True), player_control.WebPlayerStatus(music="ready"))
                self.assertIn("210 MB", tiles)
                self.assertIn("71 °C", tiles)
                self.assertIn('class="value ok" data-music-phase', tiles)
                heat.unlink(), memory.write_text("")
                self.assertIsNone(vitals.vitals()["temperature"])
                self.assertIn("–", setup_server.render_vital_tiles(AppConfig(), player_control.WebPlayerStatus()))


class PageTest(unittest.TestCase):
    def test_music_takes_the_stage_unless_a_book_is_talking(self):
        def page(**status):
            status = player_control.WebPlayerStatus(**status)
            return setup_server.render_music_card(status) + setup_server.render_player_status_value(status)
        alone = page(music="playing")
        self.assertIn('class="music is-big"', alone)
        self.assertIn('class="stage hidden"', alone)
        talking = page(music="paused", title="Buch", is_playing=True)
        self.assertNotIn("is-big", talking)
        self.assertIn('class="stage"', talking)
        self.assertIn('class="stage"', page(music="ready"))

    def test_music_cover(self):
        status = {"mode": "play", "playlist_loop": [{"title": "Lied", "artwork_url": "http://ma/x.jpg"}]}
        self.assertEqual(M.state_from_status(status, False, "").cover, "http://ma/x.jpg")
        status["playlist_loop"][0]["artwork_url"] = "file:///etc/passwd"
        self.assertEqual(M.state_from_status(status, False, "").cover, "")
        self.assertIsNone(setup_server.load_music_cover("file:///etc/passwd"))
        answer = MagicMock()
        answer.__enter__.return_value = answer
        answer.read.return_value = b"<svg/>"
        answer.headers.get_content_type.return_value = "image/svg+xml"
        with patch.object(setup_server.urllib.request, "urlopen", return_value=answer):
            self.assertIsNone(setup_server.load_music_cover("http://ma/a"))
            answer.headers.get_content_type.return_value = "image/jpeg"
            self.assertEqual(setup_server.load_music_cover("http://ma/a")[1], "image/jpeg")

    def test_music_text_is_escaped(self):
        status = player_control.WebPlayerStatus(music="playing", music_title="<b>x</b>", music_artist="A&B")
        markup = setup_server.render_music_card(status)
        self.assertIn("&lt;b&gt;x", markup)
        self.assertNotIn("<b>x", markup)
        self.assertNotIn('class="music hidden"', markup)

    def test_switch_and_state(self):
        off = setup_server.render_music_speaker_card(AppConfig(), player_control.WebPlayerStatus(music="playing"))
        self.assertIn(">Off<", off)
        on = setup_server.render_music_speaker_card(
            AppConfig(music_speaker_enabled=True), player_control.WebPlayerStatus(music="searching"))
        self.assertIn("Looking for Music Assistant", on)

    def test_every_new_text_has_a_german_version(self):
        for text in [*setup_server.MUSIC_PHASES.values(), "Chapters", "Done", "Music on Franz"]:
            self.assertIn(text, i18n.WEB, text)


if __name__ == "__main__":
    unittest.main()
