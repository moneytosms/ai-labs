"""Save the workspace with git. Never force-pushes and never discards learner work."""

import threading
from dataclasses import dataclass

from ailabs.workspace import Workspace


@dataclass(frozen=True)
class SyncResult:
    ok: bool
    message: str  # one plain sentence for the learner
    committed: bool = False
    pushed: bool = False


def commit(ws: Workspace, message: str) -> SyncResult:
    """Commit all changes. ok with committed=False when there is nothing to commit.

    Files that look like they hold an API key are left out: ok is False and the message names
    them, but the other files are still committed.
    """
    raise NotImplementedError


def pull(ws: Workspace) -> SyncResult:
    """Commit, then bring in work from other machines by merging.

    ok when there is no remote or the remote is empty. On conflict, abort the merge so the
    workspace is exactly as before, and return ok=False naming the conflicting files.
    """
    raise NotImplementedError


def push(ws: Workspace) -> SyncResult:
    """Commit, pull, push the current branch and set its upstream. ok when there is no remote."""
    raise NotImplementedError


def create_github_repo(ws: Workspace, name: str) -> SyncResult:
    """Create a private GitHub repo with the gh CLI, add it as origin and push.

    ok=False with instructions when gh is missing or not logged in, or origin already exists.
    """
    raise NotImplementedError


class Autosave:
    """Background thread that commits once files have been unchanged for one interval.

    All git operations in this module share one lock, so autosave never races a push.
    """

    def __init__(self, ws: Workspace, interval: float = 10.0) -> None:
        self.ws = ws
        self.interval = interval
        self._stop = threading.Event()

    def start(self) -> None:
        raise NotImplementedError

    def stop(self) -> SyncResult:
        """Stop the thread, then push(). Safe to call without start()."""
        raise NotImplementedError
