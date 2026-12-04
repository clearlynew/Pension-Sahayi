"""Download the offline Piper voices into voices/ (about 240 MB), so they do not have to live in git.

    python scripts/fetch_voices.py            # skips voices that are already there and correct

Each file is checked against a fixed SHA-256, so a changed or broken download fails loudly instead of being used.
The voices' licences (research and prototype use only) are described in voices/README.md.
"""
import hashlib
import os
import sys
import urllib.request
from pathlib import Path

# Pinned to one commit of the voices repository, so a voice that upstream later replaces (ml_IN-arjun was retrained on 30 Nov 2026) cannot
# break the build: the files below, and their checksums, always come from this exact revision.
REVISION = "03b8afc6a42ab34599a268d00c874e0024f4345c"
BASE = f"https://huggingface.co/rhasspy/piper-voices/resolve/{REVISION}"
VOICES = {  # file name -> (path in the Piper voices repository, SHA-256)
    "ml_IN-meera-medium.onnx": ("ml/ml_IN/meera/medium", "0c3e730f8294286694cac5d33f4c94d050ed8ea74c5fd6d0d492d38cb57b5102"),
    "ml_IN-arjun-medium.onnx": ("ml/ml_IN/arjun/medium", "e881130516a874306972a07dcf262e6900140430c5658131121744a80ef3f11b"),
    "en_US-amy-medium.onnx": ("en/en_US/amy/medium", "cf9ccdec59f05adee47173f6fb4d89e8b0c5f30c178748d2572fe4efd1d2724c"),
    "en_US-hfc_male-medium.onnx": ("en/en_US/hfc_male/medium", "d11e403a02bdf5a670c877b3dc56e0e1c8cece6fb30289586314dffdc0a78cb0"),
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    out = Path(os.environ.get("PS_VOICES_DIR", Path(__file__).resolve().parent.parent / "voices"))
    out.mkdir(parents=True, exist_ok=True)
    for name, (where, digest) in VOICES.items():
        target = out / name
        if target.exists() and sha256(target) == digest:
            print(f"ok       {name}")
            continue
        print(f"download {name}", flush=True)
        part = target.with_suffix(".part")
        urllib.request.urlretrieve(f"{BASE}/{where}/{name}", part)
        if sha256(part) != digest:
            part.unlink()
            print(f"checksum mismatch for {name}; the upstream file changed, so it was not used", file=sys.stderr)
            return 1
        part.replace(target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
