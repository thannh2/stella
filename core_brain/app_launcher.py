"""Launch only opaque IDs resolved against the current Windows app inventory."""
from dataclasses import dataclass
import os
from pathlib import Path
import re
import subprocess

from .app_catalog import AppCatalog


class LaunchError(RuntimeError):
    pass


@dataclass(frozen=True)
class LaunchResult:
    id: str
    name: str
    status: str = "launch_requested"


def resolve_app(app_id):
    if not isinstance(app_id, str) or re.fullmatch(r"app_[0-9a-f]{24}", app_id) is None:
        raise LaunchError("Cần ID app_... từ công cụ find_apps; không nhận tên app, đường dẫn hay lệnh.")
    catalog = AppCatalog.discover()
    matches = [app for app in catalog.apps if app.id == app_id]
    if len(matches) != 1:
        raise LaunchError("ID không còn khớp một ứng dụng duy nhất trong danh mục hiện tại. Hãy tìm lại.")
    return matches[0]


def open_app(app_id, *, before_launch=None):
    if os.name != "nt":
        raise LaunchError("Công cụ mở ứng dụng này chỉ hỗ trợ Windows.")
    app = resolve_app(app_id)
    native_id = app.windows_app_id
    if (not native_id or len(native_id) > 2048 or '"' in native_id
            or any(ord(char) < 32 for char in native_id)):
        raise LaunchError("Windows AppID có định dạng không được hỗ trợ; chưa mở ứng dụng.")
    explorer = str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "explorer.exe")
    if before_launch is not None:
        before_launch()
    try:
        subprocess.Popen([explorer, "shell:AppsFolder\\" + native_id], shell=False)
    except OSError as exc:
        raise LaunchError("Không gửi được yêu cầu mở ứng dụng (" + type(exc).__name__ + ").") from exc
    # Explorer can forward activation to another process. Its PID/exit is not proof of an app window.
    return LaunchResult(app.id, app.name)
