"""Offline configuration checks; no API calls or audio/GPU initialization."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import ROOT, Settings, parse_cpu_affinity, parse_force_cpu


class ConfigTests(unittest.TestCase):
    def test_cpu_is_default_without_environment(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertTrue(Settings().force_cpu)

    def test_only_explicit_zero_allows_automatic_device(self):
        with patch.dict(os.environ, {"FORCE_CPU": "0"}, clear=True):
            self.assertFalse(Settings().force_cpu)

    def test_one_keeps_cpu_only(self):
        self.assertTrue(parse_force_cpu("1"))

    def test_force_cpu_ignores_surrounding_whitespace(self):
        self.assertFalse(parse_force_cpu(" 0 "))

    def test_force_cpu_rejects_typographical_errors(self):
        for value in ("", "true", "false", "2", "cpu", "01"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "FORCE_CPU"):
                parse_force_cpu(value)

    def test_settings_does_not_silently_enable_gpu_on_invalid_input(self):
        with patch.dict(os.environ, {"FORCE_CPU": "typo"}, clear=True):
            with self.assertRaisesRegex(ValueError, "FORCE_CPU"):
                Settings()

    def test_empty_affinity_leaves_scheduling_to_windows(self):
        self.assertEqual(parse_cpu_affinity(""), ())
        self.assertEqual(parse_cpu_affinity("  "), ())

    def test_affinity_parses_logical_ids_with_whitespace(self):
        self.assertEqual(parse_cpu_affinity("12, 13"), (12, 13))

    def test_affinity_allows_logical_id_zero(self):
        self.assertEqual(parse_cpu_affinity("0"), (0,))

    def test_affinity_rejects_negative_and_duplicate_ids(self):
        for value in ("-1", "12,-1", "12,12", "01,1"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "CPU_AFFINITY"):
                parse_cpu_affinity(value)

    def test_affinity_rejects_malformed_list(self):
        for value in ("12,,13", ",12", "12,", "12;13", "two", "1.5"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "CPU_AFFINITY"):
                parse_cpu_affinity(value)

    def test_settings_uses_validated_affinity(self):
        with patch.dict(os.environ, {"CPU_AFFINITY": "12,13"}, clear=True):
            self.assertEqual(Settings().cpu_affinity, (12, 13))

    def test_settings_rejects_invalid_affinity(self):
        with patch.dict(os.environ, {"CPU_AFFINITY": "-1"}, clear=True):
            with self.assertRaisesRegex(ValueError, "CPU_AFFINITY"):
                Settings()

    def test_data_path_is_anchored_to_project(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(Settings().data_dir, ROOT / "data")


if __name__ == "__main__":
    unittest.main()
