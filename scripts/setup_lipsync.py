"""Fetch the pretrained lip-sync model (about 200 MB download in total).

Wav2Lip code and weights are for research / non-commercial use only. Neither is committed to this
repository. Weights source: https://huggingface.co/Nekochu/Wav2Lip (mirror of the authors' release).
"""
import pickletools
import subprocess
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO, WEIGHTS = ROOT / "third_party" / "Wav2Lip", ROOT / "models" / "lipsync_expert.pth"
URL = "https://huggingface.co/Nekochu/Wav2Lip/resolve/main/lipsync_expert.pth"
# everything a plain tensor checkpoint refers to; any other name could run code when loaded
SAFE_GLOBALS = {"collections OrderedDict", "torch._utils _rebuild_tensor_v2", "torch._utils _rebuild_parameter",
                "torch FloatStorage", "torch LongStorage"}


def check_old_format(path: Path) -> None:
    """Read a pre-1.6 torch file's pickles WITHOUT running them; stop unless they name only tensor types."""
    with open(path, "rb") as f:
        for _ in range(5):          # magic number, protocol, system info, the saved object, storage keys
            for op, arg, _pos in pickletools.genops(f):
                if (op.name in ("STACK_GLOBAL", "INST", "OBJ", "EXT1", "EXT2", "EXT4")
                        or (op.name == "GLOBAL" and arg not in SAFE_GLOBALS)):
                    raise SystemExit(f"{path.name}: refusing to load it, it refers to {arg or op.name}")


def to_current_format(path: Path) -> None:
    """Current torch opens old-format files only with its unsafe loader, so check one and re-save it once. The
    app then loads it with weights_only=True."""
    with open(path, "rb") as f:
        if f.read(4) == b"PK\x03\x04":          # already the current (zip) format
            return
    check_old_format(path)
    import torch
    state = torch.load(path, map_location="cpu", weights_only=False)      # only reached after the check above
    part = path.with_suffix(".tmp")
    torch.save(state, part)
    part.replace(path)


def main() -> None:
    if not REPO.is_dir():
        subprocess.run(["git", "clone", "-q", "--depth", "1", "https://github.com/Rudrabha/Wav2Lip.git", str(REPO)],
                       check=True)
    if not WEIGHTS.is_file():
        part = WEIGHTS.with_suffix(".part")
        urllib.request.urlretrieve(URL, part)
        part.rename(WEIGHTS)
    to_current_format(WEIGHTS)
    print("lip-sync ready:", REPO, WEIGHTS, f"{WEIGHTS.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
