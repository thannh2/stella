"""Read monitor identity and move only a caller-owned window, in physical pixels."""
import ctypes as C
from ctypes import wintypes as W
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import os


@dataclass(frozen=True)
class Display:
    id: str
    name: str
    primary: bool
    bounds: tuple
    work: tuple


@contextmanager
def physical_pixels():
    if os.name != "nt":
        raise OSError("Chỉ hỗ trợ Windows.")
    user = C.WinDLL("user32", use_last_error=True)
    user.SetThreadDpiAwarenessContext.argtypes = [C.c_void_p]
    user.SetThreadDpiAwarenessContext.restype = C.c_void_p
    previous = user.SetThreadDpiAwarenessContext(C.c_void_p(-4))
    if not previous:
        raise C.WinError(C.get_last_error())
    try:
        yield user
    finally:
        user.SetThreadDpiAwarenessContext(previous)


def list_displays():
    class Info(C.Structure):
        _fields_ = [("size", W.DWORD), ("monitor", W.RECT), ("work", W.RECT),
                    ("flags", W.DWORD), ("device", W.WCHAR * 32)]
    class Device(C.Structure):
        _fields_ = [("size", W.DWORD), ("name", W.WCHAR * 32), ("description", W.WCHAR * 128),
                    ("flags", W.DWORD), ("id", W.WCHAR * 128), ("key", W.WCHAR * 128)]
    result, errors = [], []
    with physical_pixels() as user:
        callback_type = C.WINFUNCTYPE(W.BOOL, W.HMONITOR, W.HDC, C.POINTER(W.RECT), W.LPARAM)
        user.GetMonitorInfoW.argtypes = [W.HMONITOR, C.POINTER(Info)]
        user.EnumDisplayDevicesW.argtypes = [W.LPCWSTR, W.DWORD, C.POINTER(Device), W.DWORD]
        user.EnumDisplayMonitors.argtypes = [W.HDC, C.POINTER(W.RECT), callback_type, W.LPARAM]
        def callback(handle, dc, rect, data):
            info, device = Info(), Device()
            info.size, device.size = C.sizeof(info), C.sizeof(device)
            if not user.GetMonitorInfoW(handle, C.byref(info)) or not user.EnumDisplayDevicesW(info.device, 0, C.byref(device), 1) or not device.id:
                errors.append("Không đọc được định danh màn hình.")
                return False
            identity = "monitor:" + hashlib.sha256(device.id.encode("utf-8")).hexdigest()[:24]
            coords = lambda r: (r.left, r.top, r.right, r.bottom)
            result.append(Display(identity, info.device, bool(info.flags & 1), coords(info.monitor), coords(info.work)))
            return True
        callback_ref = callback_type(callback)
        if not user.EnumDisplayMonitors(None, None, callback_ref, 0) or errors:
            raise OSError(errors[0] if errors else "Không liệt kê được màn hình.")
    if not result or len({d.id for d in result}) != len(result):
        raise OSError("Danh mục màn hình trống hoặc định danh trùng.")
    return sorted(result, key=lambda d: d.name)


def process_alive(pid):
    if os.name != "nt" or not isinstance(pid, int) or pid <= 0:
        return False
    kernel = C.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
    kernel.OpenProcess.restype = W.HANDLE
    kernel.GetExitCodeProcess.argtypes = [W.HANDLE, C.POINTER(W.DWORD)]
    kernel.CloseHandle.argtypes = [W.HANDLE]
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return False
    try:
        code = W.DWORD()
        return bool(kernel.GetExitCodeProcess(handle, C.byref(code))) and code.value == 259
    finally:
        kernel.CloseHandle(handle)


def window_for_pid(pid, title_token=None):
    windows = []
    with physical_pixels() as user:
        callback_type = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
        user.GetWindowThreadProcessId.argtypes = [W.HWND, C.POINTER(W.DWORD)]
        user.IsWindowVisible.argtypes = [W.HWND]
        user.EnumWindows.argtypes = [callback_type, W.LPARAM]
        def callback(hwnd, data):
            owner = W.DWORD()
            user.GetWindowThreadProcessId(hwnd, C.byref(owner))
            if owner.value == pid and user.IsWindowVisible(hwnd):
                name = C.create_unicode_buffer(128)
                user.GetClassNameW.argtypes = [W.HWND, W.LPWSTR, C.c_int]
                user.GetClassNameW(hwnd, name, 128)
                if name.value.startswith("Chrome_WidgetWin_"):
                    if title_token is not None:
                        title = C.create_unicode_buffer(512)
                        user.GetWindowTextW.argtypes = [W.HWND, W.LPWSTR, C.c_int]
                        user.GetWindowTextW(hwnd, title, 512)
                        if title_token not in title.value:
                            return True
                    windows.append(hwnd)
            return True
        ref = callback_type(callback)
        user.EnumWindows(ref, 0)
    if len(windows) > 1:
        raise OSError("Có nhiều cửa sổ Edge trong phiên Stella; chưa chọn tùy ý.")
    return windows[0] if windows else None


def place_window(hwnd, pid, display):
    with physical_pixels() as user:
        owner = W.DWORD()
        user.GetWindowThreadProcessId.argtypes = [W.HWND, C.POINTER(W.DWORD)]
        user.GetWindowThreadProcessId(hwnd, C.byref(owner))
        if owner.value != pid:
            raise OSError("Cửa sổ không còn thuộc phiên Edge của Stella.")
        user.ShowWindow.argtypes = [W.HWND, C.c_int]
        user.ShowWindow(hwnd, 4)  # restore without activating
        user.SetWindowPos.argtypes = [W.HWND, W.HWND, C.c_int, C.c_int, C.c_int, C.c_int, W.UINT]
        l, t, r, b = display.work
        if not user.SetWindowPos(hwnd, None, l, t, r-l, b-t, 0x0014):  # NOZORDER | NOACTIVATE
            raise C.WinError(C.get_last_error())


def window_on_display(hwnd, display):
    with physical_pixels() as user:
        rect = W.RECT()
        user.GetWindowRect.argtypes = [W.HWND, C.POINTER(W.RECT)]
        if not user.GetWindowRect(hwnd, C.byref(rect)):
            return False
        l, t, r, b = display.bounds
        # Window frame borders may extend a few pixels past the work area.
        return l-16 <= rect.left and t-16 <= rect.top and rect.right <= r+16 and rect.bottom <= b+16


def select_display(displays, selector, store):
    if selector is None:
        rows = store.list("config", "display.default")
        selector = rows[0]["value"] if rows else None
    if selector is None:
        raise ValueError("Chọn màn trước bằng /displays rồi /display <số>.")
    if selector in {"primary", "secondary"}:
        matches = [d for d in displays if d.primary == (selector == "primary")]
    elif str(selector).isdigit():
        number = int(selector)
        matches = displays[number-1:number] if 1 <= number <= len(displays) else []
    else:
        matches = [d for d in displays if d.id == selector]
    if len(matches) != 1:
        raise ValueError("Màn đã chọn không còn kết nối hoặc chưa rõ. Dùng /displays và /display <số>; chưa mở YouTube.")
    return matches[0]


def select_task_display(displays, selector, store):
    """A remembered primary display is not a per-request primary authorization."""
    if selector is not None:
        return select_display(displays, selector, store)
    rows = store.list("config", "display.default")
    if rows:
        selected = select_display(displays, None, store)
        if not selected.primary:
            return selected
    secondary = [d for d in displays if not d.primary]
    if len(secondary) == 1:
        return secondary[0]
    raise ValueError("Chưa xác định duy nhất màn phụ. Dùng /displays và /display <số màn phụ>; không tự dùng màn chính.")
