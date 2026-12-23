"""Task lifetime, budgets and launch admission; fake clock, HTTP and Windows operations."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch
import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_brain.task_manager import TaskManager, TaskDenied
from core_brain.app_catalog import AppCatalog
from core_brain.app_tools import AppToolSession
from core_brain.app_launcher import open_app
from core_brain.app_decision import AppTask
from core_brain.groq_agent_chat import GroqAgentChat
from core_brain.local_commands import handle_local_command
from chat_terminal import run_session


class TaskManagerTests(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        self.manager = TaskManager(clock=lambda: self.now)

    def test_no_request_or_untrusted_source_cannot_get_authority(self):
        with self.assertRaises(TaskDenied):
            self.manager.consume("invented", "open_app", "app_x")
        for source in ["model", "screen", "web"]:
            with self.subTest(source=source), self.assertRaises(TaskDenied):
                self.manager.begin("open app", source=source)
        with self.assertRaises(ValueError):
            self.manager.begin(" ")
        self.assertIsNone(self.manager.current)

    def test_scope_and_budgets_are_fixed_by_code(self):
        task = self.manager.begin("open app")
        for action in ["run_shell", "write_file", "open_notepad"]:
            with self.assertRaises(TaskDenied):
                self.manager.consume(task.id, action)
        for action in ["model", "find_apps"]:
            self.manager.consume(task.id, action)
            with self.assertRaises(TaskDenied):
                self.manager.consume(task.id, action)
        with self.assertRaises(TaskDenied):
            self.manager.consume(task.id, "open_app", "app_x")

    def test_launch_requires_matching_confirmation_and_is_one_use(self):
        task = self.manager.begin("open app")
        self.manager.awaiting_confirmation(task.id, "app_x")
        with self.assertRaises(TaskDenied):
            self.manager.approve(task.id, "app_y")
        with self.assertRaises(TaskDenied):
            self.manager.consume(task.id, "open_app", "app_x")
        self.manager.approve(task.id, "app_x")
        with self.assertRaises(TaskDenied):
            self.manager.consume(task.id, "open_app", "app_y")
        self.manager.consume(task.id, "open_app", "app_x")
        with self.assertRaises(TaskDenied):
            self.manager.consume(task.id, "open_app", "app_x")
        self.assertFalse(self.manager.current.approved)

    def test_expiry_at_boundary_revokes_permission(self):
        task = self.manager.begin("open app")
        self.now = 120
        with self.assertRaises(TaskDenied):
            self.manager.consume(task.id, "find_apps")
        self.assertEqual(self.manager.current.state, "expired")
        self.manager.finish(task.id)
        self.assertEqual(self.manager.current.state, "expired")

    def test_finish_or_stop_closes_permission(self):
        for state in ["completed", "failed", "waiting_input", "cancelled"]:
            task = self.manager.begin("open app")
            self.manager.finish(task.id, state)
            with self.assertRaises(TaskDenied):
                self.manager.consume(task.id, "find_apps")
        task = self.manager.begin("open app")
        self.manager.stop()
        with self.assertRaises(TaskDenied):
            self.manager.check(task.id)

    def test_stale_ids_cannot_change_new_task(self):
        old = self.manager.begin("first")
        new = self.manager.begin("second")
        self.manager.finish(old.id, "cancelled")
        self.assertEqual(self.manager.check(new.id).request, "second")
        with self.assertRaises(TaskDenied):
            self.manager.consume(old.id, "model")

    def test_local_policy_only_allows_fixed_notepad_once(self):
        task = self.manager.begin("open notepad", kind="local_notepad")
        with self.assertRaises(TaskDenied):
            self.manager.consume(task.id, "open_app", "notepad.exe")
        with self.assertRaises(TaskDenied):
            self.manager.consume(task.id, "open_notepad", "calc.exe")
        self.manager.consume(task.id, "open_notepad", "notepad.exe")
        with self.assertRaises(TaskDenied):
            self.manager.consume(task.id, "open_notepad", "notepad.exe")

    def test_invalid_limits_are_rejected(self):
        for value in [True, 0, -1, "120", float("inf"), float("nan")]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                TaskManager(timeout_seconds=value)


class GateIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        self.manager = TaskManager(clock=lambda: self.now)
        self.catalog = AppCatalog([{"Name": "Spotify", "AppID": "music"}])
        self.app = self.catalog.apps[0]
        self.discover = patch("core_brain.app_tools.AppCatalog.discover", return_value=self.catalog).start()
        patch("core_brain.app_tools.resolve_app", return_value=self.app).start()
        self.launch = patch("core_brain.app_tools.open_app").start()
        self.addCleanup(patch.stopall)

    def session(self, confirm):
        task = self.manager.begin("Open Spotify")
        session = AppToolSession(confirm, task_manager=self.manager, task_id=task.id)
        session.dispatch("find_apps", '{"query":"Spotify"}')
        return session

    def launch_app(self, session):
        return session.dispatch("open_app", json.dumps({"app_id": self.app.id}))

    def test_missing_execution_task_fails_before_discovery(self):
        session = AppToolSession(lambda app: True)
        self.assertEqual(session.dispatch("find_apps", '{"query":"Spotify"}')["status"], "error")
        self.discover.assert_not_called()

    def test_stop_during_confirmation_prevents_launch(self):
        def confirm(app):
            self.manager.stop()
            return True
        self.assertEqual(self.launch_app(self.session(confirm))["status"], "error")
        self.assertEqual(self.manager.current.state, "cancelled")
        self.launch.assert_not_called()

    def test_task_expiring_during_confirmation_prevents_launch(self):
        def confirm(app):
            self.now = 120
            return True
        self.assertEqual(self.launch_app(self.session(confirm))["status"], "error")
        self.assertEqual(self.manager.current.state, "expired")
        self.launch.assert_not_called()

    def test_new_task_during_confirmation_revokes_old_authority(self):
        def confirm(app):
            self.manager.begin("another request")
            return True
        self.assertEqual(self.launch_app(self.session(confirm))["status"], "error")
        self.assertEqual(self.manager.current.request, "another request")
        self.assertEqual(self.manager.current.state, "planning")
        self.launch.assert_not_called()

    def test_second_search_revokes_old_match_when_budget_exhausted(self):
        session = self.session(lambda app: True)
        self.assertEqual(session.dispatch("find_apps", '{"query":"Spotify"}')["status"], "error")
        self.assertEqual(self.launch_app(session)["status"], "error")
        self.launch.assert_not_called()

    def test_guard_checks_expiry_after_native_inventory_refresh(self):
        task = self.manager.begin("Open Spotify")
        self.manager.awaiting_confirmation(task.id, self.app.id)
        self.manager.approve(task.id, self.app.id)
        self.manager.consume(task.id, "open_app", self.app.id)
        def slow_inventory():
            self.now = 120
            return self.catalog
        with patch("core_brain.app_launcher.AppCatalog.discover", side_effect=slow_inventory), \
             patch("core_brain.app_launcher.subprocess.Popen") as popen:
            with self.assertRaises(TaskDenied):
                open_app(self.app.id, before_launch=lambda: self.manager.check(task.id))
        popen.assert_not_called()

    def test_notepad_request_uses_gate_and_closes_task(self):
        with patch("core_brain.local_commands.subprocess.Popen") as popen:
            answer = handle_local_command("open notepad", task_manager=self.manager)
        self.assertIn("Notepad", answer)
        self.assertEqual(self.manager.current.state, "completed")
        self.assertEqual(self.manager.current.launches, 1)
        self.assertFalse(self.manager.current.approved)
        popen.assert_called_once_with(["notepad.exe"], shell=False)

    def test_notepad_cannot_bypass_a_cancelled_task(self):
        class StoppedManager(TaskManager):
            def begin(self, *args, **kwargs):
                task = super().begin(*args, **kwargs)
                self.stop()
                return task
        with patch("core_brain.local_commands.subprocess.Popen") as popen:
            answer = handle_local_command("open notepad", task_manager=StoppedManager())
        self.assertIn("TaskDenied", answer)
        popen.assert_not_called()

    def test_stop_while_model_responds_blocks_search_and_launch(self):
        def respond(request):
            self.manager.stop()
            return httpx.Response(200, json={"choices": [{"message": {
                "content": json.dumps({"intent": "open_app", "query": "Spotify"})}}]})
        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            chat = GroqAgentChat(client, task_manager=self.manager, confirm=lambda app: True)
            answer = chat.send("Open Spotify")
        self.assertIn("không còn hiệu lực", answer)
        self.discover.assert_not_called()
        self.launch.assert_not_called()

    def test_ctrl_c_during_confirmation_cancels_execution(self):
        payload = {"choices": [{"message": {"content": json.dumps({"intent": "open_app", "query": "Spotify"})}}]}
        with httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200, json=payload))) as client:
            chat = GroqAgentChat(client, task_manager=self.manager,
                                 confirm=MagicMock(side_effect=KeyboardInterrupt))
            with self.assertRaises(KeyboardInterrupt):
                chat.send("Open Spotify")
        self.assertEqual(self.manager.current.state, "cancelled")
        self.launch.assert_not_called()

    def test_task_expiring_while_model_responds_blocks_discovery(self):
        def respond(request):
            self.now = 120
            return httpx.Response(200, json={"choices": [{"message": {
                "content": json.dumps({"intent": "open_app", "query": "Spotify"})}}]})
        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            chat = GroqAgentChat(client, task_manager=self.manager)
            chat.send("Open Spotify")
        self.assertEqual(self.manager.current.state, "expired")
        self.discover.assert_not_called()
        self.launch.assert_not_called()

    def test_terminal_stop_and_status_do_not_call_model(self):
        client = MagicMock()
        chat = GroqAgentChat(client, task_manager=self.manager)
        chat.task = AppTask("selection", "open_app", "Spotify", (self.app,))
        self.manager.begin("pending operation")
        inputs = iter(["/stop", "/task", "/quit"])
        output = []
        run_session(chat, "fake", input_fn=lambda _: next(inputs), output=output.append, provider="groq")
        self.assertIsNone(chat.task)
        self.assertEqual(self.manager.current.state, "cancelled")
        self.assertTrue(any("cancelled" in line for line in output))
        client.post.assert_not_called()

    def test_local_notepad_replaces_pending_selection_context(self):
        client = MagicMock()
        chat = GroqAgentChat(client, task_manager=self.manager)
        chat.task = AppTask("old", "open_app", "Spotify", (self.app,))
        inputs = iter(["open notepad", "/quit"])
        with patch("core_brain.local_commands.subprocess.Popen") as popen:
            run_session(chat, "fake", input_fn=lambda _: next(inputs), output=lambda _: None)
        self.assertIsNone(chat.task)
        self.assertEqual(self.manager.current.state, "completed")
        popen.assert_called_once()
        client.post.assert_not_called()

    def test_http_error_closes_execution_permission_but_preserves_selection(self):
        with httpx.Client(transport=httpx.MockTransport(lambda request:
                httpx.Response(429, json={"error": {"message": "quota"}}))) as client:
            chat = GroqAgentChat(client, task_manager=self.manager)
            task = AppTask("selection", "open_app", "Spotify", (self.app,))
            chat.task = task
            with self.assertRaises(httpx.HTTPStatusError):
                chat.send("the first")
        self.assertEqual(self.manager.current.state, "failed")
        self.assertEqual(chat.task, task)
        with self.assertRaises(TaskDenied):
            self.manager.consume(self.manager.current.id, "open_app", self.app.id)


if __name__ == "__main__":
    unittest.main()
