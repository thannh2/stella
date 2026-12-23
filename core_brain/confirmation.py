"""One-use confirmation requests, independent of terminal input or speech recognition."""
from dataclasses import dataclass
import math
from threading import Lock
from time import monotonic
from uuid import uuid4

from .app_catalog import normalize


YES = frozenset({"y", "yes", "ok", "oke", "okay", "o ke", "co", "dong y", "mo di", "mo ung dung di"})
NO = frozenset({"", "n", "no", "khong", "huy", "huy bo", "thoi", "khong dong y"})


def is_confirmation_only(text):
    """Bare replies outside a trusted pending prompt cannot start a new action."""
    return (isinstance(text, str) and normalize(text).rstrip(".!? ") in
            ((YES | NO | {"okela"}) - {"", "mo di", "mo ung dung di"}))


@dataclass(frozen=True)
class ConfirmationRequest:
    id: str
    action: str
    target_id: str
    target_name: str
    expires_at: float


@dataclass(frozen=True)
class ConfirmationResult:
    status: str

    @property
    def approved(self):
        return self.status == "approved"


class ConfirmationManager:
    """Only trusted input adapters submit replies; model output is never an input source."""

    def __init__(self, timeout_seconds=30, clock=monotonic):
        if (isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float))
                or not math.isfinite(timeout_seconds) or timeout_seconds <= 0):
            raise ValueError("Confirmation timeout must be finite and positive")
        self.timeout_seconds = timeout_seconds
        self.clock = clock
        self._pending = None
        self._lock = Lock()

    def begin(self, action, target_id, target_name):
        if any(not isinstance(value, str) or not value.strip()
               for value in (action, target_id, target_name)):
            raise ValueError("Confirmation requires an action and target identity")
        with self._lock:
            request = ConfirmationRequest(uuid4().hex, action, target_id, target_name,
                                          self.clock() + self.timeout_seconds)
            # Replacing a request invalidates every reply carrying the old request ID.
            self._pending = request
            return request

    def is_pending(self, request_id):
        with self._lock:
            return (self._pending is not None and self._pending.id == request_id
                    and self.clock() < self._pending.expires_at)

    def submit(self, request_id, text):
        with self._lock:
            request = self._pending
            if request is None:
                return ConfirmationResult("no_pending")
            if request_id != request.id:
                return ConfirmationResult("mismatch")
            self._pending = None  # Every matching reply consumes the request, even if unclear.
            if self.clock() >= request.expires_at:
                return ConfirmationResult("expired")
            if not isinstance(text, str):
                return ConfirmationResult("unclear")
            answer = normalize(text).rstrip(".! ")
            if answer in YES:
                return ConfirmationResult("approved")
            if answer in NO:
                return ConfirmationResult("declined")
            return ConfirmationResult("unclear")

    def cancel(self, request_id):
        with self._lock:
            if self._pending is not None and self._pending.id == request_id:
                self._pending = None
