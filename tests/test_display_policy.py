"""Secondary defaults and one-turn primary authorization; no GUI/API calls."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_brain.displays import Display, select_task_display
from core_brain.memory_store import MemoryStore
from core_brain.task_manager import TaskManager, TaskDenied
from core_brain.youtube_tool import YouTubeTool
from chat_terminal import run_session

MAIN = Display("main", "DISPLAY1", True, (0, 0, 1920, 1080), (0, 0, 1920, 1080))
SIDE = Display("side", "DISPLAY2", False, (-1080, 0, 0, 1920), (-1080, 0, 0, 1920))


class DisplayPolicyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = MemoryStore(Path(temp.name) / "test.db")
        self.addCleanup(self.store.close)

    def test_old_primary_default_never_authorizes_primary(self):
        self.store.put("config", "display.default", MAIN.id)
        self.assertEqual(select_task_display([MAIN, SIDE], None, self.store), SIDE)
        self.assertEqual(select_task_display([MAIN, SIDE], None, self.store), SIDE)

    def test_no_secondary_never_falls_back_to_primary(self):
        with self.assertRaises(ValueError):
            select_task_display([MAIN], None, self.store)

    def test_disconnected_secondary_does_not_pick_another(self):
        self.store.put("config", "display.default", "disconnected")
        with self.assertRaises(ValueError):
            select_task_display([MAIN, SIDE], None, self.store)

    def test_explicit_primary_is_one_off(self):
        self.assertEqual(select_task_display([MAIN, SIDE], "primary", self.store), MAIN)
        self.assertEqual(select_task_display([MAIN, SIDE], None, self.store), SIDE)
        self.assertEqual(self.store.list(), [])

    def test_display_command_cannot_persist_primary(self):
        tool = YouTubeTool(self.store, TaskManager(), ".", displays=lambda: [MAIN, SIDE])
        self.assertIn("Không đặt", tool.command("/display 1"))
        self.assertEqual(self.store.list(), [])

    def test_generic_and_notepad_launches_are_blocked_without_primary_grant(self):
        for kind, action, target in [("apps", "open_app", "app"), ("local_notepad", "open_notepad", "notepad.exe")]:
            manager = TaskManager()
            manager.restrict_displays = True
            task = manager.begin("open", kind=kind)
            if kind == "apps":
                manager.awaiting_confirmation(task.id, target)
                manager.approve(task.id, target)
            with self.assertRaises(TaskDenied):
                manager.consume(task.id, action, target)

    def test_main_permission_is_copied_into_task_and_not_reused(self):
        manager = TaskManager()
        manager.restrict_displays = True
        manager.main_requested = True
        task = manager.begin("open", kind="local_notepad")
        manager.consume(task.id, "open_notepad", "notepad.exe")
        manager.main_requested = False
        task = manager.begin("next", kind="local_notepad")
        with self.assertRaises(TaskDenied):
            manager.consume(task.id, "open_notepad", "notepad.exe")

    def test_terminal_main_prefix_only_authorizes_one_turn(self):
        chat = MagicMock()
        inputs = iter(["/main mở notepad", "mở notepad", "/quit"])
        with patch("core_brain.local_commands.subprocess.Popen") as launch:
            run_session(chat, "fake", lambda _: next(inputs), lambda _: None, restrict_displays=True)
            launch.assert_called_once()
        chat.send.assert_not_called()
