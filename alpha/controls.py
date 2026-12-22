import ctypes as c
from ctypes import wintypes as w
from pathlib import Path


def close_windows_window(exe="chrome.exe", only_pid=None):
    u, k = c.windll.user32, c.windll.kernel32
    k.OpenProcess.restype = w.HANDLE
    found = []

    @c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def visit(hwnd, _):
        if not u.IsWindowVisible(hwnd) or not u.GetWindowTextLengthW(hwnd):
            return True
        pid = w.DWORD()
        u.GetWindowThreadProcessId(hwnd, c.byref(pid))
        if only_pid and pid.value != only_pid:
            return True
        handle = k.OpenProcess(0x1000, False, pid)
        if handle:
            try:
                name = c.create_unicode_buffer(2048)
                size = w.DWORD(len(name))
                if (
                    k.QueryFullProcessImageNameW(
                        w.HANDLE(handle), 0, name, c.byref(size)
                    )
                    and Path(name.value).name.lower() == exe
                ):
                    found.append(hwnd)
            finally:
                k.CloseHandle(w.HANDLE(handle))
        return not found

    u.EnumWindows(visit, 0)
    if not found:
        return "No visible " + exe + " window found."
    if not u.PostMessageW(found[0], 16, 0, 0):
        return "Windows declined the close request."
    return "Requested close of one " + exe + " window."


def close_window():
    """Compatibility entry point, using the active desktop backend."""
    from .platforms import get_backend

    return get_backend().close_window()
