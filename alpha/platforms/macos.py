"""Native macOS integration. No private media frameworks or broad process kills."""

import os
import re
from functools import lru_cache

from .base import DesktopBackend, run_checked, speak_process
from .. import voices

APP_IDS = {
    "calculator": "com.apple.calculator",
    "editor": "com.apple.TextEdit",
    "files": "com.apple.finder",
    "settings": "com.apple.systempreferences",
}
FUNCTION_KEYS = {
    "F1": 122, "F2": 120, "F3": 99, "F4": 118, "F5": 96, "F6": 97,
    "F7": 98, "F8": 100, "F9": 101, "F10": 109, "F11": 103, "F12": 111,
}
VOLUME_SCRIPTS = {
    "volume up": """set levelNow to (output volume of (get volume settings)) + 15
if levelNow > 100 then set levelNow to 100
set volume output volume levelNow""",
    "volume down": """set levelNow to (output volume of (get volume settings)) - 15
if levelNow < 0 then set levelNow to 0
set volume output volume levelNow""",
    "toggle mute": "set volume output muted (not (output muted of (get volume settings)))",
}

CLOSE_CHROME = """if application id "com.google.Chrome" is not running then return "No Chrome window found."
tell application id "com.google.Chrome"
    if (count of windows) is 0 then return "No Chrome window found."
    close front window
    return "Requested close of one Chrome window."
end tell"""

# Fixed Apple events only. Prefer the managed YouTube tab in the dispatcher.
MEDIA_APPS = ("com.apple.Music", "com.spotify.client")
MEDIA_ACTIONS = {
    "pause": "pause", "resume": "play", "next track": "next track",
    "previous track": "previous track",
}


def applescript(script):
    try:
        return run_checked(["/usr/bin/osascript", "-e", script])
    except RuntimeError as error:
        raise RuntimeError(
            f"{error}. Check System Settings > Privacy & Security > Automation."
        ) from error


def media_app_action(action):
    # Avoid launching apps or changing a different player when selection is ambiguous.
    running = []
    playing = []
    from AppKit import NSWorkspace

    running_ids = {app.bundleIdentifier() for app in NSWorkspace.sharedWorkspace().runningApplications()}
    for app in MEDIA_APPS:
        if app not in running_ids:
            continue
        state = applescript(
            f'if application id "{app}" is not running then return "not running"\n'
            f'tell application id "{app}" to return player state as text'
        ).lower()
        if state != "not running":
            running.append(app)
        if state == "playing":
            playing.append(app)
    candidates = playing or running
    if len(candidates) != 1:
        return "No single Music/Spotify player selected. Use Alpha's YouTube tab or select one player."
    target = candidates[0]
    command = MEDIA_ACTIONS[action]
    applescript(f'tell application id "{target}" to {command}')
    return f"Requested {action} in {'Music' if target == MEDIA_APPS[0] else 'Spotify'}."


@lru_cache(maxsize=2)
def select_voice(language):
    override = os.getenv("ALPHA_MAC_VOICE_" + language.upper())
    if override:
        return override
    available = run_checked(["/usr/bin/say", "-v", "?"])
    for line in available.splitlines():
        # Voice names can contain spaces; match the locale column, not the sample text.
        match = re.match(r"^(.+?)\s+([a-z]{2}_[A-Z]{2})\s+#", line)
        if match and match[2].startswith(language + "_"):
            return match[1].strip()
    raise RuntimeError(f"No {language} macOS voice installed. Choose one in Accessibility > Spoken Content.")


class MacOSBackend(DesktopBackend):
    microphone_help = "Allow the launching Terminal/Python app in System Settings > Privacy & Security > Microphone, then restart Alpha."

    def open_app(self, app):
        run_checked(["/usr/bin/open", "-b", APP_IDS[app]])
        return "Opened    " + app

    def open_url(self, url, chrome):
        # Respect an explicit executable override; otherwise use Launch Services.
        if os.getenv("ALPHA_CHROME") and chrome:
            import subprocess as sp

            sp.Popen([chrome] + ([] if url == "chrome://newtab/" else [url]))
        else:
            run_checked(["/usr/bin/open", "-b", "com.google.Chrome"] +
                        ([] if url == "chrome://newtab/" else [url]))
        return "Opened    " + url

    def close_window(self):
        return applescript(CLOSE_CHROME)

    def media_key(self, action):
        if action in VOLUME_SCRIPTS:
            applescript(VOLUME_SCRIPTS[action])
            return "Requested    " + action
        return media_app_action(action)

    def prepare_global_ptt(self, key):
        try:
            import Quartz

            if Quartz.CGPreflightListenEventAccess() or Quartz.CGRequestListenEventAccess():
                self.quartz = Quartz
                return None
        except (ImportError, AttributeError):
            pass
        self.quartz = None
        return ("Global push-to-talk unavailable. Grant Input Monitoring to the "
                "launching Terminal/Python app and restart, or use the window button.")

    def global_ptt_held(self, key):
        quartz = getattr(self, "quartz", None)
        if quartz is None:
            return False
        return bool(quartz.CGEventSourceKeyState(
            quartz.kCGEventSourceStateCombinedSessionState, FUNCTION_KEYS[key]
        ))

    def beep(self):
        # UI also displays an activation message; no permission needed for a sound.
        sound = "/System/Library/Sounds/Tink.aiff"
        if os.path.isfile(sound):
            import subprocess as sp

            sp.Popen(["/usr/bin/afplay", sound], stdout=sp.DEVNULL, stderr=sp.DEVNULL)

    def speak(self, speech, is_french, interrupt, quiet):
        if is_french and os.getenv("ALPHA_MAC_KOKORO") == "1":
            voices.speak(speech, interrupt, quiet)
            return
        language = "fr" if is_french else "en"
        speak_process(["/usr/bin/say", "-v", select_voice(language), "-f", "-"],
                      speech.encode("utf-8"), interrupt, quiet)

    def screenshot(self):
        try:
            import Quartz
        except ImportError as error:
            raise RuntimeError("Quartz unavailable. Run bash setup_mac.sh.") from error

        if not Quartz.CGPreflightScreenCaptureAccess():
            # Only invoked for the explicit screen command; no background capture.
            Quartz.CGRequestScreenCaptureAccess()
            raise RuntimeError("Allow Screen Recording in System Settings > Privacy & Security, restart Alpha and retry.")
        try:
            return super().screenshot()
        except Exception as error:
            raise RuntimeError("Screen capture failed. Check Screen Recording permission.") from error
