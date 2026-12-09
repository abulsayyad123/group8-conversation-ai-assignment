"""Identify the executable source used for an evaluation, with or without Git."""
import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def source_identity():
    files = [ROOT / "app.py"]
    for folder in ("refilldesk", "tests", "tools"):
        files.extend(path for path in (ROOT / folder).rglob("*")
                     if path.is_file() and "__pycache__" not in path.parts)
    digest = hashlib.sha256()
    for path in sorted(files):
        digest.update(path.relative_to(ROOT).as_posix().encode() + b"\0")
        digest.update(path.read_bytes() + b"\0")
    result = {"source_sha256": digest.hexdigest(), "source_files": len(files),
              "git_commit": None, "git_dirty": None}
    # Only identify this project's repository, never an unrelated parent checkout.
    if (ROOT / ".git").exists():
        try:
            def git(*args):
                return subprocess.check_output(["git", *args], cwd=ROOT,
                                               stderr=subprocess.DEVNULL, text=True).strip()
            result.update(git_commit=git("rev-parse", "HEAD"),
                          git_dirty=bool(git("status", "--porcelain")))
        except (OSError, subprocess.CalledProcessError):
            pass
    return result
