"""Install EchoQuill from a checkout. Run with the Python used by the assistant."""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / ".agents/skills/echoquill"


def contents(folder):
    return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    default_home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    parser.add_argument("--skills-dir", type=Path, default=default_home / "skills")
    parser.add_argument("--text-only", action="store_true", help="Skip the optional speech engine")
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        parser.exit(1, "Python 3.10+ required.\n")
    dest = args.skills_dir.expanduser().resolve() / "echoquill"
    if dest.is_relative_to(SOURCE) and dest != SOURCE:
        parser.exit(1, "Choose a destination outside the source skill.\n")
    if dest.exists() and (not dest.is_dir() or contents(dest) != contents(SOURCE)):
        parser.exit(1, f"Existing installation differs. Back it up and move it aside first: {dest}\n")
    if not args.text_only:
        subprocess.run([sys.executable, "-m", "pip", "install", "faster-whisper==1.2.1", "av==15.1.0"], check=True)
        subprocess.run([sys.executable, "-c", "from faster_whisper import WhisperModel"], check=True)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "skill"
        shutil.copytree(SOURCE, stage, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        def run(script, *params):
            subprocess.run([sys.executable, "-X", "utf8", stage / "scripts" / script, *params], check=True)
        ledger = Path(tmp) / "sample.json"
        run("prepare.py", ROOT / "examples/课堂片段.txt", ledger)
        run("render.py", ledger, ROOT / "examples/study.draft.json", Path(tmp) / "result")
        if not dest.exists():
            stage.rename(dest)
    print(f"EchoQuill ready: {dest}\nPython: {sys.executable}")


if __name__ == "__main__":
    main()
