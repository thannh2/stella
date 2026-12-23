"""Inspect exact bounded retrieval, persistent lifecycle, and no API on preview."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core_brain.memory_store import MemoryStore, handle_memory_command, CONTEXT_MAX_CHARS
from chat_terminal import run_session


class RecallTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = MemoryStore(Path(folder.name) / "test.db")
        self.addCleanup(self.store.close)

    def test_preview_matches_model_context_without_mutation(self):
        self.store.put("preference", "music", "lofi")
        before = self.store.list()
        text, changed = handle_memory_command(self.store, "/memory recall Tôi thích nhạc gì?")
        self.assertEqual(text, self.store.context("Tôi thích nhạc gì?"))
        self.assertFalse(changed)
        self.assertEqual(before, self.store.list())

    def test_context_budget_keeps_complete_facts_and_evidence(self):
        evidence = "nguồn " * 500
        for n in range(6):
            self.store.put("preference", "music" + str(n), "lofi " * 190,
                           source="confirmed_llm_extraction", evidence=evidence)
        context = self.store.context("lofi")
        self.assertLessEqual(len(context), CONTEXT_MAX_CHARS)
        rows = json.loads(context)
        self.assertTrue(rows)
        self.assertLess(len(rows), 5)
        self.assertTrue(all(row["evidence"] == evidence for row in rows))
        self.assertTrue(all(row["value"] == ("lofi " * 190).strip() for row in rows))

    def test_small_results_preserve_relevance_order_and_no_duplicates(self):
        self.store.put("config", "display.default", "secondary")
        self.store.put("preference", "music", "lofi")
        rows = json.loads(self.store.context("music display"))
        self.assertEqual(rows[0]["key"], "display.default")
        self.assertEqual(len({row["id"] for row in rows}), len(rows))

    def test_preview_does_not_call_model_or_clear_history(self):
        self.store.put("preference", "music", "lofi")
        chat = MagicMock()
        chat.history = ["still here"]
        commands = iter(["/memory recall music", "/quit"])
        run_session(chat, "", memory=self.store, input_fn=lambda _: next(commands), output=lambda _: None)
        chat.send.assert_not_called()
        self.assertEqual(chat.history, ["still here"])

    def test_unknown_or_forgotten_memories_are_not_selected(self):
        self.store.put("preference", "music", "lofi")
        self.assertEqual(self.store.context("quantum"), "")
        self.store.forget("preference", "music")
        reply, changed = handle_memory_command(self.store, "/memory recall music")
        self.assertNotIn('"value"', reply)
        self.assertFalse(changed)

    def test_full_lifecycle_runs_in_six_separate_processes(self):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "tools_setup/check_memory.py")],
                                cwd=ROOT, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.count(b"PASS:"), 6)
