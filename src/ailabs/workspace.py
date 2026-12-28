"""The learner's own git repo: exercise files and the event log."""

from dataclasses import dataclass
from pathlib import Path

from ailabs.course import Exercise


class WorkspaceError(Exception):
    """Something the learner can fix. The message says what to do."""


@dataclass(frozen=True)
class Workspace:
    root: Path

    @classmethod
    def create(cls, root: Path) -> "Workspace":
        """Set up a workspace at root and make a first commit.

        Works on a missing or empty folder and on an existing git repo, where it only adds the
        files that are missing (progress.jsonl, .gitattributes, .gitignore; see Spec.md) and
        appends missing lines to the last two. Running it twice changes nothing. Raises
        WorkspaceError for a non-empty folder that is not a git repo.
        """
        raise NotImplementedError

    @classmethod
    def clone(cls, url: str, root: Path) -> "Workspace":
        """git clone, then create(). Handles an empty remote.

        Raises WorkspaceError with git's own message if cloning fails, and for a url that
        starts with "-".
        """
        raise NotImplementedError

    @classmethod
    def open(cls, root: Path) -> "Workspace":
        """An existing workspace. Raises WorkspaceError if root is not one."""
        raise NotImplementedError

    def exercise_dir(self, exercise: Exercise) -> Path:
        """Where this exercise's learner files live. May not exist yet."""
        return self.root / exercise.id

    def open_exercise(self, exercise: Exercise) -> Path:
        """Copy the starter in on first use, record an "open" event, return the folder.

        Never overwrites learner files. Also creates, if absent, answer.toml for review exercises
        and grades.toml for design exercises: commented templates that parse as TOML and do not
        pass the check. For design, the template lists every criterion id.
        """
        raise NotImplementedError

    def reset_exercise(self, exercise: Exercise) -> Path:
        """Restore the starter. The old files are first moved to <name>.old-<UTC timestamp>."""
        raise NotImplementedError

    def record(self, type: str, id: str, passed: bool | None = None) -> None:
        """Append one event to progress.jsonl, stamped with the current UTC time."""
        raise NotImplementedError

    def events(self) -> list[dict]:
        """All events, oldest first by "at". Skips lines that are not valid events."""
        raise NotImplementedError
