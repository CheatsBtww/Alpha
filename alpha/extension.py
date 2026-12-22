"""Install the pinned official Chromium build into the local virtual environment."""

import hashlib
import io
import sys
import zipfile
from pathlib import Path
from urllib.request import urlopen

VERSION = "2026.1218.1630"
DIGEST = "2d2e82a714af645f79a7701dc145f4a0bbf75f966df007bc3830b123f62b14c7"
URL = f"https://github.com/uBlockOrigin/uBOL-home/releases/download/{VERSION}/uBOLite_{VERSION}.chromium.zip"
EXTENSION = Path(sys.prefix) / "alpha-extensions" / VERSION


def install():
    if (EXTENSION / "manifest.json").is_file():
        return
    with urlopen(URL, timeout=60) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("uBlock Origin Lite checksum mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        archive.getinfo("manifest.json")
        archive.extractall(EXTENSION)


if __name__ == "__main__":
    install()
