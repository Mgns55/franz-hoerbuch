import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from abs_kids_player import device_report, mqtt_bridge, problems
from abs_kids_player.config import AppConfig
from abs_kids_player.player_control import WebPlayerStatus

WIRELESS = """Inter-| sta-|   Quality        |   Discarded packets               | Missed | WE
 face | tus | link level noise |  nwid  crypt   frag  retry   misc | beacon | 22
 wlan0: 0000   58.  -52.  -256        0      0      0      0      0        0
"""


class DeviceReportTest(unittest.TestCase):
    def test_wifi_signal(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "wireless"
            path.write_text(WIRELESS)
            with patch.object(device_report, "WIRELESS", path):
                self.assertEqual(device_report.wifi_dbm(), -52)
            with patch.object(device_report, "WIRELESS", Path(folder) / "missing"):
                self.assertIsNone(device_report.wifi_dbm())

    def test_every_sensor_finds_its_value(self):
        payload = device_report.DeviceReport().payload(AppConfig(), "")
        json.dumps(payload)
        wanted = [p for _t, p in mqtt_bridge.discovery_messages(WebPlayerStatus())
                  if p.get("state_topic", "").endswith("/device")]
        self.assertEqual(len(wanted), 10)
        for sensor in wanted:
            key = sensor["value_template"].split("value_json.")[1].split(" ")[0]
            self.assertIn(key, payload)
            self.assertEqual(sensor["entity_category"], "diagnostic")

    def test_problem_is_named(self):
        with patch.object(problems, "current_problems", return_value=[problems.Problem("display")]):
            payload = device_report.DeviceReport().payload(AppConfig(), "")
        self.assertEqual(payload["problem"], "ON")
        self.assertTrue(payload["problem_text"])

    def test_last_start_does_not_wobble(self):
        report = device_report.DeviceReport()
        with patch.object(problems, "uptime_seconds", return_value=1000.0), patch.object(device_report.time, "time") as now:
            now.return_value = 1_800_000_000.4
            first = report.last_boot()
            now.return_value = 1_800_000_007.9
            self.assertEqual(report.last_boot(), first)


if __name__ == "__main__":
    unittest.main()
