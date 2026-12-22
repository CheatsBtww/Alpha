from functools import lru_cache
import hashlib
from pathlib import Path
import sys
from urllib.request import urlretrieve
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(sys.prefix) / "voices"


def fetch(name):
    dest = ROOT / name
    if not dest.exists():
        tmp = dest.with_suffix(".part")
        urlretrieve(
            "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
            + name,
            tmp,
        )
        expected = {
            "kokoro-v1.0.int8.onnx": "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb",
            "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
        }
        with tmp.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != expected[name]:
                raise ValueError("Speech asset checksum mismatch")
        tmp.replace(dest)


if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(fetch, ["kokoro-v1.0.int8.onnx", "voices-v1.0.bin"]))


@lru_cache(maxsize=1)
def engine():
    import onnxruntime as ort
    from kokoro_onnx import Kokoro

    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 4
    model = ort.InferenceSession(
        str(ROOT / "kokoro-v1.0.int8.onnx"),
        sess_options=opts,
        providers=["CPUExecutionProvider"],
    )
    return Kokoro.from_session(model, str(ROOT / "voices-v1.0.bin"))


@lru_cache(maxsize=1)
def detector():
    from lingua import Language, LanguageDetectorBuilder

    return LanguageDetectorBuilder.from_languages(
        Language.FRENCH, Language.ENGLISH
    ).build()


def french(text):
    from lingua import Language

    return detector().detect_language_of(text) == Language.FRENCH


def speak(text, interrupt, quiet):
    import sounddevice as sd
    import re

    for line in re.split(r"(?<=[.!?])\s+", text):
        if interrupt.is_set() or quiet.is_set():
            return
        if not line.strip():
            continue
        audio, rate = engine().create(line, "ff_siwis", lang="fr-fr")
        with sd.OutputStream(samplerate=rate, channels=1, dtype="float32") as stream:
            for pos in range(0, len(audio), 2048):
                if interrupt.is_set() or quiet.is_set():
                    stream.abort()
                    return
                stream.write(audio[pos : pos + 2048].astype("float32"))
