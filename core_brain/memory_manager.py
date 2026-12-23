"""Atomic JSON source of truth and rebuildable local Chroma index."""
from collections import deque
from datetime import datetime, timezone
import hashlib
import json
import logging
from pathlib import Path
import tempfile
import threading

log = logging.getLogger(__name__)


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     suffix=".tmp", delete=False) as stream:
        temp = Path(stream.name)
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.flush()
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


class MemoryManager:
    def __init__(self, data_dir, vector=True, on_memory=None):
        self.data = Path(data_dir)
        self.lock = threading.RLock()
        self.recent = deque(maxlen=10)
        self.on_memory = on_memory or (lambda text: None)
        self.data.mkdir(parents=True, exist_ok=True)
        path = self.data / "user_profile.json"
        if not path.exists():
            example = self.data / "user_profile.example.json"
            atomic_json(path, json.loads(example.read_text(encoding="utf-8")) if example.exists()
                        else {k: [] for k in ("current_projects", "daily_habits", "learned_facts")})
        self.profile = json.loads(path.read_text(encoding="utf-8"))
        persona = self.data / "persona_style.json"
        self.persona = json.loads(persona.read_text(encoding="utf-8")) if persona.exists() else {}
        records = self.data / "memories.json"
        self.records = json.loads(records.read_text(encoding="utf-8")) if records.exists() else []
        # Repair profile if interrupted between the two atomic writes.
        for record in self.records:
            values = self.profile.setdefault(record["category"], [])
            if record["content"] not in values:
                values.append(record["content"])
        atomic_json(path, self.profile)
        self.collection = self.styles = None
        if vector:
            try:
                import chromadb
                self.client = chromadb.PersistentClient(path=str(self.data / "chroma_db"))
                self.collection = self.client.get_or_create_collection("memories")
                self.styles = self.client.get_or_create_collection("persona_examples")
                if self.records:
                    self.collection.upsert(ids=[r["id"] for r in self.records],
                                           documents=[r["content"] for r in self.records])
                examples = self.persona.get("examples", [])
                if examples:
                    self.styles.upsert(ids=[str(i) for i in range(len(examples))], documents=examples)
            except Exception:
                log.exception("Chroma unavailable; using persistent JSON search")
                self.collection = self.styles = None

    def save_new_memory(self, category: str, content: str) -> str:
        """Save a personal fact. category: current_projects, daily_habits or learned_facts."""
        if category not in {"current_projects", "daily_habits", "learned_facts"}:
            raise ValueError("Unknown memory category")
        content = content.strip()
        if not content or len(content) > 4000:
            raise ValueError("Memory must contain 1–4000 characters")
        key = hashlib.sha256((category + ":" + content).encode()).hexdigest()
        with self.lock:
            if any(r["id"] == key for r in self.records):
                return "Thông tin này đã được lưu."
            record = dict(id=key, category=category, content=content,
                          timestamp=datetime.now(timezone.utc).isoformat())
            updated = self.records + [record]
            atomic_json(self.data / "memories.json", updated)
            self.records = updated
            self.profile.setdefault(category, []).append(content)
            atomic_json(self.data / "user_profile.json", self.profile)
            if self.collection is not None:
                try:
                    self.collection.upsert(ids=[key], documents=[content])
                except Exception:
                    log.exception("Memory saved to JSON; index update failed")
            self.on_memory(content)
        return "Đã lưu: " + content

    def context(self, query):
        with self.lock:
            matches = self._search(self.collection, query, [r["content"] for r in self.records])
            examples = self._search(self.styles, query, self.persona.get("examples", []))
            persona = {k: v for k, v in self.persona.items() if k != "examples"}
            return json.dumps(dict(profile=self.profile, persona=persona,
                                   recent=list(self.recent), memories=matches,
                                   style_examples=examples), ensure_ascii=False)

    @staticmethod
    def _search(collection, query, fallback):
        if collection is not None:
            try:
                count = collection.count()
                if count:
                    return collection.query(query_texts=[query], n_results=min(3, count))["documents"][0]
            except Exception:
                log.exception("Vector query failed")
        terms = set(query.casefold().split())
        return sorted(fallback, key=lambda text: len(terms & set(text.casefold().split())), reverse=True)[:3]

    def remember_turn(self, user, assistant):
        with self.lock:
            self.recent.extend([{"role": "user", "text": user}, {"role": "assistant", "text": assistant}])
