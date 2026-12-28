import stat
import subprocess
import sys

import httpx
import pytest

from ailabs import cli, sync
from ailabs.config import config_file, load_settings, save_settings
from ailabs.course import Course
from ailabs.progress import passed_ids
from ailabs.sync import SyncResult
from ailabs.workspace import Workspace

LESSON = "demo/01-adding"
BUILD = f"{LESSON}/build-add"
DEBUG = f"{LESSON}/debug-add"


def run(*argv: str) -> int:
    """Run the lab command in-process. Read the output with capsys."""
    return cli.main(list(argv))


@pytest.fixture
def course_fixture(course, monkeypatch):
    monkeypatch.setattr(cli, "load_course", lambda: course)
    return course


@pytest.fixture
def workspace(tmp_path, course_fixture, capsys):
    """A real workspace set as the configured one, via lab init."""
    root = tmp_path / "ws"
    assert run("init", str(root)) == 0
    capsys.readouterr()
    return root


def test_no_command_prints_help_and_fails(capsys):
    assert run() == 1
    assert "usage: lab" in capsys.readouterr().out


@pytest.mark.parametrize(
    "argv",
    [
        ["next"],
        ["list"],
        ["open", BUILD],
        ["check", BUILD],
        ["reset", BUILD],
        ["run", BUILD],
        ["quiz", LESSON],
        ["save"],
    ],
)
def test_commands_that_need_a_workspace_say_how_to_get_one(argv, course_fixture, capsys):
    code = run(*argv)
    out, err = capsys.readouterr()
    assert code == 1
    assert "Run: lab init" in err
    assert "Traceback" not in err


def test_unknown_id_names_the_command_to_list_ids(course_fixture, capsys):
    code = run("read", "no-such-lesson")
    out, err = capsys.readouterr()
    assert code == 1
    assert "No lesson matches 'no-such-lesson'" in err
    assert "lab list" in err


def test_ambiguous_id_lists_the_candidates(course_fixture, capsys):
    code = run("hint", "ad")
    out, err = capsys.readouterr()
    assert code == 1
    assert "matches 4 exercises" in err
    for slug in ("build-add", "debug-add", "review-add", "design-add"):
        assert f"{LESSON}/{slug}" in err


def test_partial_id_resolves_when_unique(course_fixture, capsys):
    assert run("hint", "build-add") == 0
    assert "Hint 1 of 3: a" in capsys.readouterr().out


def test_read_prints_scene_captions_and_exercise_lines(course_fixture, capsys):
    code = run("read", "01-adding")
    out, err = capsys.readouterr()
    assert code == 0
    scene = course_fixture.lesson(LESSON).path / "assets" / "adding.scene.json"
    assert scene.exists()
    assert "Scene: Adding two numbers" in out
    assert "  1. " in out and "  2. " in out
    assert f"Exercise: Demo build. Run: lab open {BUILD}" in out
    assert "[[" not in out


def test_read_prints_a_still_as_its_title_and_caption(course_fixture, capsys):
    assert run("read", "01-adding") == 0
    out = capsys.readouterr().out
    assert "Scene: Where adding happens\n  You ask, a service adds, a store remembers." in out
    assert "Scene: How full the number is\n  Two of ten digits are used." in out


def test_read_points_to_the_web_app_for_drawings(course_fixture, capsys):
    assert run("read", "01-adding") == 0
    out = capsys.readouterr().out
    assert out.startswith("The drawings are in the web app: lab start\n")


def test_brief_markers_expand_like_theory(course_fixture):
    lesson = course_fixture.lesson(LESSON)
    text = "Look first.\n\n[[scene: budget]]\n\n[[exercise: debug-add]]"
    out = cli._expand(lesson, text)
    assert "Scene: How full the number is\n  Two of ten digits are used." in out
    assert f"Exercise: Demo debug. Run: lab open {DEBUG}" in out
    assert "[[" not in out


def test_hint_defaults_to_the_first_and_points_to_the_next(course_fixture, capsys):
    assert run("hint", BUILD) == 0
    out = capsys.readouterr().out
    assert "Hint 1 of 3: a" in out
    assert f"Next: lab hint {BUILD} 2" in out


def test_hint_by_number_has_no_next_on_the_last(course_fixture, capsys):
    assert run("hint", BUILD, "3") == 0
    out = capsys.readouterr().out
    assert "Hint 3 of 3: c" in out
    assert "Next:" not in out


@pytest.mark.parametrize("n", ["0", "4"])
def test_hint_out_of_range_fails(n, course_fixture, capsys):
    code = run("hint", BUILD, n)
    out, err = capsys.readouterr()
    assert code == 1
    assert "has 3 hints" in err


def test_hint_on_exercise_without_hints_fails(course_fixture, capsys):
    code = run("hint", f"{LESSON}/review-add")
    out, err = capsys.readouterr()
    assert code == 1
    assert "has no hints" in err


def test_start_no_browser_prints_the_ssh_line(course_fixture, monkeypatch, capsys):
    seen = {}

    def fake_serve(course, port, open_browser):
        seen.update(port=port, open_browser=open_browser)
        return 0

    monkeypatch.setattr(cli, "serve", fake_serve)
    assert run("start", "--no-browser", "--port", "5555") == 0
    out = capsys.readouterr().out
    assert "ssh -L 5555:127.0.0.1:5555" in out
    assert seen == {"port": 5555, "open_browser": False}


def test_start_opens_a_browser_by_default(course_fixture, monkeypatch, capsys):
    seen = {}

    def fake_serve(course, port, open_browser):
        seen.update(port=port, open_browser=open_browser)
        return 0

    monkeypatch.setattr(cli, "serve", fake_serve)
    assert run("start") == 0
    assert seen == {"port": 4242, "open_browser": True}
    assert "ssh -L" not in capsys.readouterr().out


def test_config_shows_settings_without_a_key(capsys):
    assert run("config") == 0
    out = capsys.readouterr().out
    assert "model      llama3.2" in out
    assert "api key    not set" in out


def test_config_sets_model_and_prompts_for_the_key_without_printing_it(monkeypatch, capsys):
    secret = "not-a-real-key-123"
    monkeypatch.setattr(cli.getpass, "getpass", lambda prompt: secret)
    assert run("config", "--model", "qwen", "--api-key") == 0
    out, err = capsys.readouterr()
    assert secret not in out + err
    assert "model      qwen" in out
    assert "api key    set" in out
    assert load_settings().api_key == secret
    assert load_settings().model == "qwen"


def test_config_file_with_key_is_private(monkeypatch, capsys):
    monkeypatch.setattr(cli.getpass, "getpass", lambda prompt: "not-a-real-key-123")
    run("config", "--api-key")
    assert stat.S_IMODE(config_file().stat().st_mode) == 0o600


def test_doctor_without_a_workspace_fails_with_a_fix(capsys):
    code = run("doctor")
    out, err = capsys.readouterr()
    assert code == 1
    assert "workspace: not set" in out
    assert "fix: Run: lab init" in out


def test_doctor_offline_model_is_a_warning_not_a_failure(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli.Workspace, "open", classmethod(lambda cls, root: Workspace(root)))
    save_settings(workspace=str(tmp_path))

    def offline(*args, **kwargs):
        raise httpx.ConnectError("refused")

    monkeypatch.setattr(cli.httpx, "get", offline)
    code = run("doctor")
    out, err = capsys.readouterr()
    assert code == 0
    assert "warn model endpoint: no answer from" in out
    assert "api key: not set" in out


def test_doctor_checks_the_models_endpoint_with_a_timeout(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli.Workspace, "open", classmethod(lambda cls, root: Workspace(root)))
    save_settings(workspace=str(tmp_path), base_url="http://models.test/v1/")
    calls = []

    def fake_get(url, **kwargs):
        calls.append((url, kwargs))
        return httpx.Response(200, request=httpx.Request("GET", url))

    monkeypatch.setattr(cli.httpx, "get", fake_get)
    assert run("doctor") == 0
    assert calls[0][0] == "http://models.test/v1/models"
    assert calls[0][1]["timeout"] == 5


def test_color_is_off_when_not_a_terminal(capsys):
    assert cli._paint("PASS", "32") == "PASS"


def test_color_is_off_when_no_color_is_set(monkeypatch):
    class Terminal:
        def isatty(self):
            return True

    monkeypatch.setattr(sys, "stdout", Terminal())
    assert cli._paint("PASS", "32") == "\033[32mPASS\033[0m"
    monkeypatch.setenv("NO_COLOR", "1")
    assert cli._paint("PASS", "32") == "PASS"


def test_init_without_a_path_uses_the_home_workspace(course_fixture, capsys, tmp_path):
    assert run("init") == 0
    expected = tmp_path / "home" / "ai-labs-workspace"
    assert load_settings().workspace == expected
    assert (expected / "progress.jsonl").exists()
    assert "Next: lab next" in capsys.readouterr().out


def test_init_from_a_repo_clones_it(course_fixture, tmp_path, capsys):
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", "-q", str(remote)], check=True)
    assert run("init", str(tmp_path / "copy"), "--repo", str(remote)) == 0
    assert load_settings().workspace == (tmp_path / "copy").absolute()


def test_init_with_github_saves_the_workspace_even_when_gh_fails(
    course_fixture, tmp_path, monkeypatch, capsys
):
    monkeypatch.setattr(
        sync, "create_github_repo", lambda ws, name: SyncResult(False, "gh is not logged in")
    )
    assert run("init", str(tmp_path / "ws"), "--github", "my-labs") == 1
    assert "gh is not logged in" in capsys.readouterr().out
    assert load_settings().workspace == (tmp_path / "ws").absolute()


def test_init_repo_and_github_are_exclusive(course_fixture):
    with pytest.raises(SystemExit) as exc:
        run("init", "--repo", "x", "--github", "y")
    assert exc.value.code == 2


def test_next_suggests_the_first_exercise(workspace, capsys):
    assert run("next") == 0
    out = capsys.readouterr().out
    assert f"Run: lab open {BUILD}" in out


def test_list_shows_each_exercise_state(workspace, capsys):
    run("open", BUILD)
    capsys.readouterr()
    assert run("list") == 0
    out = capsys.readouterr().out
    assert f"{BUILD}  Demo build  [open]" in out
    assert f"{DEBUG}  Demo debug  [new]" in out


def test_open_prints_the_brief_and_the_folder(workspace, capsys):
    assert run("open", BUILD) == 0
    out = capsys.readouterr().out
    assert (workspace / BUILD).is_dir()
    assert str(workspace / BUILD) in out
    assert f"Run: lab check {BUILD}" in out


def test_check_before_open_asks_to_open(workspace, capsys):
    code = run("check", BUILD)
    out, err = capsys.readouterr()
    assert code == 1
    assert f"Run: lab open {BUILD}" in err


def test_check_fails_with_the_starter_and_points_to_hints(workspace, capsys):
    run("open", BUILD)
    capsys.readouterr()
    assert run("check", BUILD) == 1
    out = capsys.readouterr().out
    assert f"FAIL {BUILD}" in out
    assert f"Stuck? Run: lab hint {BUILD}" in out


def test_check_pass_records_and_pushes(workspace, course_fixture, capsys):
    run("open", BUILD)
    solution = course_fixture.exercise(BUILD).solution / "calc.py"
    (workspace / BUILD / "calc.py").write_text(solution.read_text())
    capsys.readouterr()
    assert run("check", BUILD) == 0
    assert f"PASS {BUILD}" in capsys.readouterr().out
    assert BUILD in passed_ids(Workspace(workspace).events())


def test_reset_keeps_the_old_files(workspace, capsys):
    run("open", BUILD)
    (workspace / BUILD / "calc.py").write_text("# my work\n")
    capsys.readouterr()
    assert run("reset", BUILD) == 0
    assert "Starter restored" in capsys.readouterr().out
    kept = [(p / "calc.py").read_text() for p in workspace.rglob("build-add.old-*")]
    assert "# my work\n" in kept


def test_run_without_main_py_says_so(workspace, capsys):
    run("open", BUILD)
    capsys.readouterr()
    code = run("run", BUILD)
    out, err = capsys.readouterr()
    assert code == 1
    assert "No main.py" in err


def test_run_sets_the_model_endpoint_for_main_py(workspace, capsys):
    run("open", BUILD)
    run("config", "--model", "qwen")
    capsys.readouterr()
    (workspace / BUILD / "main.py").write_text(
        "import os, pathlib\npathlib.Path('model.txt').write_text(os.environ['LAB_MODEL'])\n"
    )
    assert run("run", BUILD) == 0
    assert (workspace / BUILD / "model.txt").read_text() == "qwen"


def test_quiz_records_answers_and_exits_nonzero_on_a_miss(workspace, monkeypatch, capsys):
    answers = iter(["2", "3", "1"])  # q1 right, q2 right, q3 wrong
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    assert run("quiz", LESSON) == 1
    out = capsys.readouterr().out
    assert "2 of 3 right." in out
    events = Workspace(workspace).events()
    assert [e["passed"] for e in events if e["type"] == "quiz"] == [True, True, False]


def test_quiz_without_lesson_asks_only_due_questions(workspace, capsys):
    assert run("quiz") == 0
    assert "No questions due" in capsys.readouterr().out


def test_quiz_stops_cleanly_at_end_of_input(workspace, monkeypatch, capsys):
    def no_more(prompt=""):
        raise EOFError

    monkeypatch.setattr("builtins.input", no_more)
    assert run("quiz", LESSON) == 1
    assert "Stopped early" in capsys.readouterr().out


def test_save_without_a_remote_succeeds(workspace, capsys):
    assert run("save") == 0
    assert "Traceback" not in capsys.readouterr().err


def test_next_says_when_the_course_has_no_exercises(workspace, monkeypatch, capsys):
    monkeypatch.setattr(cli, "load_course", lambda: Course([]))
    assert run("next") == 0
    assert "no exercises yet" in capsys.readouterr().out


def test_list_groups_lessons_by_stage(workspace, course_fixture, monkeypatch, capsys):
    from ailabs.course import Course, Stage

    lesson = course_fixture.lesson(LESSON)
    monkeypatch.setattr(
        cli,
        "load_course",
        lambda: Course(course_fixture.tracks, [Stage("First steps", "s", [lesson])]),
    )
    assert run("list") == 0
    out = capsys.readouterr().out
    assert out.splitlines()[0] == "First steps"
    assert f"  {LESSON}  Adding" in out


def test_read_prints_terms_before_the_theory(course_fixture, capsys):
    assert run("read", "01-adding") == 0
    out = capsys.readouterr().out
    terms = course_fixture.lesson(LESSON).terms
    assert terms, "fixture lesson should define terms"
    assert out.index("Terms") < out.index("# Adding")
    assert f"  {terms[0].name}: {terms[0].meaning}" in out


def test_read_moves_predict_answers_to_end_and_keeps_code_blocks(course_fixture):
    lesson = course_fixture.lesson(LESSON)
    text = (
        "# Demo\n\n"
        '<details class="predict"><summary>Predict: is 2 &gt; 1?</summary>\n\n'
        "Yes, 2 &gt; 1.\n\n"
        "</details>\n\n"
        "```python\n"
        "if a < b and c & d:\n"
        '    s = "<details class=\\"predict\\">&gt;</details>"\n'
        "```\n\n"
        '<details class="predict"><summary>What next?</summary>\n\n'
        "Check below.\n\n"
        "[[scene: budget]]\n\n"
        "</details>\n"
    )
    out = cli._expand(lesson, text)
    assert out.count("<details") == 1  # only the literal inside the code block
    assert "<summary>" not in out
    assert "Predict: is 2 > 1?" in out
    assert "Predict: What next?" in out
    assert "Decide before going on." in out
    assert "if a < b and c & d:" in out
    assert 's = "<details class=\\"predict\\">&gt;</details>"' in out
    answers_pos = out.index("\n\nPredict answers\n\n")
    body, answers = out[:answers_pos], out[answers_pos:]
    assert "Yes, 2 > 1." not in body
    assert "1. Yes, 2 > 1." in answers
    expected_scene = (
        "2. Check below.\n\n   Scene: How full the number is\n     Two of ten digits are used."
    )
    assert expected_scene in answers


def test_open_brief_expands_scenes_and_keeps_code_blocks(
    workspace, course_fixture, monkeypatch, capsys
):
    from ailabs.course import Exercise

    brief = '# Demo\n\n[[scene: budget]]\n\n```json\n{"a": <val>, "b": "x & y"}\n```\n'
    monkeypatch.setattr(Exercise, "brief", property(lambda self: brief))
    assert run("open", BUILD) == 0
    out = capsys.readouterr().out
    assert "Scene: How full the number is\n  Two of ten digits are used." in out
    assert '{"a": <val>, "b": "x & y"}' in out
    assert f"Run: lab check {BUILD}" in out


def test_check_design_pass_prints_model_answer(workspace, course_fixture, capsys):
    design_id = f"{LESSON}/design-add"
    run("open", design_id)
    work = workspace / design_id
    (work / "design.md").write_text("one two three four five six seven\n")
    (work / "grades.toml").write_text('[grades]\noverflow = "met"\nerrors = "partial"\n')
    capsys.readouterr()
    assert run("check", design_id) == 0
    out = capsys.readouterr().out
    model = (course_fixture.exercise(design_id).solution / "design.md").read_text().strip()
    assert f"PASS {design_id}" in out
    assert "Model answer" in out
    assert model in out


def test_init_warns_about_automatic_commits_and_uncommitted_files(course_fixture, tmp_path, capsys):
    repo = tmp_path / "existing"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / "notes.txt").write_text("private notes\n")
    (repo / "todo.txt").write_text("draft\n")
    assert run("init", str(repo)) == 0
    out = capsys.readouterr().out
    assert f"Workspace ready at {repo.absolute()}" in out
    assert "Everything in this repo is committed automatically." in out
    assert "2 uncommitted files will be committed on the next save" in out


def test_read_prints_run_blocks_as_plain_python(course_fixture, capsys):
    assert run("read", "01-adding") == 0
    out = capsys.readouterr().out
    assert "```python\nprint(2 + 3)\n```" in out
    assert "python run" not in out
