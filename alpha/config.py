import os
from pathlib import Path

CHAT = os.getenv("ALPHA_CHAT_MODEL", "gpt-6-luna")
VISION = os.getenv("ALPHA_VISION_MODEL", "gpt-6.1-terra")
MODEL = os.getenv("ALPHA_WHISPER", "base")
CHROME = os.getenv("ALPHA_CHROME") or next(
    (
        str(path)
        for key in ("ProgramFiles", "LOCALAPPDATA", "ProgramFiles(x86)")
        if (
            path := Path(os.environ.get(key, "C:/Program Files"))
            / "Google/Chrome/Application/chrome.exe"
        ).is_file()
    ),
    "chrome.exe",
)
