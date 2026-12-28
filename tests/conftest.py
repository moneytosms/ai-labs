from pathlib import Path

import pytest

from ailabs.course import Course, load_course

FIXTURE = Path(__file__).parent / "fixtures" / "course"


@pytest.fixture
def course() -> Course:
    return load_course(FIXTURE)


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    """No test may read the developer's own settings, git config or model endpoint."""
    home = tmp_path / "home"
    home.mkdir()
    (home / ".gitconfig").write_text("[user]\nname = Test\nemail = test@example.com\n")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("AILABS_CONFIG_DIR", str(home / "config"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    for name in ("LAB_BASE_URL", "LAB_API_KEY", "LAB_MODEL"):
        monkeypatch.delenv(name, raising=False)
