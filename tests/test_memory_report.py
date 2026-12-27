from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from abs_kids_player import memory_report, oled_service, setup_server


class MemoryReportTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        environment = patch.dict(os.environ, {"ABS_KIDS_PLAYER_STATE_DIR": folder.name})
        environment.start()
        self.addCleanup(environment.stop)

    def test_log_keeps_the_newest_lines(self):
        for number in range(memory_report.LOG_LINES + 20):
            memory_report.append(f"entry {number}")
        lines = memory_report.log_path().read_text().splitlines()
        self.assertEqual((len(lines), lines[-1]), (memory_report.LOG_LINES, f"entry {memory_report.LOG_LINES + 19}"))

    def test_books_are_streamed_over_http_1(self):
        # HTTP/2 in libsoup 3.6.5 pulls the whole book into memory, see playback.py
        clean = {key: value for key, value in os.environ.items() if key != "SOUP_FORCE_HTTP1"}
        code = "import os, abs_kids_player.playback; print(os.environ['SOUP_FORCE_HTTP1'])"
        done = subprocess.run([sys.executable, "-c", code], env=clean, capture_output=True, text=True,
                              cwd=Path(__file__).resolve().parent.parent)
        self.assertEqual(done.stdout.strip(), "1", done.stderr)

    def test_only_a_change_is_news(self):
        log = memory_report.MemoryLog()
        log.note("Buch A")
        self.assertTrue(log._news.is_set())
        log._news.clear()
        log.note("Buch A")
        self.assertFalse(log._news.is_set())

    def test_event_names_book_and_source(self):
        playback = SimpleNamespace(session=SimpleNamespace(title="Das Dschungelbuch"), playing_local_file=True)
        self.assertEqual(oled_service.memory_event(playback), "Das Dschungelbuch (SD)")
        self.assertEqual(oled_service.memory_event(SimpleNamespace(session=None)), "kein Buch")

    @unittest.skipUnless(Path("/proc/meminfo").exists(), "Linux only")
    def test_report_runs_on_its_own_and_page_escapes_titles(self):
        source = Path(memory_report.__file__).read_text(encoding="utf-8")
        alone = subprocess.run([sys.executable, "-"], input=source, capture_output=True, text=True, cwd="/")
        self.assertIn("Speicher-Bericht", alone.stdout, alone.stderr)
        memory_report.append(memory_report.log_line("<b>Titel</b>", 1))
        page = setup_server.render_memory_page()
        self.assertIn("&lt;b&gt;Titel", page)
        self.assertNotIn("<b>Titel", page)


if __name__ == "__main__":
    unittest.main()
