"""No real browser or monitor mutation; verify targeting, authorization and observations."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_brain.displays import Display, select_display
from core_brain.youtube_tool import YouTubeTool, EdgeYouTube, CDP, verified_page, URL
from core_brain.memory_store import MemoryStore
from core_brain.task_manager import TaskManager, TaskDenied
from core_brain.app_decision import AppDecision
from core_brain.groq_agent_chat import GroqAgentChat
from chat_terminal import run_session

MAIN = Display("monitor:main", "DISPLAY1", True, (0, 0, 1920, 1080), (0, 0, 1920, 1040))
SIDE = Display("monitor:side", "DISPLAY2", False, (-1080, -431, 0, 1489), (-1080, -431, 0, 1489))


class YouTubeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = MemoryStore(Path(self.temp.name) / "test.db")
        self.addCleanup(self.store.close)
        self.manager = TaskManager()
        self.backend = MagicMock()
        self.backend.open.return_value = "verified"
        self.screens = [MAIN, SIDE]
        self.tool = YouTubeTool(self.store, self.manager, self.temp.name,
                               input_fn=lambda _: "y", output=lambda _: None,
                               backend=self.backend, displays=lambda: list(self.screens))

    def test_select_and_reopen_default_by_id_not_list_order(self):
        self.tool.command("/display 2")
        self.screens.reverse()
        with MemoryStore(Path(self.temp.name) / "test.db") as other:
            self.assertEqual(select_display(self.screens, None, other), SIDE)

    def test_missing_saved_display_has_no_fallback_and_no_launch(self):
        self.tool.command("/display 2")
        self.screens = [MAIN]
        self.assertIn("/display", self.tool.open("open YouTube"))
        self.backend.open.assert_not_called()

    def test_explicit_main_is_one_off_and_does_not_change_default(self):
        self.tool.command("/display 2")
        self.assertEqual(self.tool.open("open on main", "primary"), "verified")
        self.assertEqual(self.backend.open.call_args.args[0], MAIN)
        self.assertEqual(self.store.list()[0]["value"], SIDE.id)

    def test_decline_or_standalone_yes_cannot_launch(self):
        self.tool.input_fn = lambda _: "hủy"
        self.tool.open("open", "secondary")
        self.backend.open.assert_not_called()
        self.assertIsNone(self.tool.command("y"))
        self.assertEqual(self.manager.current.state, "cancelled")

    def test_disconnect_during_confirmation_prevents_backend(self):
        def confirm(_):
            self.screens = [MAIN]
            return "y"
        self.tool.input_fn = confirm
        self.tool.open("open", "secondary")
        self.backend.open.assert_not_called()
        self.assertEqual(self.manager.current.state, "failed")

    def test_stop_during_confirmation_prevents_backend(self):
        def confirm(_):
            self.manager.stop()
            return "y"
        self.tool.input_fn = confirm
        self.tool.open("open", "secondary")
        self.backend.open.assert_not_called()

    def test_expired_task_prevents_backend(self):
        now = [0]
        self.tool.manager = self.manager = TaskManager(clock=lambda: now[0])
        def confirm(_):
            now[0] = 120
            return "y"
        self.tool.input_fn = confirm
        self.tool.open("open", "secondary")
        self.backend.open.assert_not_called()
        self.assertEqual(self.manager.current.state, "expired")

    def test_backend_error_is_not_success_and_not_retried(self):
        self.backend.open.side_effect = TimeoutError()
        result = self.tool.open("open", "secondary")
        self.assertIn("TimeoutError", result)
        self.assertEqual(self.backend.open.call_count, 1)
        self.assertEqual(self.manager.current.state, "failed")

    def test_youtube_permission_cannot_launch_apps_or_replay(self):
        task = self.manager.begin("open youtube", kind="youtube")
        with self.assertRaises(TaskDenied):
            self.manager.consume(task.id, "open_youtube", "target")
        self.manager.awaiting_confirmation(task.id, "target")
        self.manager.approve(task.id, "target")
        with self.assertRaises(TaskDenied):
            self.manager.consume(task.id, "open_app", "target")
        self.manager.consume(task.id, "open_youtube", "target")
        with self.assertRaises(TaskDenied):
            self.manager.consume(task.id, "open_youtube", "target")

    def test_ambiguous_secondary_not_guessed(self):
        with self.assertRaises(ValueError):
            select_display([MAIN, SIDE, Display("third", "third", False, SIDE.bounds, SIDE.work)], "secondary", self.store)

    def test_page_verification_rejects_wrong_site_error_and_not_ready(self):
        good = dict(url=URL, title="YouTube", ready="complete", app=True)
        self.assertTrue(verified_page(good))
        for changes in [dict(url="https://youtube.com.evil.org/"), dict(url="chrome-error://chromewebdata/"),
                        dict(ready="loading"), dict(app=False), dict(title="Network error")]:
            self.assertFalse(verified_page(good | changes))

    def test_browser_navigation_and_movement_are_guarded_and_verified(self):
        cdp = MagicMock()
        cdp.call.side_effect = [{}, {}, {}, {"result": {"value": json.dumps(dict(url=URL, title="YouTube", ready="complete", app=True))}}]
        backend = EdgeYouTube(self.temp.name)
        backend.process = MagicMock(pid=11)  # Edge launcher may differ from the browser owner.
        backend.browser_pid = 42
        guard = MagicMock()
        with patch.object(backend, "_connect", return_value=cdp), \
             patch("core_brain.youtube_tool.window_for_pid", return_value=123), \
             patch("core_brain.youtube_tool.place_window") as move, \
             patch("core_brain.youtube_tool.window_on_display", return_value=True):
            self.assertIn("YouTube", backend.open(SIDE, guard))
        move.assert_called_once_with(123, 42, SIDE)
        self.assertEqual(cdp.call.call_args_list[2].args, ("Page.navigate", {"url": URL}))
        self.assertGreaterEqual(guard.call_count, 3)
        cdp.close.assert_called_once()

    def test_external_cdp_endpoint_rejected_before_connect(self):
        with self.assertRaises(ValueError):
            CDP("ws://example.com/devtools/page/id")

    def test_existing_session_reuses_browser_without_second_launch(self):
        backend = EdgeYouTube(self.temp.name)
        backend.profile = Path(self.temp.name)
        (backend.profile / "DevToolsActivePort").write_text("9222\n/path", encoding="utf-8")
        backend.process = MagicMock()
        backend.process.poll.return_value = 0  # Launcher exited; browser is still alive.
        backend.browser_pid = 42
        with patch("httpx.Client") as client, patch("core_brain.youtube_tool.CDP") as cdp, \
             patch("core_brain.youtube_tool.process_alive", return_value=True), \
             patch("core_brain.youtube_tool.subprocess.Popen") as launch:
            response = client.return_value.__enter__.return_value.get.return_value
            response.json.side_effect = [[
                {"type": "page", "webSocketDebuggerUrl": "ws://127.0.0.1:9222/devtools/page/id"}],
                {"webSocketDebuggerUrl": "ws://127.0.0.1:9222/devtools/browser/id"}]
            cdp.return_value.call.return_value = {"processInfo": [{"id": 42, "type": "browser"}, {"id": 50, "type": "renderer"}]}
            backend._connect(lambda: None)
            launch.assert_not_called()
            self.assertEqual(cdp.call_count, 2)
            self.assertEqual(backend.browser_pid, 42)

    def test_browser_identity_must_not_be_a_renderer_or_ambiguous(self):
        backend = EdgeYouTube(self.temp.name)
        backend.profile = Path(self.temp.name)
        (backend.profile / "DevToolsActivePort").write_text("9222\n/path", encoding="utf-8")
        backend.process = MagicMock()
        backend.process.poll.return_value = None
        with patch("httpx.Client") as client, patch("core_brain.youtube_tool.CDP") as cdp:
            response = client.return_value.__enter__.return_value.get.return_value
            for processes in [[{"id": 50, "type": "renderer"}],
                              [{"id": 42, "type": "browser"}, {"id": 43, "type": "browser"}]]:
                response.json.side_effect = [[{"type": "page", "webSocketDebuggerUrl": "ws://127.0.0.1:9222/devtools/page/id"}],
                                            {"webSocketDebuggerUrl": "ws://127.0.0.1:9222/devtools/browser/id"}]
                cdp.return_value.call.return_value = {"processInfo": processes}
                with self.assertRaises(ValueError):
                    backend._connect(lambda: None)

    def test_terminal_commands_use_tool_without_model(self):
        chat = MagicMock()
        chat.task_manager = self.manager
        inputs = iter(["/display 2", "/youtube", "y", "/quit"])
        run_session(chat, "fake", lambda _: next(inputs), lambda _: None,
                    provider="groq", memory=self.store, youtube=self.tool)
        chat.send.assert_not_called()
        self.backend.open.assert_called_once()

    def test_tracked_target_is_reused_despite_unrelated_extension_tab(self):
        backend = EdgeYouTube(self.temp.name)
        backend.profile = Path(self.temp.name)
        (backend.profile / "DevToolsActivePort").write_text("9222\n/path", encoding="utf-8")
        backend.process = MagicMock()
        backend.process.poll.return_value = None
        backend.target_id = "owned"
        with patch("httpx.Client") as client, patch("core_brain.youtube_tool.CDP") as cdp:
            response = client.return_value.__enter__.return_value.get.return_value
            response.json.side_effect = [[
                {"id": "other", "type": "page", "url": "chrome-extension://welcome", "webSocketDebuggerUrl": "ws://127.0.0.1:9222/devtools/page/other"},
                {"id": "owned", "type": "page", "url": URL, "webSocketDebuggerUrl": "ws://127.0.0.1:9222/devtools/page/owned"}],
                {"webSocketDebuggerUrl": "ws://127.0.0.1:9222/devtools/browser/id"}]
            cdp.return_value.call.return_value = {"processInfo": [{"id": 42, "type": "browser"}]}
            backend._connect(lambda: None)
            self.assertEqual(cdp.call_args.args[0], "ws://127.0.0.1:9222/devtools/page/owned")

    def test_closed_tracked_target_does_not_take_over_other_tab(self):
        backend = EdgeYouTube(self.temp.name)
        backend.profile = Path(self.temp.name)
        (backend.profile / "DevToolsActivePort").write_text("9222\n/path", encoding="utf-8")
        backend.process = MagicMock()
        backend.process.poll.return_value = None
        backend.target_id = "closed"
        with patch("httpx.Client") as client, patch("core_brain.youtube_tool.CDP") as cdp:
            client.return_value.__enter__.return_value.get.return_value.json.return_value = [
                {"id": "other", "type": "page", "url": URL}]
            with self.assertRaises(ValueError):
                backend._connect(lambda: None)
            cdp.assert_not_called()

    def test_model_route_uses_python_callback_not_startmenu(self):
        client = MagicMock()
        client.post.return_value.json.return_value = {"choices": [{"message": {"content": json.dumps(dict(
            intent="open_youtube", query="secondary", candidate_id=None, task_id=None, message=None))}}]}
        callback = MagicMock(return_value="verified")
        chat = GroqAgentChat(client, youtube=callback)
        with patch("core_brain.groq_agent_chat.AppToolSession") as apps:
            self.assertEqual(chat.send("open youtube on side"), "verified")
            apps.assert_not_called()
        callback.assert_called_once_with("open youtube on side", "secondary")

    def test_model_cannot_supply_url_or_shell_as_selector(self):
        for selector in ["https://evil.org", "cmd.exe", "0", "99"]:
            with self.assertRaises(ValueError):
                AppDecision.parse(json.dumps(dict(intent="open_youtube", query=selector,
                                                 candidate_id=None, task_id=None, message=None)))


if __name__ == "__main__":
    unittest.main()
