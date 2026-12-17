"""Verify and import the exact binary-inclusive ANEIRA release patch locally.
No push, deploy, production credentials, or changes to other tools.
Run from the review branch with the downloaded patch outside the checkout.
"""
from pathlib import Path
import argparse
import gzip
import hashlib
import json
import subprocess
import tempfile

PATCH_SHA = "56166001eac923a59f70408ec181f5f3c46d6dab4417032f81bb0463216f75f9"
MAIN_BLOB = "c12764b45eec26008af1b09112e6da3d85d95197"
REQ_BLOB = "bd86a4361954b28f9722fcd72f80ec471cbc559c"
REVIEW_BRANCH = "aneira-betrayal-release-preflight"

def git(*args, capture=False, stdin=None):
    return subprocess.run(["git", *args], check=True, text=True,
                          capture_output=capture, stdin=stdin).stdout

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("patch", type=Path)
    parser.add_argument("--apply", action="store_true",
                        help="Apply only to the review checkout after preflight")
    args = parser.parse_args()
    patch = args.patch.resolve()
    if sha(patch) != PATCH_SHA:
        raise SystemExit("Patch checksum mismatch; no changes made")
    if git("branch", "--show-current", capture=True).strip() != REVIEW_BRANCH:
        raise SystemExit("Switch to the dedicated review branch first")
    if git("status", "--porcelain", capture=True).strip():
        raise SystemExit("Checkout must be clean; store downloaded patch outside it")
    if git("rev-parse", "HEAD:main.py", capture=True).strip() != MAIN_BLOB:
        raise SystemExit("main.py changed since inspection; rebase/review required")
    if git("rev-parse", "HEAD:requirements.txt", capture=True).strip() != REQ_BLOB:
        raise SystemExit("requirements.txt changed since inspection; re-review required")
    if Path("betrayal_recovery").exists():
        raise SystemExit("Target already exists; refuse overwrite")
    with tempfile.TemporaryFile() as f:
        with gzip.open(patch, "rb") as source:
            while chunk := source.read(1024 * 1024):
                f.write(chunk)
        f.seek(0)
        git("apply", "--check", "-", stdin=f)
        print("Binary-inclusive patch verified; source anchors match.")
        if args.apply:
            f.seek(0)
            git("apply", "-", stdin=f)
            print("Patch applied to review checkout only. Run regression and member tests before committing.")
    print("No Git push or Render deployment performed.")

if __name__ == "__main__":
    main()
