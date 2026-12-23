"""Confirmation lifecycle and trusted-input adapter tests; no API or app launches."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_brain.confirmation import ConfirmationManager
from core_brain.task_manager import TaskManager
from chat_terminal import confirm_app
from core_brain.groq_agent_chat import GroqAgentChat


class ConfirmationTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.manager = ConfirmationManager(clock=lambda: self.now)
        self.app = SimpleNamespace(id="app_spotify", name="Spotify")

    def begin(self):
        return self.manager.begin("open_app", self.app.id, self.app.name)

    def test_typed_and_transcribed_phrases_use_same_parser(self):
        for answer in ["OKE", "ok", "okay", "ô kê", "Oke!", "y", "YES", "có", "đồng ý", "ĐỒNG Ý!", "mở đi", "  mo   di  "]:
            with self.subTest(answer=answer):
                request = self.begin()
                self.assertTrue(self.manager.submit(request.id, answer).approved)

    def test_negative_phrases_and_empty_input_decline(self):
        for answer in ["", "n", "no", "không", "hủy", "hủy bỏ", "không đồng ý", "thôi"]:
            with self.subTest(answer=answer):
                self.assertEqual(self.manager.submit(self.begin().id, answer).status, "declined")

    def test_uncertain_or_mixed_response_consumes_without_approving(self):
        for answer in ["oke nhưng đừng mở", "not okay", "ok?", "có lẽ", "đồng ý nhưng đừng mở", "mở đi rồi xóa file", True, None]:
            with self.subTest(answer=answer):
                request = self.begin()
                self.assertEqual(self.manager.submit(request.id, answer).status, "unclear")
                self.assertEqual(self.manager.submit(request.id, "y").status, "no_pending")

    def test_request_is_bound_to_action_target_and_unique_id(self):
        first = self.begin()
        self.assertEqual((first.action, first.target_id, first.target_name),
                         ("open_app", "app_spotify", "Spotify"))
        second = self.manager.begin("open_app", "app_coc", "Cốc Cốc")
        self.assertNotEqual(first.id, second.id)
        self.assertEqual(self.manager.submit(first.id, "y").status, "mismatch")
        self.assertTrue(self.manager.submit(second.id, "y").approved)

    def test_no_pending_confirmation_cannot_approve(self):
        self.assertEqual(self.manager.submit("old_request", "đồng ý").status, "no_pending")

    def test_approval_can_only_be_consumed_once(self):
        request = self.begin()
        self.assertTrue(self.manager.submit(request.id, "y").approved)
        self.assertFalse(self.manager.submit(request.id, "y").approved)

    def test_expiry_at_boundary_prevents_approval(self):
        request = self.begin()
        self.now += 30
        self.assertEqual(self.manager.submit(request.id, "y").status, "expired")
        self.assertFalse(self.manager.submit(request.id, "y").approved)

    def test_reply_before_deadline_is_accepted(self):
        request = self.begin()
        self.now += 29.9
        self.assertTrue(self.manager.submit(request.id, "y").approved)

    def test_cancel_prevents_later_approval(self):
        request = self.begin()
        self.manager.cancel(request.id)
        self.assertFalse(self.manager.submit(request.id, "mở đi").approved)

    def test_cancelling_stale_request_preserves_current_request(self):
        first = self.begin()
        second = self.begin()
        self.manager.cancel(first.id)
        self.assertTrue(self.manager.submit(second.id, "y").approved)

    def test_concurrent_duplicate_replies_approve_at_most_once(self):
        request = self.begin()
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: self.manager.submit(request.id, "y"), range(2)))
        self.assertEqual(sum(result.approved for result in results), 1)

    def test_invalid_timeout_and_missing_identity_are_rejected(self):
        for value in [0, -1, True, float("inf"), float("nan"), "30"]:
            with self.subTest(timeout=value), self.assertRaises(ValueError):
                ConfirmationManager(timeout_seconds=value)
        with self.assertRaises(ValueError):
            self.manager.begin("open_app", "", "Spotify")

    def test_terminal_accepts_natural_confirmation_and_describes_target(self):
        prompts = []
        result = confirm_app(self.app, input_fn=lambda prompt: prompts.append(prompt) or "đồng ý",
                             confirmations=self.manager)
        self.assertIs(result, True)
        self.assertIn("Spotify", prompts[0])
        self.assertIn("app_spotify", prompts[0])

    def test_terminal_expired_response_cannot_approve(self):
        output = []
        def respond(prompt):
            self.now += 31
            return "mở đi"
        self.assertIs(confirm_app(self.app, input_fn=respond, output=output.append,
                                  confirmations=self.manager), False)
        self.assertTrue(any("hết hạn" in line for line in output))

    def test_terminal_unclear_response_is_cancelled(self):
        output = []
        self.assertIs(confirm_app(self.app, input_fn=lambda _: "t", output=output.append,
                                  confirmations=self.manager), False)
        self.assertTrue(any("Chưa hiểu" in line for line in output))

    def test_terminal_cleans_up_on_eof_or_interrupt(self):
        for error in [EOFError, KeyboardInterrupt]:
            with self.subTest(error=error):
                requests = []
                original = self.manager.begin
                def capture(*args):
                    request = original(*args)
                    requests.append(request)
                    return request
                self.manager.begin = capture
                try:
                    if error is KeyboardInterrupt:
                        with self.assertRaises(KeyboardInterrupt):
                            confirm_app(self.app, input_fn=MagicMock(side_effect=error),
                                        confirmations=self.manager)
                    else:
                        self.assertFalse(confirm_app(self.app, input_fn=MagicMock(side_effect=error),
                                                     confirmations=self.manager))
                    self.assertFalse(self.manager.submit(requests[-1].id, "y").approved)
                finally:
                    self.manager.begin = original

    def test_tool_uses_natural_confirmation_before_launch(self):
        from core_brain.app_catalog import AppCatalog
        from core_brain.app_launcher import LaunchResult
        from core_brain.app_tools import AppToolSession
        catalog = AppCatalog([{"Name": "Spotify", "AppID": "music"}])
        app = catalog.apps[0]
        tasks = TaskManager()
        execution = tasks.begin("Open Spotify")
        session = AppToolSession(lambda app: confirm_app(
            app, input_fn=lambda _: "mo di", confirmations=self.manager),
                                 task_manager=tasks, task_id=execution.id)
        with patch("core_brain.app_tools.AppCatalog.discover", return_value=catalog), \
             patch("core_brain.app_tools.resolve_app", return_value=app), \
             patch("core_brain.app_tools.open_app", return_value=LaunchResult(app.id, app.name)) as launch:
            session.dispatch("find_apps", '{"query":"spotify"}')
            result = session.dispatch("open_app", json.dumps({"app_id": app.id}))
        self.assertEqual(result["status"], "launch_requested")
        launch.assert_called_once()
        self.assertEqual(launch.call_args.args[0], app.id)

    def test_tool_never_launches_after_confirmation_expires(self):
        from core_brain.app_catalog import AppCatalog
        from core_brain.app_tools import AppToolSession
        catalog = AppCatalog([{"Name": "Spotify", "AppID": "music"}])
        app = catalog.apps[0]
        def late_reply(_):
            self.now += 31
            return "y"
        tasks = TaskManager()
        execution = tasks.begin("Open Spotify")
        session = AppToolSession(lambda app: confirm_app(
            app, input_fn=late_reply, output=lambda _: None, confirmations=self.manager),
                                 task_manager=tasks, task_id=execution.id)
        with patch("core_brain.app_tools.AppCatalog.discover", return_value=catalog), \
             patch("core_brain.app_tools.resolve_app", return_value=app), \
             patch("core_brain.app_tools.open_app") as launch:
            session.dispatch("find_apps", '{"query":"spotify"}')
            result = session.dispatch("open_app", json.dumps({"app_id": app.id}))
        self.assertEqual(result["status"], "cancelled")
        launch.assert_not_called()

    def test_model_output_is_not_a_confirmation_source(self):
        import httpx
        payload = {"intent": "clarify", "query": None, "candidate_id": None,
                   "task_id": None, "message": "Please specify the app."}
        with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(
                200, json={"choices": [{"message": {"content": json.dumps(payload)}}]}))) as client:
            chat = GroqAgentChat(client)
            chat.send("dong y")
            self.assertEqual(self.manager.submit("invented", "dong y").status, "no_pending")


if __name__ == "__main__":
    unittest.main()
