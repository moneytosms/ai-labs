import stat
from pathlib import Path

import pytest

from ailabs import config
from ailabs.config import Settings, config_file, endpoint_env, load_settings, save_settings


def test_missing_file_means_defaults():
    assert not config_file().exists()
    assert load_settings() == Settings()


def test_config_file_follows_ailabs_config_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("AILABS_CONFIG_DIR", str(tmp_path / "elsewhere"))
    assert config_file() == tmp_path / "elsewhere" / "config.toml"


def test_config_file_defaults_under_home(tmp_path, monkeypatch):
    monkeypatch.delenv("AILABS_CONFIG_DIR")
    assert config_file() == tmp_path / "home" / ".config" / "ai-labs" / "config.toml"


def test_file_values_load(tmp_path):
    save_settings(model="qwen", base_url="http://example.test/v1")
    assert load_settings() == Settings(base_url="http://example.test/v1", model="qwen")


def test_env_overrides_file_and_file_fills_the_rest(monkeypatch):
    save_settings(model="from-file", api_key="file-key")
    monkeypatch.setenv("LAB_MODEL", "from-env")
    settings = load_settings()
    assert settings.model == "from-env"
    assert settings.api_key == "file-key"


def test_env_alone_is_used_without_a_file(monkeypatch):
    monkeypatch.setenv("LAB_BASE_URL", "http://env.test/v1")
    monkeypatch.setenv("LAB_API_KEY", "env-key")
    settings = load_settings()
    assert (settings.base_url, settings.api_key) == ("http://env.test/v1", "env-key")
    assert not config_file().exists()


def test_round_trip_keeps_quotes_backslashes_newlines_and_unicode(tmp_path):
    tricky = 'a"b\\c\nd\te \u00e9 \u4e2d \U0001f6b2 \x7f end'
    save_settings(api_key=tricky, model='m"odel', base_url="http://x\\y")
    fresh = load_settings()
    assert fresh.api_key == tricky
    assert fresh.model == 'm"odel'
    assert fresh.base_url == "http://x\\y"


def test_file_has_no_raw_del_character(tmp_path):
    save_settings(api_key="a\x7fb")
    assert "\x7f" not in config_file().read_text(encoding="utf-8")
    assert load_settings().api_key == "a\x7fb"


def test_save_merges_into_existing_file_values():
    save_settings(model="one", api_key="k")
    save_settings(model="two")
    assert load_settings() == Settings(model="two", api_key="k")


def test_env_only_values_are_never_written(monkeypatch):
    monkeypatch.setenv("LAB_API_KEY", "secret-from-env")
    monkeypatch.setenv("LAB_MODEL", "env-model")
    save_settings(base_url="http://saved.test/v1")
    text = config_file().read_text()
    assert "secret-from-env" not in text
    assert "env-model" not in text
    assert "base_url" in text
    assert "api_key" not in text
    assert "model" not in text


def test_save_returns_effective_settings(monkeypatch):
    monkeypatch.setenv("LAB_MODEL", "env-model")
    result = save_settings(model="file-model")
    assert result.model == "env-model"


def test_file_is_created_with_owner_only_mode():
    save_settings(api_key="secret")
    assert stat.S_IMODE(config_file().stat().st_mode) == 0o600


def test_save_replaces_file_mode_and_leaves_no_temp_files():
    save_settings(api_key="one")
    config_file().chmod(0o644)
    save_settings(api_key="two")
    assert stat.S_IMODE(config_file().stat().st_mode) == 0o600
    assert [p.name for p in config_file().parent.iterdir()] == ["config.toml"]


def test_failed_write_keeps_the_old_file(monkeypatch):
    save_settings(model="old")

    def boom(src, dst):
        raise OSError("disk full")

    monkeypatch.setattr(config.os, "replace", boom)
    with pytest.raises(OSError):
        save_settings(model="new")
    assert load_settings().model == "old"
    assert [p.name for p in config_file().parent.iterdir()] == ["config.toml"]


def test_unknown_name_raises_and_writes_nothing():
    with pytest.raises(TypeError, match="colour"):
        save_settings(colour="red")
    assert not config_file().exists()


def test_workspace_round_trips_as_a_path(tmp_path):
    workspace = tmp_path / "my repo"
    save_settings(workspace=workspace)
    assert load_settings().workspace == workspace
    assert isinstance(load_settings().workspace, Path)


def test_workspace_none_clears_it(tmp_path):
    save_settings(workspace=tmp_path)
    save_settings(workspace=None)
    assert load_settings().workspace is None


def test_endpoint_env_names_the_three_lab_variables():
    settings = Settings(base_url="http://b/v1", api_key="k", model="m")
    assert endpoint_env(settings) == {
        "LAB_BASE_URL": "http://b/v1",
        "LAB_API_KEY": "k",
        "LAB_MODEL": "m",
    }
