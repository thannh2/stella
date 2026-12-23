"""Extraction contracts, user review, evidence migration and terminal boundaries."""
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_brain.memory_extraction import MemoryProposal, GroqMemoryExtractor, review_proposal
from core_brain.memory_store import MemoryStore
from core_brain.confirmation import ConfirmationManager
from chat_terminal import run_session

TEXT = "Hãy nhớ tôi thích nhạc lofi"


def payload(**kwargs):
    data = dict(action="upsert", kind="preference", key="music", value="lofi",
                scope="long_term", evidence=TEXT)
    data.update(kwargs)
    return json.dumps(data, ensure_ascii=False)


class ExtractionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "memory.sqlite3"
        self.store = MemoryStore(self.path)
        self.addCleanup(self.store.close)
        self.proposal = MemoryProposal.parse(payload(), TEXT)

    def review(self, reply="đồng ý", proposal=None, text=TEXT, manager=None):
        return review_proposal(self.store, proposal or self.proposal, text,
                               lambda _: reply, lambda _: None, manager or ConfirmationManager())

    def test_valid_relation_is_only_written_after_human_review(self):
        self.assertEqual(self.store.list(), [])
        self.assertEqual(self.review(), (True, True))
        row = self.store.list()[0]
        self.assertEqual(row["source"], "confirmed_llm_extraction")
        self.assertEqual(row["evidence"], TEXT)

    def test_declined_or_unclear_confirmation_does_not_write(self):
        for reply in ["hủy", "maybe", "y and open youtube"]:
            self.assertEqual(self.review(reply), (True, False))
        self.assertEqual(self.store.list(), [])

    def test_expired_approval_does_not_write(self):
        ticks = iter([0, 30])
        self.assertEqual(self.review(manager=ConfirmationManager(clock=lambda: next(ticks))), (True, False))
        self.assertEqual(self.store.list(), [])

    def test_concurrent_edit_during_review_is_not_overwritten(self):
        def approve(_):
            self.store.put("preference", "music", "jazz")
            return "y"
        result = review_proposal(self.store, self.proposal, TEXT, approve, lambda _: None, ConfirmationManager())
        self.assertEqual(result, (True, False))
        self.assertEqual(self.store.list()[0]["value"], "jazz")

    def test_temporary_none_and_clarify_never_persist(self):
        for action, scope in [("none", None), ("clarify", None), ("temporary", "this_turn")]:
            p = MemoryProposal.parse(payload(action=action, kind=None, key=None, value=None,
                                             evidence=None, scope=scope), TEXT)
            self.review(proposal=p)
        self.assertEqual(self.store.list(), [])

    def test_fabricated_evidence_unknown_relation_and_bad_scope_are_rejected(self):
        for changes in [dict(evidence="not in source"), dict(kind="grant"), dict(key="shell"),
                        dict(scope="this_turn"), dict(value=True), dict(action="execute"),
                        dict(action="forget"), dict(action="none")]:
            with self.assertRaises(ValueError):
                MemoryProposal.parse(payload(**changes), TEXT)

    def test_duplicate_or_extra_fields_rejected(self):
        for raw in [payload()[:-1] + ',"action":"forget"}', payload()[:-1] + ',"script":"run"}', '[]']:
            with self.assertRaises(ValueError):
                MemoryProposal.parse(raw, TEXT)

    def test_forget_removes_all_versions(self):
        self.store.put("preference", "music", "jazz")
        self.store.put("preference", "music", "lofi")
        text = "Quên sở thích nhạc của tôi"
        proposal = MemoryProposal.parse(payload(action="forget", value=None, evidence=text), text)
        self.review(proposal=proposal, text=text)
        self.assertEqual(self.store.list(), [])
        self.assertEqual(self.store.db.execute("SELECT count(*) FROM facts").fetchone()[0], 0)

    def test_http_extractor_is_one_request_and_no_tools(self):
        client = MagicMock()
        client.post.return_value.json.return_value = {"choices": [{"message": {"content": payload()}}]}
        extractor = GroqMemoryExtractor(client, "qwen/qwen3.8-27b")
        self.assertEqual(extractor.extract(TEXT), self.proposal)
        self.assertEqual(client.post.call_count, 1)
        body = client.post.call_args.kwargs["json"]
        self.assertEqual(body["response_format"]["type"], "json_schema")
        self.assertNotIn("tools", body)
        self.assertEqual(self.store.list(), [])

    def test_tool_call_or_json_failure_never_becomes_a_fact(self):
        client = MagicMock()
        extractor = GroqMemoryExtractor(client, "fake")
        for message in [{"content": payload(), "tool_calls": [{"name": "open_app"}]}, {"content": "broken"}]:
            client.post.return_value.json.return_value = {"choices": [{"message": message}]}
            with self.assertRaises(ValueError):
                extractor.extract(TEXT)
        self.assertEqual(self.store.list(), [])

    def test_terminal_confirmed_memory_skips_action_and_clears_ram(self):
        chat, extractor = MagicMock(), MagicMock()
        chat.history = [{"role": "assistant", "content": "old fact"}]
        extractor.extract.return_value = self.proposal
        inputs = iter([TEXT, "oke", "/quit"])
        run_session(chat, "fake", lambda _: next(inputs), lambda _: None,
                    provider="groq", memory=self.store, extractor=extractor)
        chat.send.assert_not_called()
        self.assertEqual(chat.history, [])
        self.assertEqual(self.store.list()[0]["value"], "lofi")

    def test_terminal_temporary_input_still_reaches_chat_without_overwriting_default(self):
        self.store.put("config", "display.default", "secondary")
        chat, extractor = MagicMock(), MagicMock()
        extractor.extract.return_value = MemoryProposal("temporary", scope="this_turn")
        text = "Lần này mở trên màn chính"
        inputs = iter([text, "/quit"])
        run_session(chat, "fake", lambda _: next(inputs), lambda _: None,
                    provider="groq", memory=self.store, extractor=extractor)
        self.assertEqual(chat.send.call_args.args[0], text)
        self.assertEqual(self.store.list()[0]["value"], "secondary")

    def test_terminal_invalid_extraction_does_not_call_chat_or_write(self):
        chat, extractor = MagicMock(), MagicMock()
        extractor.extract.side_effect = ValueError("invalid")
        inputs = iter([TEXT, "/quit"])
        run_session(chat, "fake", lambda _: next(inputs), lambda _: None,
                    provider="groq", memory=self.store, extractor=extractor)
        chat.send.assert_not_called()
        self.assertEqual(self.store.list(), [])

    def test_store_requires_evidence_for_extracted_source(self):
        with self.assertRaises(ValueError):
            self.store.put("preference", "music", "lofi", source="confirmed_llm_extraction")

    def test_schema_one_migration_preserves_existing_fact(self):
        path = self.path.parent / "old.sqlite3"
        with sqlite3.connect(path) as db:
            db.executescript("""CREATE TABLE nodes(id INTEGER PRIMARY KEY,type TEXT,value TEXT,UNIQUE(type,value));
                CREATE TABLE facts(id INTEGER PRIMARY KEY,subject INTEGER,kind TEXT,predicate TEXT,
                object INTEGER,source TEXT,created_at TEXT,superseded_at TEXT);
                INSERT INTO nodes VALUES(1,'person','user'),(2,'literal','lofi');
                INSERT INTO facts VALUES(1,1,'preference','music',2,'explicit_user_command','2026-10-24',NULL);
                PRAGMA user_version=1;""")
        with MemoryStore(path) as store:
            self.assertEqual(store.list()[0]["value"], "lofi")
            self.assertIsNone(store.list()[0]["evidence"])
            self.assertEqual(store.db.execute("PRAGMA user_version").fetchone()[0], 2)


if __name__ == "__main__":
    unittest.main()
