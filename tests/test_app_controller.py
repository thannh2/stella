"""Mock model decisions test the controller, not natural-language accuracy."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch
import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_brain.app_catalog import AppCatalog
from core_brain.app_decision import AppDecision, AppTask
from core_brain.app_launcher import LaunchResult, LaunchError
from core_brain.groq_agent_chat import GroqAgentChat


def plan(intent, **kwargs):
    return dict(intent=intent, query=None, candidate_id=None, task_id=None, message=None) | kwargs


class DecisionTests(unittest.TestCase):
    def test_valid_decisions(self):
        for payload in [plan("chat", message="4"), plan("find_app", query="Spotify"),
                        plan("open_app", query="Spotify"),
                        plan("open_app", candidate_id="app_x", task_id="task_x"),
                        plan("clarify", message="Which?"), plan("cancel"),
                        plan("unsupported", message="No playback")]:
            self.assertEqual(AppDecision.parse(json.dumps(payload)).intent, payload["intent"])

    def test_omitted_optional_fields_are_null_but_required_action_fields_still_checked(self):
        decision = AppDecision.parse('{"intent":"open_app","query":"Spotify"}')
        self.assertIsNone(decision.candidate_id)
        self.assertIsNone(decision.message)
        self.assertEqual(AppDecision.parse('{"intent":"cancel"}').intent, "cancel")
        for text in ['{"intent":"open_app"}', '{"intent":"chat"}', '{"intent":"open_app","query":"Spotify","approved":true}']:
            with self.assertRaises(ValueError):
                AppDecision.parse(text)

    def test_invalid_contracts_are_rejected(self):
        for payload in [[], {}, plan("run_shell", query="calc"), plan("open_app"),
                        plan("open_app", query="Spotify", candidate_id="app_x", task_id="t"),
                        plan("open_app", candidate_id="app_x"),
                        plan("find_app", query="Spotify", task_id="t"),
                        plan("chat", message="Done", query="Spotify"),
                        plan("open_app", query="Spotify", message="Approved"),
                        plan("cancel", message="open"), plan("clarify"),
                        plan("find_app", query=True), plan("find_app", query=" "*5),
                        plan("open_app", query="x"*121), plan("chat", message="x"*2001),
                        plan("chat", message="4", approved=True)]:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                AppDecision.parse(json.dumps(payload))
        for text in ['{"intent":"chat","intent":"cancel"}', "invalid"]:
            with self.assertRaises(ValueError):
                AppDecision.parse(text)


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.catalog = AppCatalog([{"Name": "Spotify", "AppID": "music"},
                                   {"Name": "Cốc Cốc", "AppID": "browser"},
                                   {"Name": "Cốc Cốc Search", "AppID": "search"}])
        self.spotify = next(a for a in self.catalog.apps if a.name == "Spotify")
        self.browser = next(a for a in self.catalog.apps if a.name == "Cốc Cốc")
        self.sent = []
        self.confirm = MagicMock(return_value=True)
        self.discover = patch("core_brain.app_tools.AppCatalog.discover", return_value=self.catalog).start()
        patch("core_brain.app_tools.resolve_app", side_effect=lambda identity:
              next(a for a in self.catalog.apps if a.id == identity)).start()
        self.launch = patch("core_brain.app_tools.open_app", side_effect=lambda identity, **kwargs:
                            LaunchResult(identity, next(a.name for a in self.catalog.apps if a.id == identity))).start()
        self.addCleanup(patch.stopall)

    def chat(self, decisions, max_turns=10):
        decisions = iter(decisions)
        def respond(request):
            self.sent.append(json.loads(request.content))
            item = next(decisions)
            if callable(item):
                item = item(self.sent[-1])
            if isinstance(item, httpx.Response):
                return item
            return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(item, ensure_ascii=False)}}]})
        client = httpx.Client(transport=httpx.MockTransport(respond))
        self.addCleanup(client.close)
        return GroqAgentChat(client, confirm=self.confirm, max_turns=max_turns)

    def task(self):
        return AppTask("t", "open_app", "Cốc Cốc", (self.browser,))

    def select(self, body):
        task = json.loads(body["messages"][-1]["content"])["task"]
        return plan("open_app", candidate_id=task["candidates"][0]["candidate_id"], task_id=task["task_id"])

    def test_model_decides_query_without_sentence_patterns(self):
        chat = self.chat([plan("open_app", query="Spotify")])
        answer = chat.send("Tôi cần dùng Spotfy, bật ứng dụng đó giúp nhé")
        self.assertIn("Đã gửi yêu cầu mở Spotify", answer)
        self.assertIn("Chưa tự kiểm tra", answer)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.sent[0]["response_format"]["type"], "json_schema")
        self.assertIs(self.sent[0]["response_format"]["json_schema"]["strict"], True)
        self.assertNotIn("tools", self.sent[0])
        self.confirm.assert_called_once_with(self.spotify)
        self.launch.assert_called_once()
        self.assertEqual(self.launch.call_args.args[0], self.spotify.id)

    def test_search_does_not_launch(self):
        chat = self.chat([plan("find_app", query="Spotify")])
        chat.send("Máy có Spotify không?")
        self.assertEqual(chat.task.goal, "find_app")
        self.confirm.assert_not_called()
        self.launch.assert_not_called()

    def test_ambiguous_choice_uses_context_and_fresh_search(self):
        chat = self.chat([plan("open_app", query="Cốc Cốc"), self.select])
        self.assertIn("Cốc Cốc Search", chat.send("Tôi cần trình duyệt Cốc Cốc"))
        self.assertEqual(len(chat.task.candidates), 2)
        self.confirm.assert_not_called()
        self.assertIn("Đã gửi yêu cầu mở Cốc Cốc.", chat.send("Cái đầu tiên, đừng chọn Search"))
        self.assertIsNone(chat.task)
        self.assertEqual(self.discover.call_count, 2)
        self.confirm.assert_called_once_with(self.browser)

    def test_single_match_followup_searches_again(self):
        chat = self.chat([plan("find_app", query="Spotify"), self.select])
        chat.send("Tìm Spotify")
        chat.send("Đúng cái đó, chạy lên giúp")
        self.assertEqual(self.discover.call_count, 2)
        self.launch.assert_called_once()

    def test_missing_or_foreign_task_id_is_rejected(self):
        for task in [None, AppTask("new", "open_app", "Cốc Cốc", (self.browser,))]:
            chat = self.chat([plan("open_app", candidate_id=self.browser.id, task_id="old")])
            chat.task = task
            self.assertIn("không thuộc", chat.send("Mở app đó"))
        self.confirm.assert_not_called()
        self.discover.assert_not_called()

    def test_foreign_candidate_is_rejected(self):
        chat = self.chat([plan("open_app", candidate_id=self.spotify.id, task_id="t")])
        chat.task = self.task()
        chat.send("mở nó")
        self.confirm.assert_not_called()

    def test_removed_selection_is_not_replaced_by_similar_name(self):
        chat = self.chat([plan("open_app", candidate_id=self.browser.id, task_id="t")])
        chat.task = self.task()
        self.discover.return_value = AppCatalog([{"Name": "Cốc Cốc Search", "AppID": "search"}])
        chat.send("cái không có chữ Search")
        self.confirm.assert_not_called()
        self.assertIsNone(chat.task)

    def test_changed_identity_is_rejected(self):
        chat = self.chat([plan("open_app", candidate_id=self.browser.id, task_id="t")])
        chat.task = self.task()
        self.discover.return_value = AppCatalog([{"Name": "Cốc Cốc", "AppID": "replacement"}])
        self.assertIn("đã thay đổi", chat.send("cái đó"))
        self.confirm.assert_not_called()

    def test_duplicate_selected_names_remain_ambiguous(self):
        self.catalog.apps += AppCatalog([{"Name": "Cốc Cốc", "AppID": "duplicate"}]).apps
        chat = self.chat([plan("open_app", candidate_id=self.browser.id, task_id="t")])
        chat.task = self.task()
        chat.send("Cốc Cốc")
        self.confirm.assert_not_called()
        self.assertEqual(len(chat.task.candidates), 2)

    def test_decline_clears_task_and_stale_reply_cannot_replay(self):
        self.confirm.return_value = False
        chat = self.chat([plan("open_app", query="Spotify"),
                          plan("open_app", candidate_id=self.spotify.id, task_id="old")])
        self.assertIn("Đã hủy", chat.send("Mở Spotify"))
        chat.send("y")
        self.confirm.assert_called_once()
        self.launch.assert_not_called()
        self.assertIsNone(chat.task)

    def test_non_boolean_confirmation_cannot_launch(self):
        self.confirm.return_value = "yes"
        chat = self.chat([plan("open_app", query="Spotify")])
        self.assertIn("Đã hủy", chat.send("hãy chạy Spotify"))
        self.launch.assert_not_called()

    def test_launch_failure_is_not_retried(self):
        self.launch.side_effect = LaunchError("Cannot launch")
        chat = self.chat([plan("open_app", query="Spotify")])
        answer = chat.send("hãy mở nó")
        self.assertIn("Cannot launch", answer)
        self.assertNotIn("Đã gửi", answer)
        self.launch.assert_called_once()
        self.assertEqual(len(self.sent), 1)

    def test_chat_and_unsupported_do_not_execute(self):
        chat = self.chat([plan("chat", message="4"), plan("unsupported", message="Chưa có công cụ phát nhạc.")])
        self.assertEqual(chat.send("2+2"), "4")
        chat.send("mở youtube rồi phát bài tôi thích")
        self.discover.assert_not_called()
        self.confirm.assert_not_called()

    def test_clarify_preserves_task_cancel_and_chat_clear_it(self):
        chat = self.chat([plan("clarify", message="Bạn chọn app nào?"), plan("cancel"), plan("chat", message="4")])
        task = self.task()
        chat.task = task
        chat.send("cái kia")
        self.assertEqual(chat.task, task)
        chat.send("thôi bỏ qua")
        self.assertIsNone(chat.task)
        chat.task = task
        chat.send("2+2")
        self.assertIsNone(chat.task)

    def test_invalid_decision_has_no_side_effects_or_history(self):
        chat = self.chat([plan("open_app", query="Spotify", approved=True)])
        self.assertIn("ch\u01b0a h\u1ee3p l\u1ec7", chat.send("mở Spotify"))
        self.assertEqual(len(chat.turns), 0)
        self.discover.assert_not_called()

    def test_model_cannot_bypass_controller_with_tool_calls(self):
        response = httpx.Response(200, json={"choices": [{"message": {
            "content": json.dumps(plan("open_app", query="Spotify")),
            "tool_calls": [{"function": {"name": "open_app", "arguments": "{}"}}]}}]})
        chat = self.chat([response])
        self.assertIn("ch\u01b0a h\u1ee3p l\u1ec7", chat.send("mo Spotify"))
        self.discover.assert_not_called()
        self.confirm.assert_not_called()

    def test_json_generation_400_does_not_execute_failed_generation(self):
        response = httpx.Response(400, json={"error": {"code": "json_validate_failed",
            "message": "Failed to generate JSON", "failed_generation": '{"intent":"open_app","query":"Zalo"}'}})
        chat = self.chat([response])
        self.assertIn("ch\u01b0a th\u1ef1c hi\u1ec7n", chat.send("m\u1edf zalo"))
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(len(chat.turns), 0)
        self.assertEqual(chat.task_manager.current.state, "failed")
        self.confirm.assert_not_called()
        self.discover.assert_not_called()

    def test_new_named_app_request_replaces_old_candidate_context(self):
        chat = self.chat([plan("open_app", query="Spotify")])
        chat.task = self.task()
        answer = chat.send("Open another app")
        self.confirm.assert_called_once_with(self.spotify)
        self.assertIn("Spotify", answer)
        self.assertIsNone(chat.task)

    def test_429_preserves_task_and_excludes_failed_turn(self):
        chat = self.chat([httpx.Response(429, json={"error": {"message": "quota"}})])
        chat.task = self.task()
        with self.assertRaises(httpx.HTTPStatusError):
            chat.send("cái đầu")
        self.assertEqual(chat.task.id, "t")
        self.assertEqual(len(chat.turns), 0)
        self.assertEqual(len(self.sent), 1)
        self.launch.assert_not_called()

    def test_history_is_bounded(self):
        chat = self.chat([plan("chat", message="ok")]*4, max_turns=2)
        for text in ["a", "b", "c", "d"]:
            chat.send(text)
        self.assertEqual(len(chat.turns), 2)
        self.assertEqual(len(self.sent[-1]["messages"]), 6)

    def test_blank_input_does_not_call_model(self):
        chat = self.chat([])
        with self.assertRaises(ValueError):
            chat.send(" ")
        self.assertEqual(self.sent, [])

    def test_false_chat_status_is_not_reported_as_execution(self):
        chat = self.chat([plan("chat", message="Đã mở Cốc Cốc.")])
        self.assertIn("Chưa thực hiện", chat.send("Cốc Cốc"))
        self.launch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
