"""Bounded in-process authorization for user-requested terminal tasks."""
from dataclasses import dataclass, replace
import math
from threading import Lock
from time import monotonic
from uuid import uuid4


class TaskDenied(ValueError):
    pass


ACTIVE = frozenset({"planning", "running", "awaiting_confirmation"})
TERMINAL = frozenset({"completed", "waiting_input", "cancelled", "failed", "expired"})


@dataclass(frozen=True)
class ExecutionTask:
    id: str
    request: str
    source: str
    kind: str
    state: str
    expires_at: float
    allowed_actions: frozenset
    target_id: str = None
    approved: bool = False
    model_calls: int = 0
    searches: int = 0
    launches: int = 0
    main_allowed: bool = False


class TaskManager:
    """Only trusted adapters create tasks/approve; this is not an OS sandbox."""

    def __init__(self, timeout_seconds=120, clock=monotonic):
        if (isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float))
                or not math.isfinite(timeout_seconds) or timeout_seconds <= 0):
            raise ValueError("Task timeout must be finite and positive")
        self.timeout_seconds, self.clock = timeout_seconds, clock
        self._task = None
        self._lock = Lock()
        self.restrict_displays = False
        self.main_requested = False

    def _expire(self):
        if self._task and self._task.state in ACTIVE and self.clock() >= self._task.expires_at:
            self._task = replace(self._task, state="expired", approved=False)

    def _require(self, task_id):
        self._expire()
        if self._task is None or self._task.id != task_id or self._task.state not in ACTIVE:
            raise TaskDenied("Tác vụ không còn hiệu lực; chưa thực hiện thao tác.")
        return self._task

    @property
    def current(self):
        with self._lock:
            self._expire()
            return self._task

    def begin(self, request, kind="apps", source="terminal"):
        if not isinstance(request, str) or not request.strip():
            raise ValueError("A task needs a user request")
        if source != "terminal" or kind not in {"apps", "local_notepad", "youtube", "managed_app"}:
            raise TaskDenied("Nguồn yêu cầu hoặc phạm vi chưa được hỗ trợ.")
        with self._lock:
            local = kind == "local_notepad"
            self._task = ExecutionTask(
                uuid4().hex, request.strip(), source, kind, "planning",
                self.clock() + self.timeout_seconds,
                frozenset({"open_notepad"} if local else {"open_youtube"} if kind == "youtube" else {"open_managed_app"} if kind == "managed_app" else {"model", "find_apps", "open_app"}),
                target_id="notepad.exe" if local else None, approved=local,
                main_allowed=self.main_requested is True)
            return self._task

    def check(self, task_id):
        with self._lock:
            return self._require(task_id)

    def awaiting_confirmation(self, task_id, target_id):
        if not isinstance(target_id, str) or not target_id:
            raise TaskDenied("Chưa xác định ứng dụng cần xác nhận.")
        with self._lock:
            task = self._require(task_id)
            if task.kind not in {"apps", "youtube", "managed_app"} or task.state == "awaiting_confirmation" or task.launches:
                raise TaskDenied("Tác vụ không cho phép đề nghị mở thêm.")
            self._task = replace(task, state="awaiting_confirmation",
                                 target_id=target_id, approved=False)

    def approve(self, task_id, target_id):
        with self._lock:
            task = self._require(task_id)
            if task.state != "awaiting_confirmation" or task.target_id != target_id:
                raise TaskDenied("Xác nhận không khớp thao tác đang chờ.")
            self._task = replace(task, state="running", approved=True)

    def consume(self, task_id, action, target_id=None):
        """Admission marks a step as started; stop cannot undo an already started step."""
        with self._lock:
            task = self._require(task_id)
            if action not in task.allowed_actions or task.state == "awaiting_confirmation":
                raise TaskDenied("Thao tác nằm ngoài quyền hoặc tác vụ đang chờ xác nhận.")
            if action in {"open_app", "open_notepad", "open_youtube", "open_managed_app"}:
                if self.restrict_displays and action in {"open_app", "open_notepad"} and not task.main_allowed:
                    raise TaskDenied("Chưa mở: app này chưa có công cụ bảo đảm màn phụ. Dùng /main <yêu cầu> nếu bạn cho phép tác vụ này ảnh hưởng màn chính.")
                if not task.approved or target_id != task.target_id or task.launches >= 1:
                    raise TaskDenied("Chưa được duyệt đúng ứng dụng hoặc đã hết lượt mở.")
                self._task = replace(task, state="running", approved=False, launches=task.launches+1)
            elif action == "model":
                if task.model_calls >= 1:
                    raise TaskDenied("Đã hết ngân sách một lần gọi AI của yêu cầu này.")
                self._task = replace(task, state="running", model_calls=task.model_calls+1)
            elif action == "find_apps":
                if task.searches >= 1:
                    raise TaskDenied("Đã hết ngân sách một lần tìm của yêu cầu này.")
                self._task = replace(task, state="running", searches=task.searches+1)

    def finish(self, task_id, state="completed"):
        if state not in TERMINAL:
            raise ValueError("Unknown terminal state")
        with self._lock:
            self._expire()
            if self._task and self._task.id == task_id and self._task.state in ACTIVE:
                self._task = replace(self._task, state=state, approved=False)

    def stop(self):
        with self._lock:
            self._expire()
            if self._task and self._task.state in ACTIVE:
                self._task = replace(self._task, state="cancelled", approved=False)
