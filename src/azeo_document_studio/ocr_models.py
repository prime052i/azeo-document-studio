"""Provisioned, checksum-pinned tessdata_fast 4.1.0 language files."""
from hashlib import sha256
from importlib.util import find_spec
import os
from pathlib import Path
import sys

LANGUAGES = {"eng": "English", "fra": "French", "deu": "German"}
DIGESTS = {
    "eng": "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2",
    "fra": "ced037562e8c80c13122dece28dd477d399af80911a28791a66a63ac1e3445ca",
    "deu": "19d219bbb6672c869d20a9636c6816a81eb9a71796cb93ebe0cb1530e2cdb22d",
}
LICENSE_DIGEST = "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"


def verified(path: Path, digest: str) -> bool:
    try:
        if not path.is_file() or path.stat().st_size > 5 * 1024 * 1024:
            return False
        return sha256(path.read_bytes()).hexdigest() == digest
    except OSError:
        return False


def model_directory() -> Path | None:
    if getattr(sys, "frozen", False):
        return Path(__file__).parent / "tessdata"
    configured = os.environ.get("AZEO_OCR_MODELS")
    return Path(configured) if configured else None


def available_languages() -> list[str]:
    directory = model_directory()
    if directory is None or find_spec("tesserocr") is None:
        return []
    return [code for code, digest in DIGESTS.items()
            if verified(directory / (code + ".traineddata"), digest)]


def require_language(code: str) -> Path:
    directory = model_directory()
    if (directory is None or code not in DIGESTS or find_spec("tesserocr") is None
            or not verified(directory / (code + ".traineddata"), DIGESTS[code])):
        raise ValueError("The selected offline OCR language is unavailable")
    return directory
