"""Bounded Spotify adapter and orphan confirmation regression; no GUI/API."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chat_terminal import run_session
from core_brain.app_catalog import AppCatalog
from core_brain.app_decision import AppDecision
from core_brain.displays import Display
from core_brain.groq_agent_chat import GroqAgentChat
from core_brain.installed_youtube import InstalledSpotifyTool, effective_app_id, process_app_id
from core_brain.memory_store import MemoryStore
from core_brain.task_manager import TaskManager, TaskDenied

SIDE = Display("side", "DISPLAY2", False, (-1080, -431, 0, 1489), (-1080, -431, 0, 1489))
MAIN = Display("main", "DISPLAY1", True, (0, 0, 1920, 1080), (0, 0, 1920, 1080))


class SecondaryAppsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = MemoryStore(Path(temp.name) / "memory.db")
        self.addCleanup(self.store.close)
        self.manager = TaskManager()
        self.manager.restrict_displays = True
        self.catalog = AppCatalog([{"Name": "Spotify", "AppID": "Installed.Spotify"}])
        self.tool = InstalledSpotifyTool(self.store, self.manager, input_fn=lambda _: "y", displays=lambda: [MAIN, SIDE])

    def test_spotify_moves_only_verified_window_to_default_secondary(self):
        with patch("core_brain.installed_youtube.AppCatalog.discover", return_value=self.catalog), \
             patch("core_brain.installed_youtube.find_app_windows", return_value=([], None)), \
             patch("core_brain.installed_youtube.open_app") as launch, \
             patch("core_brain.installed_youtube.app_window", return_value=(12, 34)), \
             patch("core_brain.installed_youtube.place_window") as move, \
             patch("core_brain.installed_youtube.window_on_display", return_value=True):
            result = self.tool.open("Open Spotify")
        self.assertIn("Spotify", result)
        self.assertIn("DISPLAY2", result)
        self.assertNotIn("{self.", result)
        move.assert_called_once_with(12, 34, SIDE)
        launch.assert_called_once()
        self.assertEqual(self.manager.current.launches, 1)
        self.assertEqual(self.manager.current.kind, "managed_app")

    def test_no_secondary_never_launches_on_primary(self):
        self.tool.displays = lambda: [MAIN]
        with patch("core_brain.installed_youtube.open_app") as launch:
            self.tool.open("Open Spotify")
            launch.assert_not_called()

    def test_decline_and_changed_identity_never_launch(self):
        with patch("core_brain.installed_youtube.AppCatalog.discover", return_value=self.catalog), \
             patch("core_brain.installed_youtube.open_app") as launch:
            self.tool.input_fn = lambda _: "no"
            self.assertIn("Spotify", self.tool.open("Open Spotify"))
            self.tool.input_fn = lambda _: self.fail("must not ask for changed app")
            self.tool.open("Open Spotify", expected_app_id="different")
            launch.assert_not_called()

    def test_llm_routes_spotify_to_adapter_with_bound_identity(self):
        adapter = MagicMock(return_value="verified")
        chat = GroqAgentChat(None, task_manager=self.manager, secondary_apps={"spotify": adapter})
        chat.decide = MagicMock(return_value=AppDecision.parse('{"intent":"open_app","query":"Spotify"}'))
        with patch("core_brain.app_tools.AppCatalog.discover", return_value=self.catalog):
            self.assertEqual(chat.send("Open Spotify"), "verified")
        adapter.assert_called_once_with("Open Spotify", expected_app_id=self.catalog.apps[0].id)

    def test_orphan_approval_cannot_call_model_or_replay_task(self):
        chat = GroqAgentChat(None)
        chat.decide = MagicMock(side_effect=AssertionError("no model call"))
        for text in ["y", "OKE", "okela", "no", "n"]:
            chat.send(text)
        chat.decide.assert_not_called()
        self.assertEqual(len(chat.turns), 0)

    def test_terminal_blocks_orphan_keyboard_and_voice_approval(self):
        chat = MagicMock()
        chat.task_manager = TaskManager()
        voice = MagicMock()
        voice.read.return_value = "y"
        replies = iter(["y", "/voice", "/quit"])
        run_session(chat, "", provider="groq", voice=voice, input_fn=lambda _: next(replies), output=lambda _: None)
        chat.send.assert_not_called()

    def test_direct_command_uses_adapter_without_model(self):
        chat, spotify = MagicMock(), MagicMock()
        chat.task_manager = self.manager
        spotify.open.return_value = "verified"
        replies = iter(["/spotify", "/quit"])
        run_session(chat, "", provider="groq", spotify=spotify, input_fn=lambda _: next(replies), output=lambda _: None)
        spotify.open.assert_called_once_with("/spotify", None)
        chat.send.assert_not_called()

    def test_managed_app_approval_cannot_open_arbitrary_app_or_replay(self):
        task = self.manager.begin("Open Spotify", kind="managed_app")
        self.manager.awaiting_confirmation(task.id, "spotify|side")
        self.manager.approve(task.id, "spotify|side")
        with self.assertRaises(TaskDenied):
            self.manager.consume(task.id, "open_app", "spotify|side")
        self.manager.consume(task.id, "open_managed_app", "spotify|side")
        with self.assertRaises(TaskDenied):
            self.manager.consume(task.id, "open_managed_app", "spotify|side")

    def test_explicit_window_identity_wins_over_process_identity(self):
        with patch("core_brain.installed_youtube.window_app_id", return_value="Other.App"), \
             patch("core_brain.installed_youtube.process_app_id") as process:
            self.assertEqual(effective_app_id(12, 34), "Other.App")
            process.assert_not_called()

    def test_missing_window_identity_uses_exact_process_identity(self):
        with patch("core_brain.installed_youtube.window_app_id", return_value=None), \
             patch("core_brain.installed_youtube.process_app_id", return_value="Installed.Spotify") as process:
            self.assertEqual(effective_app_id(12, 34), "Installed.Spotify")
            process.assert_called_once_with(34)

    def test_process_identity_closes_handle_on_native_failure(self):
        kernel = MagicMock()
        kernel.OpenProcess.return_value = 99
        kernel.GetApplicationUserModelId.return_value = 15703
        with patch("core_brain.installed_youtube.C.WinDLL", return_value=kernel):
            self.assertIsNone(process_app_id(34))
        kernel.OpenProcess.assert_called_once_with(0x1000, False, 34)
        kernel.CloseHandle.assert_called_once_with(99)

    def test_stop_during_spotify_confirmation_prevents_launch(self):
        def stopped(_):
            self.manager.stop()
            return "y"
        self.tool.input_fn = stopped
        with patch("core_brain.installed_youtube.AppCatalog.discover", return_value=self.catalog), \
             patch("core_brain.installed_youtube.open_app") as launch:
            self.tool.open("Open Spotify")
            launch.assert_not_called()

    def test_explicit_main_does_not_change_next_default(self):
        observed = []
        def confirm(prompt):
            observed.append(prompt)
            return "no"
        self.tool.input_fn = confirm
        with patch("core_brain.installed_youtube.AppCatalog.discover", return_value=self.catalog):
            self.manager.main_requested = True
            self.tool.open("Open Spotify on primary")
            self.manager.main_requested = False
            self.tool.open("Open Spotify")
        self.assertIn("DISPLAY1", observed[0])
        self.assertIn("DISPLAY2", observed[1])
