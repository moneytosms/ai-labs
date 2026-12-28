"""The learner's own git repo: exercise files and the event log."""

import json
import os
import shlex
import shutil
import signal
import subprocess
import tempfile
import threading
import tomllib
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from ailabs.course import Exercise

CLONE_TIMEOUT_SECONDS = 300
EVENT_TYPES = ("open", "check", "quiz")
SETUP_LINES = {
    "progress.jsonl": [],
    ".gitattributes": ["progress.jsonl merge=union"],
    ".gitignore": [".env", "__pycache__"],
}
REVIEW_TEMPLATE = """\
# One [[finding]] block for each problem. Copy this, remove the "# " and fill it in.
# [[finding]]
# file = "name.py"
# line = 1
# why = "What goes wrong, and when."
"""

# Held while learner files change under us: our own writes here, and merges in sync.py.
files_lock = threading.RLock()


class WorkspaceError(Exception):
    """Something the learner can fix. The message says what to do."""


def git(
    root: Path | None, *args: str, timeout: float | None = None
) -> subprocess.CompletedProcess[bytes]:
    """Run git in root without ever prompting. Pass a timeout for commands that use the network.

    Does not raise on a failed command; raises WorkspaceError if git is missing or times out.
    """
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")
    }
    # An empty GIT_ASKPASS also stops git from opening a graphical password prompt.
    env |= {"GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "", "SSH_ASKPASS_REQUIRE": "never"}
    env["GCM_INTERACTIVE"] = "never"
    if timeout is not None:
        ssh = env.get("GIT_SSH_COMMAND") or said(git(root, "config", "core.sshCommand").stdout)
        ssh = ssh or shlex.quote(env.get("GIT_SSH") or "ssh")
        env["GIT_SSH_COMMAND"] = f"{ssh} -o BatchMode=yes"
    where = ["-C", str(root)] if root else []
    # useConfigOnly: never invent an identity out of the user and machine names.
    command = ["git", *where, "--literal-pathspecs", "-c", "user.useConfigOnly=true", *args]
    return run(command, env, timeout)


def run(
    command: list[str], env: dict[str, str], timeout: float | None
) -> subprocess.CompletedProcess[bytes]:
    try:
        process = subprocess.Popen(
            command,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,  # no terminal to prompt on, and one group to stop
        )
    except FileNotFoundError as e:
        raise WorkspaceError(f"{command[0]} is not installed. Install it and try again.") from e
    try:
        out, err = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired as e:
        os.killpg(process.pid, signal.SIGTERM)  # lets git remove its lock files
        try:
            process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.communicate()
        raise WorkspaceError(
            f"{command[0]} got no answer in {timeout:g}s. Check your connection and try again."
        ) from e
    return subprocess.CompletedProcess(command, process.returncode, out, err)


def said(output: bytes) -> str:
    """Command output as one line."""
    return " ".join(output.decode(errors="replace").split())


def blocked(root: Path) -> str:
    """Why committing here would be unsafe, or "" if it is safe."""
    if git(root, "symbolic-ref", "-q", "HEAD").returncode:
        return (
            "The workspace is not on a branch, so nothing was committed: "
            "run `git switch -c my-work` in it, or switch back to your branch."
        )
    git_dir = _git_dir(root)
    heads = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD")
    if any((git_dir / h).exists() for h in heads) or git(root, "ls-files", "-u").stdout:
        return (
            "A merge or cherry-pick is unfinished in the workspace, so nothing was committed: "
            "finish or abort it with git first."
        )
    return ""


def identity_problem(root: Path) -> str:
    """What to do if git has no name and email to commit with, or ""."""
    if any(git(root, "var", f"GIT_{who}_IDENT").returncode for who in ("AUTHOR", "COMMITTER")):
        return (
            'Git does not know who you are: run `git config --global user.name "Your Name"` '
            "and `git config --global user.email you@example.com`, then try again."
        )
    return ""


def _git_dir(root: Path) -> Path:
    found = git(root, "rev-parse", "--absolute-git-dir")
    if found.returncode:
        raise WorkspaceError(f"{root} is not a usable git repo: {said(found.stderr)}")
    return Path(os.fsdecode(found.stdout.rstrip(b"\n")))


def _missing(file: Path, lines: list[str]) -> list[str]:
    have = {line.strip() for line in file.read_bytes().splitlines()}
    return [line for line in lines if line.encode() not in have]


def _append(file: Path, lines: list[str]) -> None:
    """Add lines at the end, starting on a fresh line, in a single write."""
    with file.open("a+b") as f:
        start = b""
        if f.tell():
            f.seek(-1, os.SEEK_END)
            start = b"" if f.read(1) == b"\n" else b"\n"
        f.write(start + "".join(f"{line}\n" for line in lines).encode())


def _event(line: str) -> tuple[datetime, dict] | None:
    try:
        event = json.loads(line)
        at = datetime.fromisoformat(event["at"])
        valid = at.tzinfo is not None and event["type"] in EVENT_TYPES
        valid = valid and isinstance(event["id"], str)
        valid = valid and (event["type"] == "open" or isinstance(event["passed"], bool))
    except (ValueError, KeyError, TypeError):
        return None
    return (at, event) if valid else None


def _place(fresh: Path, folder: Path) -> None:
    fresh.rename(folder)
    fresh.parent.rmdir()


def _add_template(exercise: Exercise, folder: Path) -> None:
    if exercise.kind == "review":
        name, text = "answer.toml", REVIEW_TEMPLATE
    elif exercise.kind == "design":
        rubric = tomllib.loads((exercise.path / "rubric.toml").read_text())
        ids = "".join(f'# {c["id"]} = ""\n' for c in rubric["criterion"])
        name = "grades.toml"
        text = (
            '# Write design.md first. Then grade it: remove the "# " and fill in\n'
            '# "met", "partial" or "missed" for each criterion.\n'
            f"[grades]\n{ids}"
        )
    else:
        return
    if not (folder / name).exists():
        (folder / name).write_text(text)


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
        root = Path(root).resolve()
        if root.exists() and not root.is_dir():
            raise WorkspaceError(f"{root} is a file. Choose a folder.")
        if not (root / ".git").exists():
            if root.exists() and any(root.iterdir()):
                raise WorkspaceError(
                    f"{root} has files but is not a git repo. "
                    "Choose an empty folder, or run `git init` in it first."
                )
            root.mkdir(parents=True, exist_ok=True)
            made = git(root, "init", "-q")
            if made.returncode:
                raise WorkspaceError(f"git init failed: {said(made.stderr)}")
        _git_dir(root)

        todo = {}
        for name, lines in SETUP_LINES.items():
            file = root / name
            missing = _missing(file, lines) if file.exists() else lines
            if missing or not file.exists():
                todo[name] = missing
        if not todo:
            return cls(root)
        if problem := blocked(root) or identity_problem(root):
            raise WorkspaceError(problem)

        ours = []  # safe to commit: nothing of the learner's is uncommitted in them
        for name, lines in todo.items():
            file = root / name
            tracked = git(root, "ls-files", "--error-unmatch", "--", name).returncode == 0
            if tracked:
                clean = not git(root, "status", "--porcelain", "--", name).stdout
            else:
                clean = not file.exists()
            if name == "progress.jsonl" and tracked and not file.exists():
                git(root, "checkout", "-q", "HEAD", "--", name)  # bring the history back
            if clean:
                ours.append(name)
            if lines or not file.exists():
                _append(file, lines)

        if ours:
            message = "chore: set up ai-labs workspace"
            for args in (
                ("add", "-f", "--", *ours),
                ("commit", "-q", "--no-gpg-sign", "-m", message, "--", *ours),
            ):
                done = git(root, *args)
                if done.returncode:
                    raise WorkspaceError(f"Could not commit: {said(done.stderr or done.stdout)}")
        return cls(root)

    @classmethod
    def clone(cls, url: str, root: Path) -> "Workspace":
        """git clone, then create(). Handles an empty remote.

        Raises WorkspaceError with git's own message if cloning fails, and for a url that
        starts with "-".
        """
        if url.startswith("-"):
            raise WorkspaceError(f"{url!r} is not a repo URL or path.")
        root = Path(root).resolve()
        cloned = git(None, "clone", "-q", "--", url, str(root), timeout=CLONE_TIMEOUT_SECONDS)
        if cloned.returncode:
            raise WorkspaceError(said(cloned.stderr))
        return cls.create(root)

    @classmethod
    def open(cls, root: Path) -> "Workspace":
        """An existing workspace. Raises WorkspaceError if root is not one."""
        root = Path(root).resolve()
        if not ((root / ".git").exists() and (root / "progress.jsonl").is_file()):
            raise WorkspaceError(f"{root} is not a workspace. Set one up with `lab init`.")
        return cls(root)

    def exercise_dir(self, exercise: Exercise) -> Path:
        """Where this exercise's learner files live. May not exist yet."""
        return self.root / exercise.id

    def open_exercise(self, exercise: Exercise) -> Path:
        """Copy the starter in on first use, record an "open" event, return the folder.

        Never overwrites learner files. Also creates, if absent, answer.toml for review exercises
        and grades.toml for design exercises: commented templates that parse as TOML and do not
        pass the check. For design, the template lists every criterion id.
        """
        folder = self.exercise_dir(exercise)
        with files_lock:
            if not folder.exists():
                _place(self._fresh_copy(exercise), folder)
            elif not folder.is_dir():
                raise WorkspaceError(f"{folder} should be a folder. Move that file away.")
            _add_template(exercise, folder)
            self.record("open", exercise.id)
        return folder

    def reset_exercise(self, exercise: Exercise) -> Path:
        """Restore the starter. The old files are first moved to <name>.old-<UTC timestamp>."""
        folder = self.exercise_dir(exercise)
        with files_lock:
            fresh = self._fresh_copy(exercise)  # first, so a failed copy moves nothing
            _add_template(exercise, fresh)
            if folder.exists():
                stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
                old = folder.with_name(f"{folder.name}.old-{stamp}")
                n = 1
                while old.exists():
                    n += 1
                    old = folder.with_name(f"{folder.name}.old-{stamp}-{n}")
                folder.rename(old)
            _place(fresh, folder)
        return folder

    def record(self, type: str, id: str, passed: bool | None = None) -> None:
        """Append one event to progress.jsonl, stamped with the current UTC time."""
        event = {"at": datetime.now(UTC).isoformat(), "type": type, "id": id}
        if passed is not None:
            event["passed"] = passed
        with files_lock:
            _append(self.root / "progress.jsonl", [json.dumps(event)])

    def events(self) -> list[dict]:
        """All events, oldest first by "at". Skips lines that are not valid events."""
        file = self.root / "progress.jsonl"
        if not file.is_file():
            return []
        lines = file.read_text(encoding="utf-8", errors="replace").split("\n")
        found = [e for e in map(_event, lines) if e]
        return [event for _, event in sorted(found, key=lambda e: e[0])]

    def _fresh_copy(self, exercise: Exercise) -> Path:
        """The starter in a temporary folder inside .git, ready to be renamed into place."""
        self.exercise_dir(exercise).parent.mkdir(parents=True, exist_ok=True)
        fresh = Path(tempfile.mkdtemp(prefix="ailabs-", dir=_git_dir(self.root))) / "new"
        if exercise.starter.is_dir():
            ignore = shutil.ignore_patterns("__pycache__")
            shutil.copytree(exercise.starter, fresh, ignore=ignore)
        else:
            fresh.mkdir()
        return fresh
