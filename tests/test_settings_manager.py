import unittest
from pathlib import Path

from settings_manager import (
    classify, load_sources, mark_duplicates, parse_text, plan_safe_batch, validate_value,
)


class SettingsManagerTests(unittest.TestCase):
    def test_only_exact_android_system_keys_are_allowlisted(self):
        records = parse_text(
            "# System table\n"
            "Settings.System.PEAK_REFRESH_RATE = 90\n"
            "unknown.tweak = true\n",
            "sample.txt",
        )
        self.assertEqual(records[0].status, "Supported")
        self.assertEqual(records[0].table, "System")
        self.assertEqual(records[0].category, "FPS")
        self.assertEqual(records[1].status, "Unsupported")

    def test_unsafe_windows_and_thermal_lines_are_not_supported(self):
        self.assertEqual(classify("System", "ro.thermal.off", "true")[0], "Unsafe")
        self.assertEqual(classify("Unknown", '"SmoothMouseXCurve"', "hex:00")[0], "Unsupported")
        self.assertIn("Windows Registry", classify("Unknown", "TCPDelAckTicks", "5")[1])
        self.assertEqual(classify("Unknown", "aimbot_memory_patch", "on")[0], "Unsafe")
        self.assertIn("Empty value", classify("System", "touch.echo", "")[1])
        command = parse_text("echo 7000 > /sys/class/touch/switch/set_touchscreen\n", "touch.txt")
        self.assertEqual(command[0].status, "Unsafe")
        self.assertIn("never executed", command[0].reason)

    def test_duplicate_rows_are_reported(self):
        records = mark_duplicates(parse_text(
            "#System table\npeak_refresh_rate=60\npeak_refresh_rate=90\n",
            "duplicate.txt",
        ))
        self.assertEqual([row.duplicate_count for row in records], [2, 2])
        self.assertTrue(all("Duplicate" in row.reason for row in records))

    def test_duplicates_across_files_are_reported(self):
        first = parse_text("#System table\npointer_speed=1\n", "a.txt")
        second = parse_text("#System table\npointer_speed=2\n", "b.txt")
        combined = mark_duplicates(first + second)
        self.assertEqual([row.duplicate_count for row in combined], [2, 2])

    def test_validation_enforces_allowlist_and_device_limits(self):
        self.assertIsNone(validate_value("peak_refresh_rate", "120", 120))
        self.assertIn("120 Hz", validate_value("peak_refresh_rate", "144", 120))
        self.assertIsNotNone(validate_value("pointer_speed", "8", 120))
        self.assertIsNotNone(validate_value("pointer_speed", "1.0", 120))
        self.assertIsNotNone(validate_value("ro.thermal.off", "true", 120))

    def test_batch_plans_only_valid_readable_values(self):
        planned, skipped = plan_safe_batch(
            {"peak_refresh_rate": "120", "min_refresh_rate": "60", "pointer_speed": "99"},
            {"peak_refresh_rate": "90", "min_refresh_rate": "60", "pointer_speed": "0"},
            {"peak_refresh_rate": True, "min_refresh_rate": True, "pointer_speed": False},
            120,
        )
        self.assertEqual(planned, [("peak_refresh_rate", "120"), ("min_refresh_rate", "60")])
        self.assertEqual(len(skipped), 1)

    def test_batch_rejects_conflicting_refresh_values(self):
        planned, skipped = plan_safe_batch(
            {"peak_refresh_rate": "60", "min_refresh_rate": "90"},
            {"peak_refresh_rate": "120", "min_refresh_rate": "60"},
            {"peak_refresh_rate": True, "min_refresh_rate": True},
            120,
        )
        self.assertEqual(planned, [])
        self.assertEqual(len(skipped), 3)

    def test_bundled_sources_are_discoverable_and_classified(self):
        source_dir = Path(__file__).resolve().parents[1] / "assets" / "setedit_sources"
        records = load_sources(source_dir)
        self.assertGreaterEqual(len(list(source_dir.glob("*.txt"))), 20)
        self.assertTrue(records)
        self.assertTrue(any(row.status == "Unsafe" for row in records))
        self.assertTrue(any(row.status == "Unsupported" for row in records))


if __name__ == "__main__":
    unittest.main()
