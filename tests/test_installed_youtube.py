"""Installed app routing and exact AUMID window identity; no real Windows launch."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_brain.app_catalog import AppCatalog
from core_brain.displays import Display
from core_brain.installed_youtube import InstalledYouTubeTool, choose_app_window, app_window
from core_brain.memory_store import MemoryStore
from core_brain.task_manager import TaskManager

SCREEN = Display("monitor:side", "DISPLAY2", False, (-1080, -431, 0, 1489), (-1080, -431, 0, 1489))


class InstalledYouTubeTests(unittest.TestCase):
    def test_multiple_windows_require_foreground_with_matching_identity(self):
        self.assertEqual(choose_app_window([(1, 42), (2, 43)], 2), (2, 43))
        with self.assertRaises(ValueError):
            choose_app_window([(1, 42), (2, 43)], 99)

    def test_unique_new_matching_app_window_does_not_require_foreground(self):
        with patch("core_brain.installed_youtube.find_app_windows", return_value=([(1, 42), (2, 43)], 99)):
            self.assertEqual(app_window("Installed.YouTube", previous={1}), (2, 43))

    def setUp(self):
        snapshot = patch("core_brain.installed_youtube.find_app_windows", return_value=([], None))
        snapshot.start()
        self.addCleanup(snapshot.stop)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = MemoryStore(Path(temp.name) / "test.db")
        self.addCleanup(self.store.close)
        self.manager = TaskManager()
        self.tool = InstalledYouTubeTool(self.store, self.manager, input_fn=lambda _: "y", displays=lambda: [SCREEN])
        self.catalog = AppCatalog([{"Name": "YouTube", "AppID": "Installed.YouTube"}])

    def test_installed_app_uses_resolved_id_and_exact_aumid_before_moving(self):
        with patch("core_brain.installed_youtube.AppCatalog.discover", return_value=self.catalog), \
             patch("core_brain.installed_youtube.open_app") as launch, \
             patch("core_brain.installed_youtube.app_window", return_value=(123, 42)) as observe, \
             patch("core_brain.installed_youtube.place_window") as move, \
             patch("core_brain.installed_youtube.window_on_display", return_value=True):
            result = self.tool.open("open installed youtube", "secondary")
        self.assertIn("Đã xác minh cửa sổ app", result)
        self.assertEqual(launch.call_args.args, (self.catalog.apps[0].id,))
        observe.assert_called_with("Installed.YouTube", previous=set())
        move.assert_called_once_with(123, 42, SCREEN)

    def test_missing_or_ambiguous_app_never_falls_back(self):
        for records in [[], [{"Name": "YouTube", "AppID": "a"}, {"Name": "YouTube", "AppID": "b"}]]:
            with patch("core_brain.installed_youtube.AppCatalog.discover", return_value=AppCatalog(records)), \
                 patch("core_brain.installed_youtube.open_app") as launch:
                self.assertIn("Không tự mở", self.tool.open("open", "secondary"))
                launch.assert_not_called()

    def test_cancel_never_launches(self):
        self.tool.input_fn = lambda _: "hủy"
        with patch("core_brain.installed_youtube.AppCatalog.discover", return_value=self.catalog), \
             patch("core_brain.installed_youtube.open_app") as launch:
            self.tool.open("open", "secondary")
            launch.assert_not_called()

    def test_stopped_task_cannot_launch(self):
        def confirm(_):
            self.manager.stop()
            return "y"
        self.tool.input_fn = confirm
        with patch("core_brain.installed_youtube.AppCatalog.discover", return_value=self.catalog), \
             patch("core_brain.installed_youtube.open_app") as launch:
            self.tool.open("open", "secondary")
            launch.assert_not_called()

    def test_launch_error_has_no_observation_or_retry(self):
        with patch("core_brain.installed_youtube.AppCatalog.discover", return_value=self.catalog), \
             patch("core_brain.installed_youtube.open_app", side_effect=OSError("failed")) as launch, \
             patch("core_brain.installed_youtube.app_window") as observe:
            result = self.tool.open("open", "secondary")
        launch.assert_called_once()
        observe.assert_not_called()
        self.assertIn("failed", result)

    def test_changed_window_identity_is_not_moved(self):
        with patch("core_brain.installed_youtube.AppCatalog.discover", return_value=self.catalog), \
             patch("core_brain.installed_youtube.open_app"), \
             patch("core_brain.installed_youtube.app_window", side_effect=[(123, 42), (456, 43)]), \
             patch("core_brain.installed_youtube.place_window") as move:
            self.tool.open("open", "secondary")
            move.assert_not_called()

    def test_unknown_window_reports_launch_only_without_title_guessing(self):
        with patch("core_brain.installed_youtube.AppCatalog.discover", return_value=self.catalog), \
             patch("core_brain.installed_youtube.open_app"), \
             patch("core_brain.installed_youtube.time.monotonic", side_effect=[0, 12]), \
             patch("core_brain.installed_youtube.app_window") as observe, \
             patch("core_brain.installed_youtube.place_window") as move:
            result = self.tool.open("open", "secondary")
        self.assertIn("Đã gửi yêu cầu", result)
        observe.assert_not_called()
        move.assert_not_called()


if __name__ == "__main__":
    unittest.main()
