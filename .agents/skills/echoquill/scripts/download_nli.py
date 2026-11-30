"""Download the pinned multilingual NLI classifier into a user-selected directory."""
import argparse
import hashlib
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

REV = "8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c"
BASE = f"https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli/resolve/{REV}/"
FILES = {
    "config.json": "4e4430c95100d613df80fa01276f231931e1b535557cf62fbb3cc50323e50cca",
    "tokenizer.json": "3aca3ce69a0a35aeb144a52c4f1d41c4246b8785f8f398315cc8fb6b24057810",
    "onnx/model_quantized.onnx": "27c39e884c14b03cf46cfc5485971b6db70ff330220d93dfe729c63fde43af0e",
}


def checksum(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    root = parser.parse_args().directory
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as temp:
        for remote, expected in FILES.items():
            dest = root / Path(remote).name
            if dest.exists():
                if checksum(dest) != expected:
                    raise SystemExit(f"Checksum mismatch for existing {dest}. Choose an empty directory.")
                continue
            staged = Path(temp) / dest.name
            with urlopen(BASE + remote, timeout=120) as response, staged.open("wb") as out:
                shutil.copyfileobj(response, out)
            if checksum(staged) != expected:
                raise SystemExit(f"Download checksum mismatch: {remote}")
            staged.replace(dest)
    print(root.resolve())
