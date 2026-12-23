"""Bounded installed YouTube/Spotify launch; exact window or process AppUserModelID."""
import ctypes as C
from ctypes import wintypes as W
import time
from uuid import UUID

from .app_catalog import AppCatalog, normalize
from .app_launcher import open_app
from .confirmation import ConfirmationManager
from .displays import physical_pixels, list_displays, select_task_display, place_window, window_on_display
from .youtube_tool import YouTubeTool


class GUID(C.Structure):
    _fields_ = [("bytes", C.c_ubyte * 16)]


class PropertyKey(C.Structure):
    _fields_ = [("guid", GUID), ("pid", W.DWORD)]


class VariantData(C.Union):
    _fields_ = [("pointer", C.c_void_p), ("storage", C.c_byte * 16)]


class PropVariant(C.Structure):
    _fields_ = [("vt", W.WORD), ("r1", W.WORD), ("r2", W.WORD), ("r3", W.WORD), ("data", VariantData)]


def guid(text):
    return GUID((C.c_ubyte * 16).from_buffer_copy(UUID(text).bytes_le))


def window_app_id(hwnd):
    shell = C.WinDLL("shell32", use_last_error=True)
    ole = C.WinDLL("ole32", use_last_error=True)
    iid = guid("886d8eeb-8cf2-4446-8d02-cdba1dbdcf99")
    key = PropertyKey(guid("9f4c2855-9f79-4b39-a8d0-e1d42de1d5f3"), 5)
    store = C.c_void_p()
    shell.SHGetPropertyStoreForWindow.argtypes = [W.HWND, C.POINTER(GUID), C.POINTER(C.c_void_p)]
    shell.SHGetPropertyStoreForWindow.restype = C.c_long
    if shell.SHGetPropertyStoreForWindow(hwnd, C.byref(iid), C.byref(store)) < 0:
        return None
    table = C.cast(store, C.POINTER(C.POINTER(C.c_void_p))).contents
    release = C.WINFUNCTYPE(W.ULONG, C.c_void_p)(table[2])
    get_value = C.WINFUNCTYPE(C.c_long, C.c_void_p, C.POINTER(PropertyKey), C.POINTER(PropVariant))(table[5])
    value = PropVariant()
    ole.PropVariantClear.argtypes = [C.POINTER(PropVariant)]
    try:
        if get_value(store, C.byref(key), C.byref(value)) >= 0 and value.vt == 31 and value.data.pointer:
            return C.wstring_at(value.data.pointer)
        return None
    finally:
        ole.PropVariantClear(C.byref(value))
        release(store)


def process_app_id(pid):
    """Read packaged process identity with query-only access; no executable-name guess."""
    kernel = C.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
    kernel.OpenProcess.restype = W.HANDLE
    kernel.CloseHandle.argtypes = [W.HANDLE]
    kernel.GetApplicationUserModelId.argtypes = [W.HANDLE, C.POINTER(W.UINT), W.LPWSTR]
    kernel.GetApplicationUserModelId.restype = C.c_long
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return None
    try:
        length = W.UINT(0)
        if kernel.GetApplicationUserModelId(handle, C.byref(length), None) != 122:
            return None
        if not 1 < length.value <= 1024:
            return None
        buffer = C.create_unicode_buffer(length.value)
        if kernel.GetApplicationUserModelId(handle, C.byref(length), buffer) != 0:
            return None
        return buffer.value or None
    finally:
        kernel.CloseHandle(handle)


def effective_app_id(hwnd, pid):
    # An explicit window identity takes priority, including a nonmatching one.
    return window_app_id(hwnd) or process_app_id(pid)


def find_app_windows(native_id):
    """Never choose by title or executable name; require an exact Windows AUMID."""
    matches = []
    ole = C.WinDLL("ole32", use_last_error=True)
    ole.CoInitializeEx.argtypes = [C.c_void_p, W.DWORD]
    ole.CoInitializeEx.restype = C.c_long
    initialized = ole.CoInitializeEx(None, 0) in (0, 1)
    try:
        with physical_pixels() as user:
            callback_type = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
            user.EnumWindows.argtypes = [callback_type, W.LPARAM]
            user.IsWindowVisible.argtypes = [W.HWND]
            user.GetWindowThreadProcessId.argtypes = [W.HWND, C.POINTER(W.DWORD)]
            def callback(hwnd, data):
                if user.IsWindowVisible(hwnd):
                    try:
                        pid = W.DWORD()
                        user.GetWindowThreadProcessId(hwnd, C.byref(pid))
                        identity = effective_app_id(hwnd, pid.value)
                        if identity and identity.casefold() == native_id.casefold():
                            matches.append((hwnd, pid.value))
                    except OSError:
                        pass
                return True
            ref = callback_type(callback)
            if not user.EnumWindows(ref, 0):
                raise OSError("Không đọc được cửa sổ ứng dụng.")
            user.GetForegroundWindow.restype = W.HWND
            foreground = user.GetForegroundWindow()
    finally:
        if initialized:
            ole.CoUninitialize()
    return matches, foreground


def app_window(native_id, previous=None):
    matches, foreground = find_app_windows(native_id)
    if previous is not None:
        new = [window for window in matches if window[0] not in previous]
        if len(new) == 1:
            return new[0]
    return choose_app_window(matches, foreground)


def choose_app_window(matches, foreground):
    if len(matches) > 1:
        active = [window for window in matches if window[0] == foreground]
        if len(active) == 1:
            return active[0]
        raise ValueError("Có nhiều cửa sổ app nhưng không xác định được cửa sổ đang kích hoạt.")
    return matches[0] if matches else None


class InstalledYouTubeTool(YouTubeTool):
    app_name = "YouTube"
    task_kind = "youtube"
    launch_action = "open_youtube"

    def __init__(self, store, manager, runtime=None, input_fn=None, output=print, displays=list_displays):
        self.store, self.manager = store, manager
        self.input_fn, self.output, self.displays = input_fn or input, output, displays
        self.confirm_request = None

    def open(self, text, selector=None, expected_app_id=None):
        try:
            if selector is None and self.manager.main_requested:
                selector = "primary"
            screen = select_task_display(self.displays(), selector, self.store)
            apps = [a for a in AppCatalog.discover().find_apps(self.app_name) if normalize(a.name) == normalize(self.app_name)]
            if len(apps) != 1:
                return f"Chưa tìm thấy duy nhất app {self.app_name} đã cài. Không tự mở bằng Edge riêng."
            app = apps[0]
            if expected_app_id is not None and app.id != expected_app_id:
                return "Danh tính ứng dụng đã thay đổi; chưa mở app. Hãy tìm lại ứng dụng."
        except (ValueError, OSError, RuntimeError) as exc:
            return str(exc)
        task = self.manager.begin(text, kind=self.task_kind)
        target = app.id + "|" + screen.id
        confirmations = ConfirmationManager()
        number = screen.name.rsplit("DISPLAY", 1)[-1]
        screen_label = "màn hình " + number if number.isascii() and number.isdigit() else screen.name
        spoken_target = "Mở " + app.name + " trên " + screen_label + ", " + ("màn chính" if screen.primary else "màn phụ")
        request = confirmations.begin(self.launch_action, target, spoken_target)
        launched = False
        try:
            self.manager.awaiting_confirmation(task.id, target)
            prompt = f"Mở app [{app.name}] | {app.id} trên {screen.name}? [đồng ý / hủy, 30 giây]: "
            if self.confirm_request is not None:
                result = self.confirm_request(confirmations, request, prompt)
            else:
                result = confirmations.submit(request.id, self.input_fn(prompt))
            if not result.approved:
                self.manager.finish(task.id, "cancelled")
                return f"Đã hủy; chưa mở app {self.app_name}."
            self.manager.approve(task.id, target)
            def guard():
                self.manager.check(task.id)
                if screen not in self.displays():
                    raise ValueError("Màn hình đã đổi hoặc mất kết nối.")
            guard()
            self.manager.consume(task.id, self.launch_action, target)
            previous = {hwnd for hwnd, pid in find_app_windows(app.windows_app_id)[0]}
            guard()
            open_app(app.id, before_launch=guard)
            launched = True
            deadline = time.monotonic() + 12
            while time.monotonic() < deadline:
                guard()
                try:
                    found = app_window(app.windows_app_id, previous=previous)
                except ValueError:
                    time.sleep(.4)
                    continue
                if found:
                    hwnd, pid = found
                    guard()
                    if app_window(app.windows_app_id, previous=previous) != found:
                        raise ValueError("Danh tính cửa sổ app đã thay đổi.")
                    place_window(hwnd, pid, screen)
                    if window_on_display(hwnd, screen):
                        self.manager.finish(task.id)
                        return f"Đã xác minh cửa sổ app {self.app_name} trên " + screen.name + ". Chưa kiểm tra nội dung trang hoặc phát nhạc."
                time.sleep(.4)
            raise TimeoutError("Chưa xác định được cửa sổ app theo AppUserModelID.")
        except (EOFError, KeyboardInterrupt):
            self.manager.finish(task.id, "cancelled")
            raise
        except Exception as exc:
            self.manager.finish(task.id, "failed")
            prefix = f"Đã gửi yêu cầu mở app {self.app_name}, nhưng chưa xác minh/chuyển được cửa sổ. " if launched else f"Chưa xác nhận mở app {self.app_name}. "
            return prefix + (str(exc)[:200] or type(exc).__name__) + " Không tự mở Edge riêng hoặc thử lại."
        finally:
            confirmations.cancel(request.id)

class InstalledSpotifyTool(InstalledYouTubeTool):
    app_name = "Spotify"
    task_kind = "managed_app"
    launch_action = "open_managed_app"
