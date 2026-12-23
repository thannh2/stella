"""Synthetic inventory tests; no installed apps or model APIs are used."""
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_brain.app_catalog import AppCatalog, CatalogError, DISCOVERY_SCRIPT


class AppCatalogTests(unittest.TestCase):
    def test_preserves_multiple_apps_with_same_name(self):
        catalog = AppCatalog([{"Name": "Editor", "AppID": "one"},
                              {"Name": "Editor", "AppID": "two"}])
        matches = catalog.find_apps("editor")
        self.assertEqual(len(matches), 2)
        self.assertNotEqual(matches[0].id, matches[1].id)

    def test_deduplicates_same_windows_id(self):
        catalog = AppCatalog([{"Name": "Spotify", "AppID": "Spotify.App"},
                              {"Name": "Spotify", "AppID": "spotify.app"}])
        self.assertEqual(len(catalog.apps), 1)

    def test_ids_are_stable_when_inventory_order_changes(self):
        rows = [{"Name": "Spotify", "AppID": "music"},
                {"Name": "Notepad", "AppID": "editor"}]
        first = AppCatalog(rows)
        second = AppCatalog(list(reversed(rows)))
        self.assertEqual(first.find_apps("spotify")[0].id, second.find_apps("spotify")[0].id)
        self.assertTrue(first.apps[0].id.startswith("app_"))

    def test_search_ignores_accents_case_and_extra_spaces(self):
        catalog = AppCatalog([{"Name": "Trình đọc", "AppID": "reader"}])
        self.assertEqual(len(catalog.find_apps("  TRINH DOC  ")), 1)

    def test_exact_name_ranks_before_partial_matches(self):
        catalog = AppCatalog([{"Name": "Spotify Tools", "AppID": "tools"},
                              {"Name": "Spotify", "AppID": "music"}])
        self.assertEqual(catalog.find_apps("spotify")[0].name, "Spotify")

    def test_unknown_app_is_empty_without_guessing(self):
        catalog = AppCatalog([{"Name": "Notepad", "AppID": "editor"}])
        self.assertEqual(catalog.find_apps("uninstalled-app"), [])

    def test_malformed_entries_do_not_become_apps(self):
        catalog = AppCatalog([None, {"Name": "No ID"}, {"Name": "", "AppID": "x"},
                              {"Name": "Bad ID", "AppID": 7}])
        self.assertEqual(catalog.apps, [])
        with self.assertRaises(CatalogError):
            AppCatalog("not a list")

    def test_limit_and_empty_query_are_validated(self):
        catalog = AppCatalog([])
        for query, limit in [("", 10), ("   ", 10), ("app", 0), ("app", 21), ("app", True)]:
            with self.subTest(query=query, limit=limit), self.assertRaises(ValueError):
                catalog.find_apps(query, limit)

    @patch("core_brain.app_catalog.os.name", "nt")
    def test_discovery_uses_fixed_command_not_search_text(self):
        runner = MagicMock(return_value=SimpleNamespace(
            returncode=0, stdout='[{"Name":"Spotify","AppID":"music"}]'))
        catalog = AppCatalog.discover(runner)
        self.assertEqual(catalog.find_apps("spotify; start calc"), [])
        args, kwargs = runner.call_args
        self.assertEqual(args[0][-1], DISCOVERY_SCRIPT)
        self.assertFalse(kwargs["shell"])
        runner.assert_called_once()

    @patch("core_brain.app_catalog.os.name", "nt")
    def test_single_object_json_is_accepted(self):
        runner = MagicMock(return_value=SimpleNamespace(
            returncode=0, stdout='{"Name":"Notepad","AppID":"editor"}'))
        self.assertEqual(len(AppCatalog.discover(runner).apps), 1)

    @patch("core_brain.app_catalog.os.name", "nt")
    def test_native_failure_and_invalid_json_are_reported(self):
        for result in [SimpleNamespace(returncode=1, stdout=""),
                       SimpleNamespace(returncode=0, stdout="invalid")]:
            with self.assertRaises(CatalogError):
                AppCatalog.discover(MagicMock(return_value=result))

    @patch("core_brain.app_catalog.os.name", "nt")
    def test_timeout_is_not_reported_as_an_empty_inventory(self):
        with self.assertRaises(CatalogError):
            AppCatalog.discover(MagicMock(side_effect=subprocess.TimeoutExpired("powershell", 30)))


if __name__ == "__main__":
    unittest.main()
