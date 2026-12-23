"""Behavioral memory tests: persistence, graph, replacement, forgetting and adapters."""
from collections import deque
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_brain.memory_store import MemoryStore, handle_memory_command
from core_brain.groq_text_chat import GroqTextChat
from core_brain.groq_agent_chat import GroqAgentChat
from core_brain.text_chat import TextChat
from chat_terminal import run_session


class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "memory.sqlite3"
        self.store = MemoryStore(self.path)
        self.addCleanup(self.store.close)

    def test_reopen_remembers_and_graph_has_subject_predicate_object(self):
        self.store.put("preference", "music", "nhạc lofi")
        with MemoryStore(self.path) as other:
            self.assertEqual(other.list()[0]["value"], "nhạc lofi")
            row = other.db.execute("""SELECT s.value, f.predicate, o.value FROM facts f
                JOIN nodes s ON s.id=f.subject JOIN nodes o ON o.id=f.object""").fetchone()
            self.assertEqual(tuple(row), ("user", "music", "nhạc lofi"))
            self.assertEqual(other.list()[0]["source"], "explicit_user_command")

    def test_independent_process_reads_committed_memory(self):
        self.store.put("preference", "music", "lofi")
        script = ("import sys,json; from core_brain.memory_store import MemoryStore; "
                  "s=MemoryStore(sys.argv[1]); print(json.dumps(s.list())); s.close()")
        result = subprocess.run([sys.executable, "-B", "-c", script, str(self.path)],
                                cwd=Path(__file__).resolve().parents[1], capture_output=True,
                                text=True, check=True, timeout=15)
        self.assertEqual(json.loads(result.stdout)[0]["value"], "lofi")

    def test_vietnamese_music_question_recalls_english_key(self):
        self.store.put("preference", "music", "lofi")
        self.assertEqual(json.loads(self.store.context("Tôi thích nghe nhạc gì?"))[0]["value"], "lofi")

    def test_replace_excludes_old_version_and_duplicate_is_noop(self):
        self.store.put("preference", "music", "lofi")
        self.assertFalse(self.store.put("preference", "music", "lofi"))
        self.store.put("preference", "music", "jazz")
        self.assertEqual(self.store.search("lofi"), [])
        self.assertEqual(self.store.list()[0]["value"], "jazz")
        self.assertEqual(self.store.db.execute("SELECT count(*) FROM facts").fetchone()[0], 2)

    def test_forget_removes_all_versions_and_orphan_literals(self):
        self.store.put("preference", "music", "lofi")
        self.store.put("preference", "music", "jazz")
        self.assertTrue(self.store.forget("preference", "music"))
        self.assertFalse(self.store.forget("preference", "music"))
        self.assertEqual(self.store.db.execute("SELECT count(*) FROM facts").fetchone()[0], 0)
        self.assertEqual(self.store.db.execute("SELECT count(*) FROM nodes WHERE type='literal'").fetchone()[0], 0)
        with MemoryStore(self.path) as other:
            self.assertEqual(other.context("music jazz lofi"), "")

    def test_shared_value_is_retained_for_other_fact(self):
        self.store.put("preference", "music", "lofi")
        self.store.put("preference", "relax", "lofi")
        self.store.forget("preference", "music")
        self.assertEqual(len(self.store.search("lofi")), 1)

    def test_vietnamese_without_accents_and_fts_metacharacters(self):
        self.store.put("preference", "music", "Nhạc nhẹ để làm việc")
        self.assertEqual(len(self.store.search("nhac nhe")), 1)
        self.assertEqual(self.store.search('" OR * : ()'), [])
        self.assertEqual(self.store.search("khongtimthay"), [])

    def test_context_only_has_matching_facts_and_explicit_display_default(self):
        self.store.put("config", "display.default", "Màn phụ")
        self.store.put("preference", "music", "lofi")
        context = json.loads(self.store.context("youtube"))
        self.assertEqual([row["key"] for row in context], ["display.default"])
        self.assertEqual(len(json.loads(self.store.context("lofi"))), 2)

    def test_invalid_writes_are_rejected(self):
        for kind, key, value in [("grant", "open", "yes"), ("config", "../file", "x"),
                                 ("preference", "music", " "), ("preference", "music", "x" * 1001)]:
            with self.assertRaises(ValueError):
                self.store.put(kind, key, value)
        self.assertEqual(self.store.list(), [])

    def test_commands_get_update_forget_and_bad_syntax(self):
        self.assertIsNone(handle_memory_command(self.store, "hello"))
        self.assertTrue(handle_memory_command(self.store, "/memory set preference music lofi")[1])
        self.assertIn("lofi", handle_memory_command(self.store, "/memory get preference music")[0])
        with self.assertRaises(ValueError):
            handle_memory_command(self.store, "/memory forget preference")
        self.assertTrue(handle_memory_command(self.store, "/memory forget preference music")[1])

    def test_wrong_schema_is_not_overwritten(self):
        path = Path(self.temp.name) / "future.sqlite3"
        with sqlite3.connect(path) as db:
            db.execute("PRAGMA user_version=99")
        with self.assertRaises(ValueError):
            MemoryStore(path)
        with sqlite3.connect(path) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 99)

    def test_terminal_memory_commands_do_not_call_ai_and_clear_stale_history(self):
        chat = MagicMock()
        chat.history = [{"role": "assistant", "content": "old music"}]
        chat.turns = deque([["old", "old"]])
        inputs = iter(["/memory set preference music lofi", "/memory list", "/memory forget preference music", "/quit"])
        run_session(chat, "fake", lambda _: next(inputs), lambda _: None, memory=self.store)
        chat.send.assert_not_called()
        self.assertEqual(chat.history, [])
        self.assertEqual(list(chat.turns), [])
        self.assertEqual(self.store.list(), [])

    def test_terminal_supplies_context_without_saving_conversation(self):
        self.store.put("preference", "music", "lofi")
        chat = MagicMock()
        chat.send.return_value = "lofi"
        inputs = iter(["lofi?", "/quit"])
        run_session(chat, "fake", lambda _: next(inputs), lambda _: None, memory=self.store)
        self.assertIn("lofi", chat.send.call_args.kwargs["memory_context"])
        self.assertEqual(len(self.store.list()), 1)

    def test_failed_read_never_calls_model(self):
        chat = MagicMock()
        inputs = iter(["question", "/quit"])
        with patch.object(self.store, "context", side_effect=sqlite3.DatabaseError("broken")):
            run_session(chat, "fake", lambda _: next(inputs), lambda _: None, memory=self.store)
        chat.send.assert_not_called()


class MemoryAdapterTests(unittest.TestCase):
    def test_groq_text_context_is_transient(self):
        client = MagicMock()
        client.post.return_value.json.return_value = {"choices": [{"message": {"content": "Answer"}}]}
        chat = GroqTextChat(client)
        chat.send("music?", memory_context='[{"value":"lofi"}]')
        self.assertIn("lofi", json.dumps(client.post.call_args.kwargs["json"]))
        self.assertNotIn("lofi", json.dumps(chat.history))
        chat.send("next")
        self.assertNotIn("lofi", json.dumps(client.post.call_args.kwargs["json"]))

    def test_gemini_context_is_transient(self):
        client = MagicMock()
        client.models.generate_content.return_value = SimpleNamespace(text="Answer")
        chat = TextChat(client, "fake")
        chat.send("music?", memory_context='[{"value":"lofi"}]')
        sent = client.models.generate_content.call_args.kwargs["contents"]
        self.assertIn("lofi", sent[-1].parts[0].text)
        self.assertEqual(chat.history[0].parts[0].text, "music?")

    def test_agent_memory_is_data_and_does_not_launch(self):
        client = MagicMock()
        client.post.return_value.json.return_value = {"choices": [{"message": {"content": json.dumps({
            "intent": "chat", "query": None, "candidate_id": None,
            "task_id": None, "message": "lofi"})}}]}
        chat = GroqAgentChat(client)
        with patch("core_brain.groq_agent_chat.AppToolSession") as tools:
            self.assertEqual(chat.send("music?", memory_context='[{"value":"lofi"}]'), "lofi")
            tools.assert_not_called()
        body = client.post.call_args.kwargs["json"]
        self.assertIn("memory_data", body["messages"][-1]["content"])
        self.assertEqual(chat.task_manager.current.launches, 0)


if __name__ == "__main__":
    unittest.main()
