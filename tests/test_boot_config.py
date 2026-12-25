import tempfile
import unittest
from pathlib import Path
from unittest import mock

from abs_kids_player import boot_config as bc
from abs_kids_player import software_update

GOOD = "camera_auto_detect=1\ndtoverlay=vc4-kms-v3d,noaudio\n[all]\n" + "".join(line + "\n" for line, _p in bc.REQUIRED)


class BootConfigTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.state = root / "state"
        self.config = root / "boot" / "config.txt"
        self.config.parent.mkdir()
        self.device = root / "spidev0.0"
        self.device.touch()

    def check(self, **options):
        options.setdefault("voltage_low", lambda: False)
        return bc.check(self.config, self.state, self.device, sleeper=lambda _s: None, **options)

    def test_working_config_is_left_alone_and_remembered(self):
        self.config.write_text(GOOD)
        before = self.config.stat().st_mtime_ns
        self.assertEqual(self.check(), "ok")
        self.assertEqual(self.config.stat().st_mtime_ns, before)
        self.assertEqual((self.state / bc.GOOD_NAME).read_text(), GOOD)

    def test_config_without_working_display_is_not_remembered(self):
        self.config.write_text(GOOD)
        self.device.unlink()
        self.assertEqual(self.check(), "ok")
        self.assertFalse((self.state / bc.GOOD_NAME).exists())

    def test_damaged_files_are_restored_from_the_good_copy(self):
        for damage in (b"", b"\0" * 400, b"\xff\xfe\x80", b"camera_auto_detect=1\n"):
            with self.subTest(damage=damage[:4]):
                self.config.write_text(GOOD)
                self.check()
                self.config.write_bytes(damage)
                self.assertEqual(self.check(), "repaired")
                self.assertEqual(self.config.read_text(), GOOD)
                self.assertEqual(self.check(), "ok")      # next boot: counter back to zero
                self.assertEqual(bc.repair_count(self.state), 0)

    def test_missing_file_is_restored(self):
        self.config.write_text(GOOD)
        self.check()
        self.config.unlink()
        self.assertEqual(self.check(), "repaired")
        self.assertEqual(self.config.read_text(), GOOD)

    def test_installer_backup_is_used_when_there_is_no_own_copy(self):
        (self.config.parent / "config.txt.chapter-installer-20261221-100000.bak").write_text(GOOD)
        self.config.write_text("")
        self.assertEqual(self.check(), "repaired")
        self.assertEqual(self.config.read_text(), GOOD)

    def test_one_missing_line_keeps_own_changes(self):
        self.config.write_text(GOOD)
        self.check()
        self.config.write_text(GOOD.replace("dtparam=spi=on\n", "") + "my_setting=1\n")
        self.assertEqual(self.check(), "repaired")
        self.assertIn("my_setting=1", self.config.read_text())
        self.assertIn("dtparam=spi=on", self.config.read_text())

    def test_never_restarts_for_ever(self):
        results = []
        for _boot in range(5):
            self.config.write_text("")              # something keeps emptying it
            results.append(self.check())
        self.assertEqual(results, ["repaired", "repaired", "given-up", "given-up", "given-up"])

    def test_no_repair_and_no_restart_if_the_counter_cannot_be_saved(self):
        self.config.write_text("")
        with mock.patch.object(bc, "write_safely", side_effect=OSError("read-only")):
            with self.assertRaises(OSError):
                self.check()

    def test_lines_in_a_section_for_other_boards_do_not_count(self):
        text = "[cm5]\ndtparam=spi=on\n"
        self.assertIn("dtparam=spi=on", bc.missing_lines(text))
        fixed = bc.completed(text)
        self.assertEqual(bc.missing_lines(fixed), [])
        self.assertEqual(bc.completed(fixed), fixed)

    def test_installer_writes_only_when_needed(self):
        self.config.write_text("#dtparam=spi=on\ndtoverlay=vc4-kms-v3d\n")
        self.assertTrue(bc.ensure(self.config))
        self.assertIn("vc4-kms-v3d,noaudio", self.config.read_text())
        self.assertFalse(bc.ensure(self.config))

    def test_interrupted_write_keeps_the_old_file(self):
        self.config.write_text(GOOD)
        with mock.patch.object(bc.os, "replace", side_effect=OSError("power cut")):
            with self.assertRaises(OSError):
                bc.write_safely(self.config, "new")
        self.assertEqual(self.config.read_text(), GOOD)

    def test_voltage_bits(self):
        def answer(value):
            return lambda *a, **k: mock.Mock(stdout=f"throttled={value}\n")
        self.assertTrue(bc.under_voltage_now(answer("0x50005")))
        self.assertFalse(bc.under_voltage_now(answer("0x50000")))
        self.assertFalse(bc.under_voltage_now(answer("0x0")))

    def test_update_waits_for_steady_power_but_not_forever(self):
        with mock.patch.object(software_update, "under_voltage_now", side_effect=[True, False]):
            self.assertTrue(software_update.wait_for_steady_power(sleeper=lambda _s: None))
        with mock.patch.object(software_update, "under_voltage_now", return_value=True):
            self.assertFalse(software_update.wait_for_steady_power(sleeper=lambda _s: None))


if __name__ == "__main__":
    unittest.main()
