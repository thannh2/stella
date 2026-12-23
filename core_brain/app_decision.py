"""Validated LLM decisions and Python-owned task context; no sentence matching."""
from dataclasses import dataclass
import json

INTENTS = {"chat", "find_app", "open_app", "open_youtube", "clarify", "cancel", "unsupported"}
FIELDS = {"intent", "query", "candidate_id", "task_id", "message"}


@dataclass(frozen=True)
class AppDecision:
    intent: str
    query: str = None
    candidate_id: str = None
    task_id: str = None
    message: str = None

    @classmethod
    def parse(cls, text):
        if not isinstance(text, str) or len(text) > 12000:
            raise ValueError("Invalid decision payload")
        def unique_object(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError("Duplicate decision field")
                result[key] = value
            return result
        value = json.loads(text, object_pairs_hook=unique_object)
        if not isinstance(value, dict) or "intent" not in value or not set(value) <= FIELDS:
            raise ValueError("Unexpected decision fields")
        # Omitted optional fields mean null, never permission or a default action.
        value = dict.fromkeys(FIELDS) | value
        if not isinstance(value["intent"], str) or value["intent"] not in INTENTS:
            raise ValueError("Unknown intent")
        for key in FIELDS - {"intent"}:
            item = value[key]
            limit = 2000 if key == "message" else 120
            if item is not None and (not isinstance(item, str) or not item.strip() or len(item) > limit):
                raise ValueError("Invalid decision field: " + key)
        intent, query, candidate, task, message = (value[k] for k in
                                                  ("intent", "query", "candidate_id", "task_id", "message"))
        if intent == "open_youtube":
            if any(x is not None for x in (candidate, task, message)) or (query is not None and query not in {"primary", "secondary"} and not (query.isascii() and query.isdigit() and 1 <= int(query) <= 32)):
                raise ValueError("YouTube accepts only an optional display selector")
        elif intent == "open_app":
            if message is not None or ((query is not None) == (candidate is not None)):
                raise ValueError("Opening needs a query OR a candidate")
            if (candidate is not None) != (task is not None):
                raise ValueError("Candidate selection requires task identity")
        elif intent == "find_app":
            if query is None or any(x is not None for x in (candidate, task, message)):
                raise ValueError("Search needs only a query")
        elif intent in {"chat", "clarify", "unsupported"}:
            if message is None or any(x is not None for x in (query, candidate, task)):
                raise ValueError("Text decisions cannot include actions")
        elif any(x is not None for x in (query, candidate, task, message)):
            raise ValueError("Cancellation cannot include actions")
        return cls(**value)


@dataclass(frozen=True)
class AppTask:
    id: str
    goal: str
    query: str
    candidates: tuple

    def context(self):
        return {"task_id": self.id, "goal": self.goal, "query": self.query,
                "candidates": [{"candidate_id": app.id, "name": app.name}
                               for app in self.candidates]}


def response_format(model):
    """Use documented constrained decoding for the current Qwen model."""
    if model != "qwen/qwen3.8-27b":
        return {"type": "json_object"}
    properties = {"intent": {"type": "string", "enum": sorted(INTENTS)}}
    properties.update({key: {"type": ["string", "null"]} for key in FIELDS - {"intent"}})
    return {"type": "json_schema", "json_schema": {
        "name": "stella_decision", "strict": True,
        "schema": {"type": "object", "properties": properties,
                   "required": sorted(FIELDS), "additionalProperties": False}}}
