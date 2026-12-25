"""Fetch the trained face and voice weights from the GitHub release (about 126 MB).

usage: python scripts/download_models.py

A file is kept only if its SHA-256 matches the one recorded in configs/calibration.yaml, the exact files the
thresholds were fitted on. Trained on FakeAVCeleb: research and non-commercial use only.
Lip-sync is separate: scripts/setup_lipsync.py.
"""
import hashlib
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://github.com/PulkitTiwari87/Deep-Fake/releases/download/models-v1/"


def fingerprint(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def download(checkpoints: dict[str, str], folder: Path, fetch=urllib.request.urlretrieve) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name, want in checkpoints.items():
        dest = folder / name
        if dest.is_file() and fingerprint(dest) == want:
            print(name, "already there")
            continue
        part = folder / (name + ".part")
        print(name, "downloading")
        fetch(BASE + name, part)
        if fingerprint(part) != want:
            part.unlink()
            raise SystemExit(f"{name}: the download does not match configs/calibration.yaml, so it was not kept")
        part.replace(dest)


def main() -> None:
    cal = yaml.safe_load((ROOT / "configs" / "calibration.yaml").read_text(encoding="utf-8"))
    download(cal["checkpoints"], ROOT / "models")
    print("models ready in", ROOT / "models")


if __name__ == "__main__":
    main()
