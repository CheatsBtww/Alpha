import os
from pathlib import Path
import shutil
import subprocess as sp
import sys

CHAT = os.getenv("ALPHA_CHAT_MODEL", "gpt-6-luna")
VISION = os.getenv("ALPHA_VISION_MODEL", "gpt-6.1-terra")
MODEL = os.getenv("ALPHA_WHISPER", "base")


def find_chrome(platform=None):
    platform = sys.platform if platform is None else platform
    if override := os.getenv("ALPHA_CHROME"):
        return override
    if platform == "darwin":
        candidates = [
            root / "Google Chrome.app/Contents/MacOS/Google Chrome"
            for root in (Path("/Applications"), Path.home() / "Applications")
        ]
    elif platform == "win32":
        candidates = [
            Path(os.environ.get(key, "C:/Program Files")) / "Google/Chrome/Application/chrome.exe"
            for key in ("ProgramFiles", "LOCALAPPDATA", "ProgramFiles(x86)")
        ]
    else:
        candidates = []
    return next((str(path) for path in candidates if path.is_file()),
                shutil.which("chrome.exe" if platform == "win32" else "google-chrome"))


def codex_executable(platform=None):
    platform = sys.platform if platform is None else platform
    override = os.getenv("ALPHA_CODEX")
    executable = override or ("codex.exe" if platform == "win32" else "codex")
    if found := shutil.which(executable):
        return found
    # Finder/Terminal may have different PATHs. Only try standard installation paths.
    if not override and platform == "darwin":
        for candidate in ("/opt/homebrew/bin/codex", "/usr/local/bin/codex"):
            if found := shutil.which(candidate):
                return found
    raise RuntimeError("Codex CLI not found. Install Codex, run codex login, or set ALPHA_CODEX.")


def process_options(platform=None):
    platform = sys.platform if platform is None else platform
    return {"creationflags": getattr(sp, "CREATE_NO_WINDOW", 0x08000000)} if platform == "win32" else {}


CHROME = find_chrome()
