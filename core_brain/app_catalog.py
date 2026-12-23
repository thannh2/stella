"""Read-only Start Menu inventory. User queries never enter PowerShell commands."""
from dataclasses import dataclass
import hashlib
import json
import os
import subprocess
import unicodedata

DISCOVERY_SCRIPT = """
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$stellaApps = @(Get-StartApps | Select-Object Name, AppID)
ConvertTo-Json -InputObject $stellaApps -Compress
"""


class CatalogError(RuntimeError):
    pass


def normalize(text):
    text = unicodedata.normalize("NFKD", text.casefold().replace("đ", "d"))
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).split())


@dataclass(frozen=True)
class AppEntry:
    id: str
    name: str
    windows_app_id: str


class AppCatalog:
    def __init__(self, records):
        if isinstance(records, dict):
            records = [records]
        if not isinstance(records, list):
            raise CatalogError("Danh mục Windows không đúng định dạng.")
        valid = [r for r in records if isinstance(r, dict)
                 and isinstance(r.get("Name"), str) and r["Name"].strip()
                 and isinstance(r.get("AppID"), str) and r["AppID"].strip()]
        self.apps = []
        seen = set()
        for row in sorted(valid, key=lambda r: (normalize(r["Name"]), r["AppID"])):
            windows_id = row["AppID"].strip()
            identity = windows_id.casefold()
            if identity in seen:
                continue
            seen.add(identity)
            app_id = "app_" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]
            self.apps.append(AppEntry(app_id, row["Name"].strip(), windows_id))

    @classmethod
    def discover(cls, runner=None):
        if os.name != "nt":
            raise CatalogError("Khám phá ứng dụng này chỉ hỗ trợ Windows.")
        runner = runner or subprocess.run
        try:
            result = runner(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", DISCOVERY_SCRIPT],
                shell=False, capture_output=True, encoding="utf-8", errors="strict",
                timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except (OSError, subprocess.TimeoutExpired, UnicodeError) as exc:
            raise CatalogError("Không đọc được danh mục Windows (" + type(exc).__name__ + ").") from exc
        if result.returncode != 0:
            raise CatalogError("Get-StartApps thất bại; mã thoát " + str(result.returncode) + ".")
        try:
            records = json.loads(result.stdout.lstrip("\ufeff").strip())
        except (ValueError, AttributeError) as exc:
            raise CatalogError("Windows không trả danh mục JSON hợp lệ.") from exc
        return cls(records)

    def find_apps(self, query, limit=10):
        if not isinstance(query, str) or not normalize(query):
            raise ValueError("Tên ứng dụng cần tìm không được trống.")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 20:
            raise ValueError("Số kết quả phải nằm trong khoảng 1–20.")
        needle = normalize(query)
        matches = [app for app in self.apps
                   if all(term in normalize(app.name) for term in needle.split())]
        return sorted(matches, key=lambda app: (
            normalize(app.name) != needle,
            not normalize(app.name).startswith(needle),
            normalize(app.name), app.id,
        ))[:limit]
