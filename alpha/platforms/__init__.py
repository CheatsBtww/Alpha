"""Platform selection; native APIs are loaded only when their backend is used."""

import sys


def get_backend(platform=None):
    platform = sys.platform if platform is None else platform
    if platform == "win32":
        from .windows import WindowsBackend

        return WindowsBackend()
    if platform == "darwin":
        from .macos import MacOSBackend

        return MacOSBackend()
    from .base import DesktopBackend

    return DesktopBackend()
