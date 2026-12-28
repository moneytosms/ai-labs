import subprocess
import time

import pytest

from ailabs.config import save_settings
from ailabs.sync import Autosave, commit, create_github_repo, pull, push
from ailabs.workspace import Workspace

KEY = "sk-" + "proj-" + "a1B2c3D4" * 4  # built here so this file holds no key-shaped text


def sh(root, *args):
    done = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True, check=True
    )
    return done.stdout


def snapshot(root):
    files = {
        str(p.relative_to(root)): p.read_bytes()
        for p in root.rglob("*")
        if p.is_file() and ".git" not in p.relative_to(root).parts
    }
    return files, sh(root, "rev-parse", "HEAD"), sh(root, "status", "--porcelain")


def committed(root):
    return sh(root, "-c", "core.quotePath=false", "ls-tree", "-r", "--name-only", "HEAD")


@pytest.fixture
def remote(tmp_path):
    path = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", path], check=True)
    return path


@pytest.fixture
def ws(tmp_path):
    return Workspace.create(tmp_path / "ws")


@pytest.fixture
def two(tmp_path, remote):
    """Two machines sharing one remote that already has the workspace files."""
    a = Workspace.clone(str(remote), tmp_path / "a")
    assert push(a).pushed
    return a, Workspace.clone(str(remote), tmp_path / "b")


def test_commit_saves_everything_once(ws):
    (ws.root / "a file ü.txt").write_text("x")
    (ws.root / "[1]*.txt").write_text("y")
    result = commit(ws, "work")
    assert result.ok and result.committed
    assert "a file ü.txt" in committed(ws.root) and "[1]*.txt" in committed(ws.root)
    again = commit(ws, "work")
    assert again.ok and not again.committed


@pytest.mark.parametrize(
    "text",
    [
        KEY,
        "sk-ant-api03-" + "Zz9_" * 10,
        "AIza" + "a" * 35,
        "-----BEGIN OPENSSH " + "PRIVATE KEY-----",
    ],
)
def test_commit_leaves_out_keys_but_keeps_the_rest(ws, text):
    (ws.root / "my key ü.py").write_text(f"KEY = '{text}'\n")
    (ws.root / "work.py").write_text("ok\n")
    result = commit(ws, "work")
    assert not result.ok and result.committed
    assert "my key ü.py" in result.message
    assert "work.py" in committed(ws.root) and "key" not in committed(ws.root)
    assert text in (ws.root / "my key ü.py").read_text()


def test_commit_holds_back_the_configured_key(ws, monkeypatch):
    monkeypatch.setenv("LAB_API_KEY", "local-secret-value")
    (ws.root / "c.py").write_text("local-secret-value")
    assert "c.py" in commit(ws, "work").message


def test_prose_about_keys_is_not_a_key(ws):
    (ws.root / "notes.md").write_text("set sk-your-key-goes-here-please-ok, task-1234567890\n")
    assert commit(ws, "work").ok


def test_key_added_to_a_saved_file_keeps_the_saved_version(ws):
    (ws.root / "c.py").write_text("v1")
    commit(ws, "one")
    (ws.root / "c.py").write_text(KEY)
    assert not commit(ws, "two").ok
    assert sh(ws.root, "show", "HEAD:c.py") == "v1"
    assert (ws.root / "c.py").read_text() == KEY


def test_commit_without_identity(ws, tmp_path):
    (tmp_path / "home" / ".gitconfig").write_text("")
    (ws.root / "a").write_text("x")
    result = commit(ws, "work")
    assert not result.ok and "user.email" in result.message
    assert (ws.root / "a").read_text() == "x"
    for operation in (pull, push):
        assert not operation(ws).ok


@pytest.mark.parametrize("operation", [lambda w: commit(w, "m"), pull, push])
def test_detached_head_commits_nothing(ws, operation):
    sh(ws.root, "checkout", "-q", "--detach")
    (ws.root / "a").write_text("x")
    result = operation(ws)
    assert not result.ok and "not on a branch" in result.message
    assert "?? a" in sh(ws.root, "status", "--porcelain")


def test_unfinished_merge_is_not_committed(ws):
    (ws.root / ".git" / "MERGE_HEAD").write_text(sh(ws.root, "rev-parse", "HEAD"))
    (ws.root / "a").write_text("<<<<<<<")
    assert not commit(ws, "m").ok


def test_unborn_head(tmp_path, remote):
    root = tmp_path / "unborn"
    sh(tmp_path, "init", "-q", str(root))
    ws = Workspace(root)
    assert pull(ws).ok and push(ws).ok
    sh(root, "remote", "add", "origin", str(remote))
    assert "nothing to push" in push(ws).message
    (root / "a").write_text("x")
    assert commit(ws, "first").committed


def test_unborn_head_receives_the_remote(tmp_path, two):
    a, _ = two
    root = tmp_path / "unborn"
    sh(tmp_path, "init", "-q", str(root))
    sh(root, "symbolic-ref", "HEAD", sh(a.root, "symbolic-ref", "HEAD").strip())
    sh(root, "remote", "add", "origin", sh(a.root, "remote", "get-url", "origin").strip())
    assert pull(Workspace(root)).ok
    assert (root / "progress.jsonl").is_file()


def test_no_remote(ws):
    (ws.root / "a").write_text("x")
    result = pull(ws)
    assert result.ok and result.committed
    result = push(ws)
    assert result.ok and not result.pushed


def test_empty_remote(ws, remote):
    sh(ws.root, "remote", "add", "origin", str(remote))
    assert pull(ws).ok
    result = push(ws)
    assert result.ok and result.pushed
    assert sh(ws.root, "rev-parse", "@{upstream}") == sh(ws.root, "rev-parse", "HEAD")


def test_offline_remote_keeps_the_commit(ws, tmp_path):
    sh(ws.root, "remote", "add", "origin", str(tmp_path / "gone.git"))
    (ws.root / "a").write_text("x")
    result = push(ws)
    assert not result.ok and result.committed and not result.pushed
    assert "committed here" in result.message
    assert sh(ws.root, "status", "--porcelain") == ""


def test_rejected_push_is_reported(ws, remote):
    hook = remote / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\necho no >&2\nexit 1\n")
    hook.chmod(0o755)
    sh(ws.root, "remote", "add", "origin", str(remote))
    result = push(ws)
    assert not result.ok and not result.pushed


def test_push_still_sends_the_rest_when_a_key_is_held(ws, remote):
    sh(ws.root, "remote", "add", "origin", str(remote))
    (ws.root / "k.py").write_text(KEY)
    (ws.root / "w.py").write_text("ok")
    result = push(ws)
    assert not result.ok and result.pushed and "k.py" in result.message
    assert "w.py" in sh(remote, "ls-tree", "--name-only", "HEAD")


def test_two_machines_add_events_and_different_files(two):
    a, b = two
    a.record("check", "from-a", True)
    b.record("check", "from-b", True)
    (a.root / "a ü file").write_text("a")
    (b.root / "b file").write_text("b")
    assert push(a).ok
    assert push(b).ok
    assert pull(a).ok
    for ws in two:
        assert {e["id"] for e in ws.events()} == {"from-a", "from-b"}
        assert (ws.root / "a ü file").read_text() == "a"
        assert (ws.root / "b file").read_text() == "b"


@pytest.mark.parametrize("operation", [pull, push])
def test_conflict_aborts_and_loses_nothing(two, remote, operation):
    a, b = two
    (a.root / "same ü file").write_text("a\n")
    assert push(a).ok
    (b.root / "same ü file").write_text("b\n")
    b.record("check", "from-b", True)
    commit(b, "b work")
    (b.root / "k.py").write_text(KEY)  # an uncommitted file must survive the abort too
    before = snapshot(b.root)
    theirs = sh(remote, "rev-parse", "HEAD")

    result = operation(b)

    assert not result.ok and not result.pushed
    assert "same ü file" in result.message and "k.py" in result.message
    assert snapshot(b.root) == before
    assert not (b.root / ".git" / "MERGE_HEAD").exists()
    assert sh(remote, "rev-parse", "HEAD") == theirs


def test_merge_never_overwrites_a_held_back_file(two):
    a, b = two
    (a.root / "k.py").write_text("theirs")
    assert push(a).ok
    (b.root / "k.py").write_text(KEY)
    result = pull(b)
    assert not result.ok and "Nothing was merged" in result.message
    assert (b.root / "k.py").read_text() == KEY


def test_two_machines_that_both_started_from_an_empty_remote(tmp_path, remote):
    a = Workspace.clone(str(remote), tmp_path / "a")
    b = Workspace.clone(str(remote), tmp_path / "b")
    a.record("open", "from-a")
    b.record("open", "from-b")
    assert push(a).ok
    assert push(b).ok
    assert {e["id"] for e in b.events()} == {"from-a", "from-b"}


def test_learner_merge_settings_do_not_interfere(two, tmp_path):
    with (tmp_path / "home" / ".gitconfig").open("a") as f:
        f.write("[merge]\nff = only\nautostash = true\n[commit]\ngpgsign = true\n")
    a, b = two
    (a.root / "a").write_text("a")
    (b.root / "b").write_text("b")
    assert push(a).ok
    assert push(b).ok


@pytest.fixture
def gh(tmp_path, monkeypatch, remote):
    """A fake gh on PATH: logs its calls and adds the local bare repo as origin."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    script = bin_dir / "gh"
    script.write_text(
        "#!/bin/sh\n"
        f'echo "$@" >> "{tmp_path}/gh.log"\n'
        'if [ "$1" = auth ]; then exit ${GH_AUTH:-0}; fi\n'
        'if [ -n "$GH_FAIL" ]; then echo "name already taken" >&2; exit 1; fi\n'
        f'git -C "$6" remote add origin "{remote}"\n'
    )
    script.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}:/usr/bin:/bin")
    return tmp_path / "gh.log"


def test_create_github_repo(ws, gh):
    result = create_github_repo(ws, "my-lab")
    assert result.ok and result.pushed
    assert f"repo create my-lab --private --source {ws.root} --remote origin" in gh.read_text()


def test_create_github_repo_failures(ws, gh, monkeypatch, tmp_path):
    assert not create_github_repo(ws, "--public").ok
    monkeypatch.setenv("GH_AUTH", "1")
    assert "gh auth login" in create_github_repo(ws, "x").message
    monkeypatch.delenv("GH_AUTH")
    monkeypatch.setenv("GH_FAIL", "1")
    assert "already taken" in create_github_repo(ws, "x").message
    sh(ws.root, "remote", "add", "origin", str(tmp_path / "other"))
    assert "already has an origin" in create_github_repo(ws, "x").message
    monkeypatch.setattr("shutil.which", lambda name: None)
    assert "Install the GitHub CLI" in create_github_repo(ws, "x").message


def wait_for(condition, seconds=10):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.02)
    return False


def test_autosave_commits_once_files_settle(ws):
    saver = Autosave(ws, interval=0.1)
    saver.start()
    saver.start()
    (ws.root / "dir ü").mkdir()
    (ws.root / "dir ü" / "a b").write_text("x")
    assert wait_for(lambda: sh(ws.root, "status", "--porcelain") == "")
    assert saver.stop().ok


def test_autosave_waits_while_a_file_keeps_changing(ws):
    saver = Autosave(ws, interval=0.5)
    saver.start()
    head = sh(ws.root, "rev-parse", "HEAD")
    for n in range(30):
        (ws.root / "a").write_text("x" * (n + 1))
        time.sleep(0.05)
    assert sh(ws.root, "rev-parse", "HEAD") == head
    saver.stop()


def test_stop_without_start_pushes(ws, remote):
    sh(ws.root, "remote", "add", "origin", str(remote))
    (ws.root / "a").write_text("x")
    result = Autosave(ws).stop()
    assert result.ok and result.pushed


def test_commit_holds_back_a_key_saved_with_lab_config(ws):
    save_settings(api_key="plain-local-key-123")
    (ws.root / "notes.py").write_text('key = "plain-local-key-123"\n')
    result = commit(ws, "save")
    assert not result.ok and "notes.py" in result.message
