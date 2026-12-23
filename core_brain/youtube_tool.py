"""Fixed YouTube homepage tool; isolated Edge profile, no arbitrary URLs or scripts."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
from urllib.parse import urlsplit
from uuid import uuid4

from .confirmation import ConfirmationManager
from .displays import list_displays, select_display, select_task_display, window_for_pid, place_window, window_on_display, process_alive

URL = "https://www.youtube.com/"
EXPRESSION = "JSON.stringify({url:location.href,title:document.title,ready:document.readyState,app:!!document.querySelector('ytd-app')})"


def verified_page(value):
    if not isinstance(value, dict):
        return False
    url = urlsplit(value.get("url", ""))
    return (url.scheme == "https" and url.hostname in {"www.youtube.com", "youtube.com"}
            and url.path in {"", "/"} and value.get("ready") == "complete"
            and value.get("app") is True and "youtube" in value.get("title", "").casefold())


class CDP:
    def __init__(self, url):
        parsed = urlsplit(url)
        if parsed.scheme != "ws" or parsed.hostname not in {"127.0.0.1", "localhost"} or not parsed.path.startswith(("/devtools/page/", "/devtools/browser/")):
            raise ValueError("Invalid local page endpoint")
        from websockets.sync.client import connect
        self.socket = connect(url, proxy=None, open_timeout=3, close_timeout=1, max_size=1024*1024)
        self.counter = 0
        self.browser = parsed.path.startswith("/devtools/browser/")

    def call(self, method, params=None):
        allowed = {"SystemInfo.getProcessInfo"} if self.browser else {"Page.navigate", "Runtime.evaluate", "Page.bringToFront"}
        if method not in allowed:
            raise ValueError("Unsupported browser command")
        self.counter += 1
        self.socket.send(json.dumps({"id": self.counter, "method": method, "params": params or {}}))
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            reply = json.loads(self.socket.recv(timeout=max(.01, deadline-time.monotonic())))
            if reply.get("id") == self.counter:
                if "error" in reply:
                    raise OSError("Edge từ chối lệnh DevTools.")
                return reply.get("result", {})
        raise TimeoutError("DevTools timeout")

    def close(self):
        self.socket.close()


class EdgeYouTube:
    def __init__(self, runtime):
        self.runtime = Path(runtime)
        self.process = self.profile = self.endpoint = None
        self.browser_pid = None
        self.target_id = None

    def _connect(self, guard, display=None):
        import httpx
        if self.process is None or (self.process.poll() is not None and not process_alive(self.browser_pid)):
            candidates = [Path(os.environ.get(name, "")) / "Microsoft/Edge/Application/msedge.exe"
                          for name in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")
                          if os.environ.get(name)]
            exe = next((p for p in candidates if p.is_file()), None)
            if exe is None:
                raise OSError("Chưa tìm thấy Microsoft Edge.")
            self.runtime.mkdir(parents=True, exist_ok=True)
            self.profile = Path(tempfile.mkdtemp(prefix="youtube-", dir=self.runtime))
            guard()
            placement = []
            if display is not None:
                l, t, r, b = display.work
                placement = [f"--window-position={l},{t}", f"--window-size={r-l},{b-t}"]
            self.process = subprocess.Popen([str(exe), "--user-data-dir=" + str(self.profile),
                "--remote-debugging-address=127.0.0.1", "--remote-debugging-port=0", "--no-first-run",
                "--no-default-browser-check", "--disable-background-mode", "--disable-extensions", *placement, "--new-window", "about:blank"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.endpoint = None
            self.browser_pid = None
            self.target_id = None
        deadline = time.monotonic() + 15
        with httpx.Client(timeout=2, trust_env=False, follow_redirects=False) as client:
            while time.monotonic() < deadline:
                guard()
                active = self.profile / "DevToolsActivePort"
                try:
                    port = int(active.read_text(encoding="utf-8").splitlines()[0])
                    if not 1 <= port <= 65535:
                        raise ValueError("Invalid port")
                    response = client.get(f"http://127.0.0.1:{port}/json/list")
                    response.raise_for_status()
                    pages = [p for p in response.json() if p.get("type") == "page"]
                    if self.target_id is not None:
                        pages = [p for p in pages if p.get("id") == self.target_id]
                    elif len(pages) > 1:
                        pages = [p for p in pages if p.get("url") == "about:blank"]
                    if len(pages) != 1:
                        raise ValueError("Không xác định duy nhất tab Stella; chưa chọn tab khác.")
                    self.target_id = pages[0].get("id")
                    version = client.get(f"http://127.0.0.1:{port}/json/version")
                    version.raise_for_status()
                    browser = CDP(version.json()["webSocketDebuggerUrl"])
                    try:
                        processes = browser.call("SystemInfo.getProcessInfo").get("processInfo", [])
                        owners = [p["id"] for p in processes if p.get("type") == "browser"]
                        if len(owners) != 1 or isinstance(owners[0], bool) or not isinstance(owners[0], (int, float)) or owners[0] != int(owners[0]) or owners[0] <= 0:
                            raise ValueError("Không xác định được PID browser từ phiên DevTools riêng.")
                        self.browser_pid = int(owners[0])
                    finally:
                        browser.close()
                    return CDP(pages[0]["webSocketDebuggerUrl"])
                except (OSError, httpx.TransportError):
                    time.sleep(.2)
        raise TimeoutError("Chưa kết nối được Edge trong 15 giây.")

    def open(self, display, guard):
        cdp = self._connect(guard, display)
        try:
            guard()
            token = "Stella-" + uuid4().hex
            cdp.call("Runtime.evaluate", {"expression": "document.title=" + json.dumps(token)})
            guard()
            cdp.call("Page.bringToFront")
            deadline = time.monotonic() + 8
            hwnd = None
            while time.monotonic() < deadline and hwnd is None:
                guard()
                hwnd = window_for_pid(self.browser_pid, token)
                if hwnd is None:
                    time.sleep(.2)
            if hwnd is None:
                raise TimeoutError("Chưa xác định cửa sổ Edge của Stella.")
            guard()
            place_window(hwnd, self.browser_pid, display)
            guard()
            result = cdp.call("Page.navigate", {"url": URL})
            if result.get("errorText"):
                raise OSError("Điều hướng YouTube lỗi; kiểm tra mạng.")
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                guard()
                reply = cdp.call("Runtime.evaluate", {"expression": EXPRESSION, "returnByValue": True})
                value = reply.get("result", {}).get("value")
                if value and verified_page(json.loads(value)) and window_on_display(hwnd, display):
                    return "Đã xác minh trang chủ YouTube đã tải và cửa sổ nằm trên " + display.name + "."
                time.sleep(.5)
            raise TimeoutError("Chưa xác minh trang YouTube và vị trí cửa sổ trong thời hạn.")
        finally:
            cdp.close()


class YouTubeTool:
    def __init__(self, store, manager, runtime, input_fn=None, output=print, backend=None, displays=list_displays):
        self.store, self.manager = store, manager
        self.input_fn, self.output = input_fn or input, output
        self.backend = backend or EdgeYouTube(runtime)
        self.displays = displays

    def command(self, text):
        parts = text.split()
        if not parts or parts[0].casefold() not in {"/displays", "/display", "/youtube"}:
            return None
        if parts[0].casefold() == "/youtube" and len(parts) <= 2:
            return self.open(text, parts[1] if len(parts) == 2 else None)
        screens = self.displays()
        if parts[0].casefold() == "/displays" and len(parts) == 1:
            return "\n".join(f"{i}: {d.name} | {'chính' if d.primary else 'phụ'} | {d.bounds} | {d.id}"
                             for i, d in enumerate(screens, 1))
        if parts[0].casefold() == "/display" and len(parts) == 2 and parts[1].isdigit():
            target = select_display(screens, parts[1], self.store)
            if target.primary:
                return "Không đặt màn chính làm mặc định. Dùng /youtube primary cho riêng một lượt hoặc /main <yêu cầu>."
            self.store.put("config", "display.default", target.id)
            return "Đã lưu màn mặc định: " + target.name
        raise ValueError("Dùng /displays, /display <số> hoặc /youtube [số|primary|secondary].")

    def open(self, text, selector=None):
        try:
            if selector is None and self.manager.main_requested:
                selector = "primary"
            screen = select_task_display(self.displays(), selector, self.store)
        except (ValueError, OSError) as exc:
            return str(exc)
        task = self.manager.begin(text, kind="youtube")
        target = URL + "|" + screen.id
        confirmations = ConfirmationManager()
        request = confirmations.begin("open_youtube", target, screen.name)
        try:
            self.manager.awaiting_confirmation(task.id, target)
            answer = self.input_fn(f"Mở YouTube trong Edge riêng trên {screen.name} ({screen.id})? [đồng ý / hủy, 30 giây]: ")
            if not confirmations.submit(request.id, answer).approved:
                self.manager.finish(task.id, "cancelled")
                return "Đã hủy; chưa gửi yêu cầu mở YouTube."
            self.manager.approve(task.id, target)
            def guard():
                self.manager.check(task.id)
                if screen not in self.displays():
                    raise ValueError("Màn hình đã đổi hoặc ngắt kết nối; đã dừng.")
            guard()
            self.manager.consume(task.id, "open_youtube", target)
            result = self.backend.open(screen, guard)
            self.manager.finish(task.id)
            return result
        except (EOFError, KeyboardInterrupt):
            self.manager.finish(task.id, "cancelled")
            raise
        except Exception as exc:
            self.manager.finish(task.id, "failed")
            detail = (str(exc)[:240] if isinstance(exc, (ValueError, OSError)) else "") or type(exc).__name__
            return "Chưa xác minh hoàn thành YouTube (" + detail + "). Cửa sổ có thể đã mở; không tự thử lại."
        finally:
            confirmations.cancel(request.id)
