"""Launcher authorization/routing tests; never open real applications."""
import contextlib
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_brain.app_catalog import AppCatalog, AppEntry
from core_brain.app_launcher import LaunchError, open_app, resolve_app
from tools_setup import open_app as cli


class AppLauncherTests(unittest.TestCase):
    def setUp(self):
        self.catalog = AppCatalog([{"Name": "Spotify", "AppID": "Spotify.Package!App"}])
        self.app = self.catalog.apps[0]

    def test_untrusted_path_or_command_is_rejected_before_discovery(self):
        for value in ("spotify", "notepad.exe", r"C:\Windows\notepad.exe",
                      "app_123; calc.exe", "", None):
            with self.subTest(value=value), patch("core_brain.app_launcher.AppCatalog.discover") as discover:
                with self.assertRaises(LaunchError):
                    resolve_app(value)
                discover.assert_not_called()

    def test_unknown_or_stale_id_does_not_launch(self):
        with patch("core_brain.app_launcher.AppCatalog.discover", return_value=self.catalog), \
             patch("core_brain.app_launcher.subprocess.Popen") as launch:
            with self.assertRaises(LaunchError):
                open_app("app_" + "0" * 24)
            launch.assert_not_called()

    def test_known_id_launches_native_id_from_inventory_without_shell(self):
        with patch("core_brain.app_launcher.AppCatalog.discover", return_value=self.catalog) as discover, \
             patch("core_brain.app_launcher.subprocess.Popen") as launch:
            result = open_app(self.app.id)
        discover.assert_called_once_with()
        args, kwargs = launch.call_args
        self.assertTrue(args[0][0].endswith("explorer.exe"))
        self.assertEqual(args[0][1], "shell:AppsFolder\\Spotify.Package!App")
        self.assertFalse(kwargs["shell"])
        self.assertEqual(result.name, "Spotify")
        self.assertEqual(result.status, "launch_requested")

    def test_native_launch_failure_is_not_success(self):
        with patch("core_brain.app_launcher.AppCatalog.discover", return_value=self.catalog), \
             patch("core_brain.app_launcher.subprocess.Popen", side_effect=PermissionError()):
            with self.assertRaises(LaunchError):
                open_app(self.app.id)

    def test_inventory_is_refreshed_for_each_launch(self):
        empty = AppCatalog([])
        with patch("core_brain.app_launcher.AppCatalog.discover", side_effect=[self.catalog, empty]), \
             patch("core_brain.app_launcher.subprocess.Popen") as launch:
            open_app(self.app.id)
            with self.assertRaises(LaunchError):
                open_app(self.app.id)
            launch.assert_called_once()

    def test_control_characters_in_inventory_id_are_rejected(self):
        self.catalog.apps = [AppEntry(self.app.id, "Bad app", "AppID\nextra")]
        with patch("core_brain.app_launcher.AppCatalog.discover", return_value=self.catalog), \
             patch("core_brain.app_launcher.subprocess.Popen") as launch:
            with self.assertRaises(LaunchError):
                open_app(self.app.id)
            launch.assert_not_called()

    def test_check_mode_only_resolves_without_launching(self):
        with patch("core_brain.app_launcher.AppCatalog.discover", return_value=self.catalog), \
             patch("core_brain.app_launcher.subprocess.Popen") as launch, \
             patch.object(sys, "argv", ["open_app.py", self.app.id, "--check"]), \
             contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(cli.main(), 0)
        launch.assert_not_called()
        self.assertIn("Spotify", output.getvalue())


if __name__ == "__main__":
    unittest.main()
