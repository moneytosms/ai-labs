"""Settings: where the workspace is and which model endpoint to use."""

import json
import os
import tomllib
from dataclasses import dataclass, fields
from pathlib import Path
from tempfile import mkstemp


@dataclass(frozen=True)
class Settings:
    workspace: Path | None = None  # None until the learner has set one up
    base_url: str = "http://localhost:11434/v1"  # any OpenAI-compatible endpoint
    api_key: str = ""
    model: str = "llama3.2"


ENV_NAMES = {"base_url": "LAB_BASE_URL", "api_key": "LAB_API_KEY", "model": "LAB_MODEL"}


def config_file() -> Path:
    """$AILABS_CONFIG_DIR/config.toml, defaulting to ~/.config/ai-labs/config.toml."""
    base = os.environ.get("AILABS_CONFIG_DIR")
    directory = Path(base) if base else Path.home() / ".config" / "ai-labs"
    return directory / "config.toml"


def _toml_string(value: str) -> str:
    # JSON escapes are valid TOML, except DEL, which TOML forbids unescaped.
    return json.dumps(value, ensure_ascii=False).replace("\x7f", "\\u007f")


def _file_values() -> dict[str, str]:
    path = config_file()
    if not path.exists():
        return {}
    data = tomllib.loads(path.read_text())
    names = {f.name for f in fields(Settings)}
    return {k: v for k, v in data.items() if k in names}


def load_settings() -> Settings:
    """File values, overridden by LAB_BASE_URL, LAB_API_KEY and LAB_MODEL when set.

    A missing file means defaults.
    """
    values = _file_values()
    for name, env in ENV_NAMES.items():
        if env in os.environ:
            values[name] = os.environ[env]
    if "workspace" in values:
        values["workspace"] = Path(values["workspace"])
    return Settings(**values)


def save_settings(**changes: object) -> Settings:
    """Merge changes into the file's own values and return load_settings().

    Values that came only from the environment are never written. The file holds a key, so it is
    created with mode 0600 and replaced atomically. Raises TypeError on an unknown name.
    """
    known = {f.name for f in fields(Settings)}
    unknown = set(changes) - known
    if unknown:
        raise TypeError(f"unknown setting: {', '.join(sorted(unknown))}")
    values = _file_values()
    for name, value in changes.items():
        values[name] = str(value) if value is not None else None
    values = {k: v for k, v in values.items() if v is not None}

    path = config_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "".join(f"{k} = {_toml_string(v)}\n" for k, v in values.items())
    fd, tmp = mkstemp(dir=path.parent, prefix=".config-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return load_settings()


def endpoint_env(settings: Settings) -> dict[str, str]:
    """LAB_BASE_URL, LAB_API_KEY and LAB_MODEL, for running learner code against a real model."""
    return {
        "LAB_BASE_URL": settings.base_url,
        "LAB_API_KEY": settings.api_key,
        "LAB_MODEL": settings.model,
    }
