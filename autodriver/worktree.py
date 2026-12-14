"""One git worktree per branch, beside the repository, so parallel Goal Loops never share a checkout."""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import pathlib
import re
import subprocess


class WorktreeError(RuntimeError):
    """git refused, the repository is not a checkout, or another dispatch holds the worktree."""


def _git(repo: pathlib.Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise WorktreeError(f"git {' '.join(args[:2])} failed: {result.stderr.strip() or result.returncode}")
    return result.stdout.strip()


def slug(branch: str) -> str:
    """A folder name for a branch: `feat/login-form` becomes `feat-login-form`."""
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", branch).strip("-.")
    if not name:
        raise WorktreeError(f"branch {branch!r} gives no usable folder name")
    return name


def main_checkout(repo: pathlib.Path) -> pathlib.Path:
    """The repository's main checkout, even when `repo` is one of its worktrees."""
    common = pathlib.Path(_git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    return common.parent


def path_for(repo: pathlib.Path, branch: str) -> pathlib.Path:
    main = main_checkout(repo)
    return main.parent / f"{main.name}-worktrees" / slug(branch)


def _base(repo: pathlib.Path) -> str:
    """Start new branches from the remote default branch when there is one, else from HEAD."""
    try:
        return _git(repo, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD")
    except WorktreeError:
        return "HEAD"


def ensure(repo: pathlib.Path, branch: str) -> pathlib.Path:
    """Return the worktree for `branch`, creating the branch and the worktree when missing."""
    path = path_for(repo, branch)
    if (path / ".git").exists():
        current = _git(path, "branch", "--show-current")
        if current != branch:
            raise WorktreeError(f"{path} is on {current or 'a detached HEAD'}, not {branch}")
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    has_branch = subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"],
                                capture_output=True).returncode == 0
    if has_branch:
        _git(repo, "worktree", "add", str(path), branch)
    else:
        _git(repo, "worktree", "add", "-b", branch, str(path), _base(repo))
    return path


@contextlib.contextmanager
def locked(path: pathlib.Path, lock_dir: pathlib.Path, task_id: str):
    """Hold one exclusive lock per worktree for the length of a dispatch."""
    lock_dir.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(str(path.resolve()).encode()).hexdigest()[:16]
    with (lock_dir / f"worktree-{key}.lock").open("a+", encoding="utf-8") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            lock.seek(0)
            holder = lock.read().strip() or "another dispatch"
            raise WorktreeError(f"{path} is busy: task {holder} is running there") from None
        lock.seek(0)
        lock.truncate()
        lock.write(task_id)
        lock.flush()
        try:
            yield
        finally:
            lock.seek(0)
            lock.truncate()
            fcntl.flock(lock, fcntl.LOCK_UN)
