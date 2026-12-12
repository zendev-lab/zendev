"""Git context shared by commit creation and the commit-msg hook."""

from __future__ import annotations

import subprocess
from pathlib import Path


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=False)


def comment_char() -> str:
    value = _git("config", "--get", "core.commentChar").stdout.strip()
    return value if len(value) == 1 else "#"


def is_initial_commit(message_file: Path | None = None) -> bool:
    """An unborn HEAD names a local branch whose ref does not exist yet."""
    head = _git("symbolic-ref", "--quiet", "HEAD")
    branch = head.stdout.removesuffix("\n")
    if head.returncode or not branch.startswith("refs/heads/"):
        return False
    if _git("show-ref", "--verify", "--quiet", branch).returncode != 1:
        return False
    if message_file is None:
        return True
    target = _git("rev-parse", "--git-path", "COMMIT_EDITMSG")
    return target.returncode == 0 and message_file.resolve() == Path(target.stdout.rstrip("\n")).resolve()
