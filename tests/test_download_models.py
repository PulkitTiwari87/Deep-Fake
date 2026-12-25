"""The weights download keeps only files that match the hashes the calibration was fitted on."""
import hashlib
import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("download_models", "scripts/download_models.py")
script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(script)


def expected(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def test_downloads_what_is_missing_and_leaves_what_is_already_right(tmp_path):
    (tmp_path / "a.pt").write_bytes(b"already here")
    asked = []

    def fetch(url, dest):
        asked.append(url)
        Path(dest).write_bytes(b"new weights")

    script.download({"a.pt": expected(b"already here"), "b.pt": expected(b"new weights")}, tmp_path, fetch)
    assert asked == [script.BASE + "b.pt"] and (tmp_path / "b.pt").read_bytes() == b"new weights"


def test_a_file_that_does_not_match_is_not_kept(tmp_path):
    with pytest.raises(SystemExit, match="does not match"):
        script.download({"a.pt": expected(b"good")}, tmp_path, lambda url, dest: Path(dest).write_bytes(b"tampered"))
    assert list(tmp_path.iterdir()) == []
