#!/usr/bin/env python3
"""Reject staged or outgoing added lines matching device-local deny terms."""

from __future__ import annotations

import os
import pathlib
import re
import subprocess
import sys
import urllib.parse


def deny_terms_path() -> pathlib.Path:
    return pathlib.Path.home() / ".config" / "autodriver" / "deny-terms.txt"


def terms() -> list[tuple[str, int]]:
    try:
        lines = deny_terms_path().read_text().splitlines()
    except FileNotFoundError:
        return []
    return [
        (line.strip(), line_number)
        for line_number, line in enumerate(lines, start=1)
        if line.strip() and not line.lstrip().startswith("#")
    ]



def git(root: str, *args: str, input_text: str | None = None) -> str:
    return subprocess.run(
        ["git", "-C", root, *args], input=input_text, capture_output=True, text=True, check=True
    ).stdout


def repository_root() -> str:
    return git(os.getcwd(), "rev-parse", "--show-toplevel").strip()


def safe_filename(filename: str, denied: list[tuple[str, int]]) -> str:
    for term, _ in sorted(denied, key=lambda entry: len(entry[0]), reverse=True):
        filename = re.sub(re.escape(term), "[redacted]", filename, flags=re.IGNORECASE)
    return filename


def added_lines(diff: str):
    filename = "<unknown>"
    line_number = None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            new_file = line[4:]
            filename = new_file[2:] if new_file.startswith("b/") else new_file
            line_number = None
        elif line.startswith("@@"):
            match = re.search(r"\+(\d+)(?:,(\d+))? @@", line)
            line_number = int(match.group(1)) if match else None
        elif line.startswith("+") and not line.startswith("+++"):
            if line_number is not None:
                yield filename, line_number, line[1:]
                line_number += 1
        elif line.startswith(" ") and line_number is not None:
            line_number += 1


def matching_term_lines(content: str, denied: list[tuple[str, int]]):
    folded = content.casefold()
    for term, line_number in denied:
        if term.casefold() in folded:
            yield line_number


def matching_additions(diff: str, denied: list[tuple[str, int]]):
    for filename, line_number, content in added_lines(diff):
        if next(matching_term_lines(content, denied), None) is not None:
            yield safe_filename(filename, denied), line_number


def staged_diff(root: str) -> str:
    return git(root, "diff", "--cached", "--no-ext-diff", "--no-color", "--unified=0", "--")


def tree_matches(root: str, denied: list[tuple[str, int]]):
    for filename in git(root, "ls-files", "-z").split("\0"):
        if not filename:
            continue
        path = pathlib.Path(root) / filename
        if path.is_symlink():
            lines = path.readlink().as_posix().splitlines()
            for line_number, content in enumerate(lines, start=1):
                for deny_line in matching_term_lines(content, denied):
                    yield safe_filename(filename, denied), line_number, deny_line
        elif path.is_file():
            with path.open(encoding="utf-8") as source:
                for line_number, content in enumerate(source, start=1):
                    for deny_line in matching_term_lines(content, denied):
                        yield safe_filename(filename, denied), line_number, deny_line


def repository_url_identity(url: str) -> tuple[str, str] | None:
    if "://" in url:
        parsed = urllib.parse.urlsplit(url)
        host, path = parsed.hostname, parsed.path
    else:
        match = re.fullmatch(r"(?:[^@/:]+@)?([^:/]+):(.+)", url)
        if not match:
            return None
        host, path = match.groups()
    if not host or not path.strip("/"):
        return None
    path = path.strip("/")
    if path.endswith(".git"):
        path = path[:-4]
    if host.casefold() == "github.com":
        path = path.casefold()
    return host.casefold(), path


def matching_remote_names(root: str, url: str) -> list[str]:
    identity = repository_url_identity(url)
    if identity is None:
        return []
    names = git(root, "remote").splitlines()
    matches = []
    for name in names:
        urls = git(root, "remote", "get-url", "--all", name).splitlines()
        urls.extend(git(root, "remote", "get-url", "--push", "--all", name).splitlines())
        if any(repository_url_identity(remote_url) == identity for remote_url in urls):
            matches.append(name)
    return matches


def outgoing_diffs(root: str, updates: str, remote_name: str):
    seen = set()
    for line in updates.splitlines():
        fields = line.split()
        if len(fields) != 4:
            continue
        _, local_sha, _, remote_sha = fields
        if not local_sha or set(local_sha) == {"0"}:
            continue
        rev_args = ["rev-list", local_sha]
        if remote_sha and set(remote_sha) != {"0"}:
            rev_args.append(f"^{remote_sha}")
        elif remote_name in git(root, "remote").splitlines():
            rev_args.extend(["--not", f"--remotes={remote_name}"])
        else:
            matching_remotes = matching_remote_names(root, remote_name)
            if matching_remotes:
                rev_args.extend(["--not", *(f"--remotes={name}" for name in matching_remotes)])
            else:
                rev_args.extend(["--not", "--remotes"])
        for commit in git(root, *rev_args).splitlines():
            if commit in seen:
                continue
            seen.add(commit)
            parents = git(root, "rev-list", "--parents", "-n", "1", commit).split()
            if len(parents) > 1:
                for parent in parents[1:]:
                    diff = git(
                        root,
                        "diff",
                        "--no-ext-diff",
                        "--no-color",
                        "--unified=0",
                        parent,
                        commit,
                        "--",
                    )
                    yield commit[:12], diff
            else:
                diff = git(
                    root,
                    "diff-tree",
                    "--root",
                    "--no-commit-id",
                    "-r",
                    "--no-ext-diff",
                    "--no-color",
                    "--unified=0",
                    commit,
                    "--",
                )
                yield commit[:12], diff


def main(mode: str, remote_name: str | None = None) -> int:
    """Modes: pre-commit (staged lines), pre-push (outgoing commits on stdin), tree (every tracked line)."""
    try:
        denied = terms()
        if not denied:
            return 0
        root = repository_root()
        if mode == "tree":
            blocked = False
            for filename, line, deny_line in tree_matches(root, denied):
                print(
                    f"private-data check: blocked tracked line at {filename}:{line} "
                    f"(deny-list line {deny_line})",
                    file=sys.stderr,
                )
                blocked = True
            return int(blocked)
        if mode == "pre-commit":
            findings = ((None, filename, line) for filename, line in matching_additions(staged_diff(root), denied))
        elif mode == "pre-push":
            if not remote_name:
                print("private-data hook: could not complete pre-push check", file=sys.stderr)
                return 2
            findings = (
                (commit, filename, line)
                for commit, diff in outgoing_diffs(root, sys.stdin.read(), remote_name)
                for filename, line in matching_additions(diff, denied)
            )
        else:
            print("private-data hook: unknown mode", file=sys.stderr)
            return 2
        blocked = False
        for commit, filename, line in findings:
            prefix = f"{commit}: " if commit else ""
            print(f"private-data hook: blocked added line at {prefix}{filename}:{line}", file=sys.stderr)
            blocked = True
        return 1 if blocked else 0
    except (OSError, UnicodeError, subprocess.CalledProcessError):
        # Never print command output: it may contain local deny terms.
        print(f"private-data hook: could not complete {mode} check", file=sys.stderr)
        return 2



if __name__ == "__main__":
    raise SystemExit(
        main(
            sys.argv[1] if len(sys.argv) > 1 else "",
            sys.argv[2] if len(sys.argv) > 2 else None,
        )
    )
