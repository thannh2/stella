"""Per-turn application capabilities. Model output cannot approve a launch."""
from copy import deepcopy
import json
from .app_catalog import AppCatalog, CatalogError, normalize
from .app_launcher import LaunchError, open_app, resolve_app
from .task_manager import TaskDenied

APP_TOOLS = [
    {"type": "function", "function": {
        "name": "find_apps", "description": "Find Windows Start Menu apps by name. This does not open anything.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string", "description": "App name to search, e.g. Spotify"}},
            "required": ["query"], "additionalProperties": False}}},
    {"type": "function", "function": {
        "name": "open_app", "description": "Request opening one unambiguous app found in this turn. A human confirmation is required.",
        "parameters": {"type": "object", "properties": {
            "app_id": {"type": "string", "description": "Opaque app_... ID returned by find_apps"}},
            "required": ["app_id"], "additionalProperties": False}}},
]


class AppToolSession:
    def __init__(self, confirm, selected_name=None, task_manager=None, task_id=None):
        self.confirm = confirm
        self.task_manager, self.task_id = task_manager, task_id
        self.selected_name = selected_name
        self.catalog = None
        self.allowed = {}
        self.matches = None
        self.attempted = False
        self.opened = None
        self.declined = None
        self.last_error = ""
        self.used = False

    def available_tools(self):
        """Expose only capabilities valid at the start of this model request."""
        if self.attempted:
            return []
        tools = deepcopy(APP_TOOLS[:1])
        if self.allowed:
            opening = deepcopy(APP_TOOLS[1])
            opening["function"]["parameters"]["properties"]["app_id"]["enum"] = list(self.allowed)
            tools.append(opening)
        return tools

    def dispatch(self, name, arguments):
        self.used = True
        try:
            if not isinstance(arguments, str) or len(arguments) > 4096:
                raise ValueError("Tool arguments must be a short JSON object")
            args = json.loads(arguments)
            if not isinstance(args, dict):
                raise ValueError("Tool arguments must be an object")
            if self.task_manager is None or self.task_id is None:
                raise TaskDenied("Thi\u1ebfu t\u00e1c v\u1ee5 \u0111\u01b0\u1ee3c c\u1ea5p quy\u1ec1n; ch\u01b0a th\u1ef1c hi\u1ec7n thao t\u00e1c.")
            self.task_manager.check(self.task_id)
            if name == "find_apps":
                if set(args) != {"query"} or not isinstance(args["query"], str) or not 1 <= len(args["query"].strip()) <= 120:
                    raise ValueError("find_apps requires a query of 1–120 characters")
                self.allowed.clear()
                self.task_manager.consume(self.task_id, "find_apps")
                if self.catalog is None:
                    self.catalog = AppCatalog.discover()
                self.allowed.clear()
                self.matches = self.catalog.find_apps(args["query"], limit=5)
                if self.selected_name:
                    # A name selected by the user is a constraint, not stale launch authority.
                    self.matches = [app for app in self.matches
                                    if normalize(app.name) == normalize(self.selected_name)]
                self.last_error = ""
                if len(self.matches) == 1:
                    self.allowed[self.matches[0].id] = self.matches[0]
                return {"status": "found", "matches": [{"app_id": a.id, "name": a.name} for a in self.matches],
                        "ambiguous": len(self.matches) > 1}
            if name != "open_app":
                raise ValueError("Unknown tool; only find_apps and open_app are supported")
            if set(args) != {"app_id"} or not isinstance(args["app_id"], str):
                raise ValueError("open_app requires only an app_id")
            if self.attempted:
                raise ValueError("Only one opening attempt is permitted per user turn")
            if args["app_id"] not in self.allowed:
                raise ValueError("Find one unambiguous matching app in this turn before opening")
            if self.task_manager.restrict_displays and not self.task_manager.check(self.task_id).main_allowed:
                raise TaskDenied("App này chưa có công cụ bảo đảm màn phụ; chưa mở. Dùng /main <yêu cầu> nếu cho phép ảnh hưởng màn chính trong lượt này.")
            self.attempted = True
            app = resolve_app(args["app_id"])
            self.task_manager.awaiting_confirmation(self.task_id, app.id)
            if self.confirm(app) is not True:
                self.task_manager.finish(self.task_id, "cancelled")
                self.declined = app.name
                return {"status": "cancelled", "name": app.name}
            self.task_manager.approve(self.task_id, app.id)
            self.task_manager.consume(self.task_id, "open_app", app.id)
            result = open_app(app.id, before_launch=lambda: self.task_manager.check(self.task_id))
            self.task_manager.finish(self.task_id)
            self.opened = result.name
            return {"status": result.status, "name": result.name, "app_id": result.id,
                    "window_verified": False}
        except (ValueError, CatalogError, LaunchError) as exc:
            self.last_error = str(exc)
            if self.attempted and self.task_manager is not None:
                self.task_manager.finish(self.task_id, "failed")
        except Exception as exc:
            self.last_error = "Tool failed: " + type(exc).__name__
            if self.task_manager is not None:
                self.task_manager.finish(self.task_id, "failed")
        return {"status": "error", "error": self.last_error}

    def factual_reply(self):
        if self.opened:
            return "Đã gửi yêu cầu mở " + self.opened + ". Chưa tự kiểm tra cửa sổ ứng dụng."
        if self.declined:
            return "Đã hủy mở " + self.declined + " theo lựa chọn của bạn."
        if self.last_error:
            return "Chưa mở ứng dụng. " + self.last_error
        if self.matches is not None:
            if not self.matches:
                return "Chưa tìm thấy ứng dụng phù hợp trong danh mục Start Menu; chưa mở ứng dụng."
            if len(self.matches) > 1:
                return "Tìm thấy: " + ", ".join(a.name for a in self.matches) + ". Bạn muốn mở ứng dụng nào?"
            return "Tìm thấy " + self.matches[0].name + ". Chưa thực hiện yêu cầu mở."
        return "Chưa mở ứng dụng."
