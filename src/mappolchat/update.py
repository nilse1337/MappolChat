"""Keep the local copy up to date without the user having to run git."""

from __future__ import annotations

import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def self_update() -> bool:
    """Fast-forward the local checkout to the latest main. Returns True when
    new code was pulled. Never fails loudly: no git or no network just means
    we run the version we have."""
    if not (REPO_ROOT / ".git").exists():
        return False
    try:
        before = _git("rev-parse", "HEAD")
        _git("pull", "--ff-only", "--quiet", "origin", "main")
        after = _git("rev-parse", "HEAD")
    except (OSError, subprocess.SubprocessError):
        return False
    return before != after


def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(REPO_ROOT), *args],
        capture_output=True,
        text=True,
        timeout=20,
        check=True,
    )
    return result.stdout.strip()
