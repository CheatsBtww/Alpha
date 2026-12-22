"""The existing Windows desktop integrations, isolated from portable code."""

import ctypes
import os
import subprocess as sp

from .base import DesktopBackend, speak_process
from .. import voices

APP_NAMES = {
    "calculator": "calc.exe",
    "editor": "notepad.exe",
    "files": "explorer.exe",
    "settings": "ms-settings:",
}
KEYS = {
    "volume up": 175, "volume down": 174, "toggle mute": 173,
    "pause": 179, "resume": 179, "next track": 176, "previous track": 177,
}


class WindowsBackend(DesktopBackend):
    global_default = True
    default_ptt = "F5"
    font = "Segoe UI"

    def setup_gui(self):
        ctypes.windll.shcore.SetProcessDpiAwareness(1)

    def open_app(self, app):
        target = APP_NAMES[app]
        os.startfile(target)
        return "Opened    " + target

    def open_url(self, url, chrome):
        sp.Popen([chrome or "chrome.exe", url])
        return "Opened    " + url

    def close_window(self):
        from ..controls import close_windows_window

        return close_windows_window()

    def media_key(self, action):
        user = ctypes.windll.user32
        for _ in range(3 if action.startswith("volume") else 1):
            user.keybd_event(KEYS[action], 0, 0, 0)
            user.keybd_event(KEYS[action], 0, 2, 0)
        return "Sent    " + action

    def prepare_global_ptt(self, key):
        return None

    def global_ptt_held(self, key):
        return bool(ctypes.windll.user32.GetAsyncKeyState(0x6F + int(key[1:])) & 0x8000)

    def beep(self):
        ctypes.windll.user32.MessageBeep(0)

    def speak(self, speech, is_french, interrupt, quiet):
        if is_french:
            voices.speak(speech, interrupt, quiet)
            return
        speak_process(
            ["powershell.exe", "-NoProfile", "-Command",
             "Add-Type -AssemblyName System.Speech; $v=New-Object System.Speech.Synthesis.SpeechSynthesizer; $v.Rate=1; $v.Speak([Console]::In.ReadToEnd())"],
            speech.encode("ascii", "replace"), interrupt, quiet,
            creationflags=sp.CREATE_NO_WINDOW,
        )
