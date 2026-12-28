"""Save the workspace with git. Never force-pushes and never discards learner work."""

import os
import re
import shutil
import threading
from dataclasses import dataclass, replace
from functools import wraps

from ailabs.config import load_settings
from ailabs.workspace import (
    Workspace,
    WorkspaceError,
    blocked,
    files_lock,
    git,
    identity_problem,
    run,
    said,
)

NETWORK_TIMEOUT_SECONDS = 60
MESSAGE = "chore: save work"
# Well-known key formats. Each needs a long random tail, so prose about keys does not match.
API_KEY = re.compile(
    rb"(?<![A-Za-z0-9_-])(?:"
    rb"sk-(?=[A-Za-z_-]*[0-9])[A-Za-z0-9_-]{20,}"  # OpenAI, Anthropic, OpenRouter
    rb"|AIza[0-9A-Za-z_-]{35}"  # Google
    rb"|gh[pousr]_[A-Za-z0-9]{36}"
    rb"|github_pat_[A-Za-z0-9_]{50}"
    rb"|gsk_[A-Za-z0-9]{40}"  # Groq
    rb"|hf_[A-Za-z0-9]{34}"  # Hugging Face
    rb"|AKIA[0-9A-Z]{16}"  # AWS
    rb"|xox[baprs]-[0-9]{6,}-[A-Za-z0-9-]{10,}"  # Slack
    rb")|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)

_lock = threading.RLock()


@dataclass(frozen=True)
class SyncResult:
    ok: bool
    message: str  # one plain sentence for the learner
    committed: bool = False
    pushed: bool = False


def _locked(operation):
    """Hold the git lock, and report problems as a result instead of raising."""

    @wraps(operation)
    def locked(*args):
        with _lock:
            try:
                return operation(*args)
            except (WorkspaceError, OSError) as e:
                return SyncResult(False, str(e))

    return locked


@_locked
def commit(ws: Workspace, message: str) -> SyncResult:
    """Commit all changes. ok with committed=False when there is nothing to commit.

    Files that look like they hold an API key are left out: ok is False and the message names
    them, but the other files are still committed.
    """
    result, _ = _commit(ws, message)
    return result


@_locked
def pull(ws: Workspace) -> SyncResult:
    """Commit, then bring in work from other machines by merging.

    ok when there is no remote or the remote is empty. On conflict, abort the merge so the
    workspace is exactly as before, and return ok=False naming the conflicting files.
    """
    result, held = _pull(ws)
    return _with_held(result, held)


@_locked
def push(ws: Workspace) -> SyncResult:
    """Commit, pull, push the current branch and set its upstream. ok when there is no remote."""
    result, held = _pull(ws)
    remote, branch, upstream = _target(ws)
    if not result.ok or not remote:
        return _with_held(result, held)
    if git(ws.root, "rev-parse", "-q", "--verify", "HEAD").returncode:
        return _with_held(replace(result, message="There is nothing to push yet."), held)
    refspec = f"refs/heads/{branch}:refs/heads/{upstream}"
    sent = git(ws.root, "push", "-q", "-u", remote, refspec, timeout=NETWORK_TIMEOUT_SECONDS)
    if sent.returncode:
        message = f"Your work is committed here, but pushing failed: {said(sent.stderr)}"
        return _with_held(replace(result, ok=False, message=message), held)
    return _with_held(replace(result, message=f"Pushed to {remote}.", pushed=True), held)


@_locked
def create_github_repo(ws: Workspace, name: str) -> SyncResult:
    """Create a private GitHub repo with the gh CLI, add it as origin and push.

    ok=False with instructions when gh is missing or not logged in, or origin already exists.
    """
    if name.startswith("-") or not name:
        return SyncResult(False, f"{name!r} is not a repo name.")
    if not shutil.which("gh"):
        return SyncResult(
            False, "Install the GitHub CLI from https://cli.github.com, then run `gh auth login`."
        )
    env = {**os.environ, "GH_PROMPT_DISABLED": "1"}
    if run(["gh", "auth", "status"], env, NETWORK_TIMEOUT_SECONDS).returncode:
        return SyncResult(False, "Log in to GitHub with `gh auth login`, then try again.")
    if "origin" in _remotes(ws):
        return SyncResult(
            False,
            "This workspace already has an origin remote: run `lab save` to push to it, "
            "or `git remote remove origin` in the workspace first.",
        )
    saved, held = _commit(ws, MESSAGE)
    if not saved.ok and not held:
        return saved
    command = ["gh", "repo", "create", name, "--private"]
    command += ["--source", str(ws.root), "--remote", "origin"]
    made = run(command, env, NETWORK_TIMEOUT_SECONDS)
    if made.returncode:
        return SyncResult(False, f"gh could not create the repo: {said(made.stderr)}")
    result = push(ws)
    if result.ok:
        result = replace(result, message=f"Created the private repo {name} and pushed to it.")
    return replace(result, committed=result.committed or saved.committed)


def _commit(ws: Workspace, message: str) -> tuple[SyncResult, list[str]]:
    """The result of commit(), and the files left out because they seem to hold a key."""
    if problem := blocked(ws.root):
        return SyncResult(False, problem), []
    added = git(ws.root, "add", "-A")
    if added.returncode:
        return SyncResult(False, f"Git could not read your files: {said(added.stderr)}"), []
    # Scan what is staged, not the files on disk, so what is checked is what gets committed.
    staged = git(
        ws.root, "diff", "--cached", "--name-only", "-z", "--no-renames", "--diff-filter=d"
    ).stdout
    held = [os.fsdecode(p) for p in staged.split(b"\0") if p and _has_key(ws, os.fsdecode(p))]
    if held:
        git(ws.root, "reset", "-q", "--", *held)
    committed = False
    if git(ws.root, "diff", "--cached", "--quiet").returncode:
        if problem := identity_problem(ws.root):
            return SyncResult(False, problem), []
        done = git(ws.root, "commit", "-q", "--no-gpg-sign", "-m", message)
        if done.returncode:
            why = said(done.stderr or done.stdout)
            return SyncResult(False, f"Git could not commit: {why}"), []
        committed = True
    text = "Saved your work." if committed else "Nothing new to save."
    result = SyncResult(True, text, committed=committed)
    return _with_held(result, held), held


def _has_key(ws: Workspace, path: str) -> bool:
    content = git(ws.root, "cat-file", "blob", f":{path}").stdout
    own = load_settings().api_key
    return bool(API_KEY.search(content)) or (len(own) >= 8 and os.fsencode(own) in content)


def _with_held(result: SyncResult, held: list[str]) -> SyncResult:
    if not held:
        return result
    note = f"Not committed because it looks like it holds an API key: {', '.join(held)}"
    message = note + "." if result.ok else f"{result.message.rstrip('.')}. {note}."
    return replace(result, ok=False, message=message)


def _remotes(ws: Workspace) -> list[str]:
    return git(ws.root, "remote").stdout.decode(errors="replace").split()


def _target(ws: Workspace) -> tuple[str, str, str]:
    """The remote to sync with ("" if none), the current branch, and its name on the remote."""
    branch = said(git(ws.root, "symbolic-ref", "--short", "-q", "HEAD").stdout)
    remotes = _remotes(ws)
    remote = said(git(ws.root, "config", f"branch.{branch}.remote").stdout)
    merge = said(git(ws.root, "config", f"branch.{branch}.merge").stdout)
    if remote not in remotes:
        remote = "origin" if "origin" in remotes else next(iter(remotes), "")
        merge = ""
    return remote, branch, merge.removeprefix("refs/heads/") or branch


def _pull(ws: Workspace) -> tuple[SyncResult, list[str]]:
    saved, held = _commit(ws, MESSAGE)
    if not saved.ok and not held:
        return saved, held
    saved = replace(saved, ok=True, message="Saved your work.")

    def failed(message: str) -> tuple[SyncResult, list[str]]:
        return replace(saved, ok=False, message=message), held

    remote, _, upstream = _target(ws)
    if not remote:
        return replace(saved, message="Saved here. There is no remote to sync with."), held
    fetched = git(ws.root, "fetch", "-q", "--prune", remote, timeout=NETWORK_TIMEOUT_SECONDS)
    if fetched.returncode:
        return failed(f"Your work is committed here, but {remote} failed: {said(fetched.stderr)}")
    theirs = f"refs/remotes/{remote}/{upstream}"
    if git(ws.root, "rev-parse", "-q", "--verify", theirs).returncode:
        return replace(saved, message=f"{remote} has nothing to bring in yet."), held

    with files_lock:
        # Explicit flags, so the learner's merge settings can't stash or refuse for us.
        # Unrelated histories: two machines that both started from an empty remote.
        merged = git(
            ws.root,
            "merge",
            "-q",
            "--ff",
            "--no-edit",
            "--no-gpg-sign",
            "--no-autostash",
            "--allow-unrelated-histories",
            theirs,
        )
        if merged.returncode:
            names = git(ws.root, "diff", "--name-only", "-z", "--diff-filter=U").stdout
            conflicts = [os.fsdecode(p) for p in names.split(b"\0") if p]
            if git(ws.root, "rev-parse", "-q", "--verify", "MERGE_HEAD").returncode == 0:
                git(ws.root, "merge", "--abort")
            if conflicts:
                return failed(
                    f"This machine and {remote} both changed {', '.join(conflicts)}, so nothing "
                    "was merged and your files are as they were: merge with git, then save again."
                )
            why = said(merged.stderr or merged.stdout)
            return failed(f"Nothing was merged and your files are as they were: {why}")
    return replace(saved, message=f"Up to date with {remote}."), held


class Autosave:
    """Background thread that commits once files have been unchanged for one interval.

    All git operations in this module share one lock, so autosave never races a push.
    """

    def __init__(self, ws: Workspace, interval: float = 10.0) -> None:
        self.ws = ws
        self.interval = interval
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread:
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._watch, daemon=True)
        self._thread.start()

    def stop(self) -> SyncResult:
        """Stop the thread, then push(). Safe to call without start()."""
        self._stop.set()
        if self._thread:
            self._thread.join()
            self._thread = None
        return push(self.ws)

    def _watch(self) -> None:
        before = None
        while not self._stop.wait(self.interval):
            try:
                now = self._changes()
                if now and now == before:
                    commit(self.ws, MESSAGE)
                before = now
            except (WorkspaceError, OSError):
                before = None  # try again next time; stop() reports what is wrong

    def _changes(self) -> list[tuple]:
        """Every uncommitted file with its size and time, to tell whether editing has paused."""
        with _lock:
            status = git(
                self.ws.root, "--no-optional-locks", "status", "--porcelain", "-z", "-uall"
            ).stdout
        changes = []
        for entry in status.split(b"\0"):
            if not entry:
                continue
            try:
                info = (self.ws.root / os.fsdecode(entry[3:])).lstat()
                changes.append((entry, info.st_size, info.st_mtime_ns))
            except OSError:
                changes.append((entry, None, None))
        return changes
