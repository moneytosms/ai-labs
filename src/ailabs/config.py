"""Settings: where the workspace is and which model endpoint to use."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    workspace: Path | None = None  # None until the learner has set one up
    base_url: str = "http://localhost:11434/v1"  # any OpenAI-compatible endpoint
    api_key: str = ""
    model: str = "llama3.2"


def config_file() -> Path:
    """$AILABS_CONFIG_DIR/config.toml, defaulting to ~/.config/ai-labs/config.toml."""
    raise NotImplementedError


def load_settings() -> Settings:
    """File values, overridden by LAB_BASE_URL, LAB_API_KEY and LAB_MODEL when set.

    A missing file means defaults.
    """
    raise NotImplementedError


def save_settings(**changes: object) -> Settings:
    """Merge changes into the file's own values and return load_settings().

    Values that came only from the environment are never written. The file holds a key, so it is
    created with mode 0600 and replaced atomically. Raises TypeError on an unknown name.
    """
    raise NotImplementedError


def endpoint_env(settings: Settings) -> dict[str, str]:
    """LAB_BASE_URL, LAB_API_KEY and LAB_MODEL, for running learner code against a real model."""
    raise NotImplementedError
