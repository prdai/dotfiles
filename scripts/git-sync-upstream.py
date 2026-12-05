#!/usr/bin/env python3
"""Fast-forward local and origin main from upstream for repositories under a root."""

import argparse
import fcntl
import os
from pathlib import Path
import subprocess
import sys

GIT_TIMEOUT = 90
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__"}
ENV = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_SSH_COMMAND": "ssh -oBatchMode=yes -oConnectTimeout=15"}


def git(repo: Path, *args: str, check: bool = True) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args], env=ENV, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=GIT_TIMEOUT,
    )
    if check and result.returncode:
        raise RuntimeError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout.strip() if result.returncode == 0 else ""


def repositories(root: Path):
    seen: set[str] = set()
    for directory, dirs, files in os.walk(root):
        dirs[:] = [name for name in dirs if name not in SKIP_DIRS]
        if ".git" not in files and not (Path(directory) / ".git").is_dir():
            continue
        repo = Path(directory)
        common = git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")
        if common in seen:
            continue
        seen.add(common)
        yield repo


def main_worktree(repo: Path) -> Path | None:
    records = git(repo, "worktree", "list", "--porcelain", "-z").split("\0\0")
    for record in records:
        fields = record.split("\0")
        if "branch refs/heads/main" in fields:
            return Path(next(field[9:] for field in fields if field.startswith("worktree ")))
    return None


def sync(repo: Path, dry_run: bool) -> str:
    remotes = git(repo, "remote").splitlines()
    if "upstream" not in remotes or "origin" not in remotes:
        return ""
    if git(repo, "config", "--get", "syncUpstream.enabled", check=False) == "false":
        return "disabled"
    if dry_run:
        return "eligible (dry run; no fetch or updates)"
    git(repo, "fetch", "--no-tags", "upstream", "+refs/heads/main:refs/remotes/upstream/main")
    git(repo, "fetch", "--no-tags", "origin", "+refs/heads/main:refs/remotes/origin/main")
    target = git(repo, "rev-parse", "refs/remotes/upstream/main")
    for ref in ("refs/heads/main", "refs/remotes/origin/main"):
        tip = git(repo, "rev-parse", "--verify", ref)
        if tip == target:
            continue
        if git(repo, "merge-base", tip, target, check=False) != tip:
            return f"skipped: {ref} contains commits absent from upstream/main"
    worktree = main_worktree(repo)
    if worktree:
        if git(worktree, "status", "--porcelain", "--untracked-files=normal"):
            return "skipped: main worktree has uncommitted changes"
        for marker in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply", "sequencer", "BISECT_LOG"):
            path = Path(git(worktree, "rev-parse", "--path-format=absolute", "--git-path", marker))
            if path.exists():
                return f"skipped: main worktree has an active operation ({marker})"
        git(worktree, "-c", "core.hooksPath=/dev/null", "merge", "--ff-only", "--no-edit", target)
    else:
        # Fetch enforces fast-forward and refuses branches checked out in any worktree.
        git(repo, "fetch", "--no-tags", ".", f"{target}:refs/heads/main")
    git(repo, "-c", "push.followTags=false", "push", "origin", f"{target}:refs/heads/main")
    return "synced main"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path.home() / "Storage")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if not args.root.is_dir():
        parser.error(f"directory does not exist: {args.root}")
    lock_path = Path(os.environ.get("XDG_RUNTIME_DIR", Path.home() / ".cache")) / "git-sync-upstream.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("Another upstream sync is running; skipping.")
            return 0
        failures = 0
        for repo in repositories(args.root):
            try:
                message = sync(repo, args.dry_run)
                if message:
                    print(f"{repo}: {message}", flush=True)
            except (RuntimeError, subprocess.TimeoutExpired) as error:
                failures += 1
                print(f"{repo}: skipped/failed: {error}", file=sys.stderr, flush=True)
        return int(failures > 0)


if __name__ == "__main__":
    sys.exit(main())
