import json
import subprocess
import tomllib
from datetime import datetime

import pytest

from ailabs.checks import check
from ailabs.workspace import Workspace, WorkspaceError, git

BUILD = "demo/01-adding/build-add"


def sh(root, *args):
    done = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True, check=True
    )
    return done.stdout


def commits(root):
    return sh(root, "log", "--format=%s").splitlines()


def forget_identity(tmp_path, monkeypatch):
    (tmp_path / "home" / ".gitconfig").write_text("")
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.delenv(f"GIT_{who}_NAME", raising=False)
        monkeypatch.delenv(f"GIT_{who}_EMAIL", raising=False)
    monkeypatch.delenv("EMAIL", raising=False)


@pytest.fixture
def ws(tmp_path):
    return Workspace.create(tmp_path / "my work ü")


@pytest.fixture
def exercise(course):
    return course.exercise(BUILD)


@pytest.mark.parametrize("exists", [False, True])
def test_create_on_missing_or_empty_folder(tmp_path, exists):
    root = tmp_path / "ws"
    if exists:
        root.mkdir()
    ws = Workspace.create(root)
    assert (root / "progress.jsonl").read_text() == ""
    assert (root / ".gitattributes").read_text() == "progress.jsonl merge=union\n"
    assert (root / ".gitignore").read_text() == ".env\n__pycache__\n"
    assert len(commits(ws.root)) == 1
    assert sh(root, "status", "--porcelain") == ""


def test_create_twice_changes_nothing(ws):
    head = sh(ws.root, "rev-parse", "HEAD")
    ws.record("check", "a", True)
    before = (ws.root / "progress.jsonl").read_text()
    Workspace.create(ws.root)
    assert sh(ws.root, "rev-parse", "HEAD") == head
    assert (ws.root / "progress.jsonl").read_text() == before


def test_create_on_existing_repo_commits_only_its_own_files(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    sh(root, "init", "-q")
    (root / ".gitignore").write_text("node_modules")  # no trailing newline
    (root / "notes.txt").write_text("v1\n")
    sh(root, "add", "-A")
    sh(root, "commit", "-qm", "mine")
    (root / "notes.txt").write_text("v2\n")
    (root / "staged.txt").write_text("s\n")
    sh(root, "add", "staged.txt")
    (root / "loose.txt").write_text("l\n")

    Workspace.create(root)

    assert (root / ".gitignore").read_text() == "node_modules\n.env\n__pycache__\n"
    changed = sh(root, "show", "--name-only", "--format=", "HEAD").split()
    assert sorted(changed) == [".gitattributes", ".gitignore", "progress.jsonl"]
    status = sh(root, "status", "--porcelain").splitlines()
    assert sorted(status) == [" M notes.txt", "?? loose.txt", "A  staged.txt"]


def test_create_leaves_a_file_with_uncommitted_edits_uncommitted(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    sh(root, "init", "-q")
    (root / ".gitignore").write_text("mine\n")
    Workspace.create(root)
    assert (root / ".gitignore").read_text() == "mine\n.env\n__pycache__\n"
    assert "?? .gitignore" in sh(root, "status", "--porcelain")


def test_create_restores_a_deleted_history(ws):
    ws.record("check", "a", True)
    sh(ws.root, "commit", "-qam", "progress")
    (ws.root / "progress.jsonl").unlink()
    Workspace.create(ws.root)
    assert [e["id"] for e in ws.events()] == ["a"]


def test_create_refuses_a_folder_that_is_not_a_repo(tmp_path):
    (tmp_path / "ws").mkdir()
    (tmp_path / "ws" / "a.txt").write_text("x")
    with pytest.raises(WorkspaceError, match="not a git repo"):
        Workspace.create(tmp_path / "ws")
    assert [p.name for p in (tmp_path / "ws").iterdir()] == ["a.txt"]
    with pytest.raises(WorkspaceError, match="is a file"):
        Workspace.create(tmp_path / "ws" / "a.txt")


def test_create_without_identity_says_what_to_do_and_can_be_rerun(tmp_path, monkeypatch):
    forget_identity(tmp_path, monkeypatch)
    with pytest.raises(WorkspaceError, match="git config --global user.name"):
        Workspace.create(tmp_path / "ws")
    assert not (tmp_path / "ws" / "progress.jsonl").exists()
    (tmp_path / "home" / ".gitconfig").write_text("[user]\nname = T\nemail = t@example.com\n")
    Workspace.create(tmp_path / "ws")
    assert len(commits(tmp_path / "ws")) == 1


@pytest.mark.parametrize("state", ["detached", "merging"])
def test_create_refuses_detached_head_and_unfinished_merge(ws, state):
    (ws.root / ".gitignore").write_text("")
    if state == "detached":
        sh(ws.root, "checkout", "-q", "--detach")
    else:
        (ws.root / ".git" / "MERGE_HEAD").write_text(sh(ws.root, "rev-parse", "HEAD"))
    with pytest.raises(WorkspaceError, match="nothing was committed"):
        Workspace.create(ws.root)
    assert (ws.root / ".gitignore").read_text() == ""


def test_clone_an_empty_remote(tmp_path):
    subprocess.run(["git", "init", "-q", "--bare", tmp_path / "remote.git"], check=True)
    ws = Workspace.clone(str(tmp_path / "remote.git"), tmp_path / "ws")
    assert Workspace.open(ws.root) == ws
    assert len(commits(ws.root)) == 1


def test_clone_an_existing_workspace_adds_nothing(tmp_path, ws):
    ws.record("check", "a", True)
    sh(ws.root, "commit", "-qam", "progress")
    other = Workspace.clone(str(ws.root), tmp_path / "other")
    assert commits(other.root) == commits(ws.root)
    assert [e["id"] for e in other.events()] == ["a"]


def test_clone_failures(tmp_path):
    with pytest.raises(WorkspaceError, match="nowhere"):
        Workspace.clone(str(tmp_path / "nowhere"), tmp_path / "ws")
    with pytest.raises(WorkspaceError, match="not a repo URL"):
        Workspace.clone("--upload-pack=touch pwned", tmp_path / "ws")


def test_open_rejects_what_is_not_a_workspace(tmp_path):
    with pytest.raises(WorkspaceError, match="lab init"):
        Workspace.open(tmp_path / "missing")
    sh(tmp_path, "init", "-q", "plain")
    with pytest.raises(WorkspaceError, match="lab init"):
        Workspace.open(tmp_path / "plain")


def test_open_exercise_never_overwrites(ws, exercise):
    folder = ws.open_exercise(exercise)
    assert folder == ws.exercise_dir(exercise) == ws.root / BUILD
    starter = (exercise.starter / "calc.py").read_text()
    assert (folder / "calc.py").read_text() == starter
    (folder / "calc.py").write_text("my work")
    ws.open_exercise(exercise)
    assert (folder / "calc.py").read_text() == "my work"
    assert [e["type"] for e in ws.events()] == ["open", "open"]
    assert not list((ws.root / ".git").glob("ailabs-*"))


def test_open_exercise_refuses_a_file_in_the_way(ws, exercise):
    ws.exercise_dir(exercise).parent.mkdir(parents=True)
    ws.exercise_dir(exercise).write_text("x")
    with pytest.raises(WorkspaceError, match="should be a folder"):
        ws.open_exercise(exercise)


@pytest.mark.parametrize(
    "slug, name", [("review-add", "answer.toml"), ("design-add", "grades.toml")]
)
def test_answer_templates_parse_and_do_not_pass(ws, course, slug, name):
    exercise = course.exercise(f"demo/01-adding/{slug}")
    folder = ws.open_exercise(exercise)
    template = (folder / name).read_text()
    assert all(line.startswith(("#", "[grades]")) for line in template.splitlines())
    tomllib.loads(template)
    if exercise.kind == "design":
        rubric = tomllib.loads((exercise.path / "rubric.toml").read_text())
        assert all(c["id"] in template for c in rubric["criterion"])
        (folder / "design.md").write_text("word " * 50)  # past min_words, still ungraded
    assert not check(exercise, folder).passed
    (folder / name).write_text("# mine\n")
    ws.open_exercise(exercise)
    assert (folder / name).read_text() == "# mine\n"


def test_reset_keeps_every_old_copy(ws, exercise):
    folder = ws.open_exercise(exercise)
    for text in ("first", "second"):
        (folder / "calc.py").write_text(text)
        assert ws.reset_exercise(exercise) == folder
    assert (folder / "calc.py").read_text() == (exercise.starter / "calc.py").read_text()
    old = sorted(folder.parent.glob("build-add.old-*"))
    assert sorted((p / "calc.py").read_text() for p in old) == ["first", "second"]


def test_reset_before_open(ws, exercise):
    assert (ws.reset_exercise(exercise) / "calc.py").is_file()


def test_failed_reset_moves_nothing(ws, exercise, monkeypatch):
    folder = ws.open_exercise(exercise)

    def full_disk(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr("shutil.copytree", full_disk)
    with pytest.raises(OSError):
        ws.reset_exercise(exercise)
    assert (folder / "calc.py").is_file()


def test_record_and_events(ws):
    ws.record("open", "a")
    ws.record("check", "a", False)
    first, second = ws.events()
    assert "passed" not in first
    assert second["passed"] is False
    assert datetime.fromisoformat(first["at"]).utcoffset().total_seconds() == 0


def test_events_sorts_by_time_and_skips_bad_lines(ws):
    good = [
        {"at": "2026-01-02T00:00:00+00:00", "type": "open", "id": "b"},
        {"at": "2026-01-01T12:00:00Z", "type": "quiz", "id": "a", "passed": True},
    ]
    bad = [
        "<<<<<<< HEAD",
        "[1]",
        "null",
        '{"at": "soon", "type": "open", "id": "x"}',
        '{"at": "2026-01-01T00:00:00", "type": "open", "id": "x"}',
        '{"at": "2026-01-01T00:00:00Z", "type": "check", "id": "x"}',
        '{"at": "2026-01-01T00:00:00Z", "type": "nap", "id": "x"}',
    ]
    lines = bad + [json.dumps(e) for e in good]
    (ws.root / "progress.jsonl").write_bytes(b"\xff\n" + "\n".join(lines).encode())
    assert [e["id"] for e in ws.events()] == ["a", "b"]
    ws.record("open", "c")  # the file had no trailing newline
    assert [e["id"] for e in ws.events()] == ["a", "b", "c"]


def test_git_never_prompts_and_times_out(tmp_path, monkeypatch):
    seen = tmp_path / "env"
    fake = tmp_path / "ssh"
    fake.write_text(f'#!/bin/sh\necho "$@ $GIT_TERMINAL_PROMPT" > "{seen}"\nsleep 30\n')
    fake.chmod(0o755)
    monkeypatch.setenv("GIT_SSH_COMMAND", str(fake))
    with pytest.raises(WorkspaceError, match="no answer"):
        git(None, "ls-remote", "ssh://example.invalid/x", timeout=1)
    assert "BatchMode=yes" in seen.read_text()
    assert seen.read_text().split()[-1] == "0"


def test_missing_git(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(WorkspaceError, match="not installed"):
        Workspace.create(tmp_path / "ws")
