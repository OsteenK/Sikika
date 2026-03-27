"""Configuration management for Sikika."""

from pathlib import Path
from typing import Any

import yaml

CONFIG_DIR = Path.home() / ".sikika"
CONFIG_FILE = CONFIG_DIR / "config.yaml"

DEFAULT_CONFIG: dict[str, Any] = {
    "scan": {
        "default_duration": 10,
        "default_profile": "standard",
    },
    "display": {
        "show_unknown": True,
        "sort_by": "rssi",
    },
}


def ensure_config_dir() -> Path:
    """Create the ~/.sikika directory if it doesn't exist.

    Returns:
        Path to the config directory.
    """
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    return CONFIG_DIR


def load_config() -> dict[str, Any]:
    """Load configuration from ~/.sikika/config.yaml.

    Returns a merged dict with defaults filled in for any missing keys.

    Returns:
        Configuration dictionary.
    """
    config = _deep_copy_dict(DEFAULT_CONFIG)

    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE) as f:
                user_config = yaml.safe_load(f) or {}
            config = _deep_merge(config, user_config)
        except (yaml.YAMLError, OSError):
            pass

    return config


def save_config(config: dict[str, Any]) -> None:
    """Save configuration to ~/.sikika/config.yaml.

    Args:
        config: Configuration dictionary to save.
    """
    ensure_config_dir()
    with open(CONFIG_FILE, "w") as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)


def get_default_duration() -> int:
    """Get the configured default scan duration in seconds.

    Returns:
        Default scan duration.
    """
    config = load_config()
    return int(config.get("scan", {}).get("default_duration", 10))


def get_default_profile() -> str:
    """Get the configured default scan profile.

    Returns:
        Default scan profile name.
    """
    config = load_config()
    return str(config.get("scan", {}).get("default_profile", "standard"))


def _deep_copy_dict(d: dict) -> dict:
    """Create a deep copy of a nested dict (without importing copy)."""
    result = {}
    for key, value in d.items():
        if isinstance(value, dict):
            result[key] = _deep_copy_dict(value)
        elif isinstance(value, list):
            result[key] = list(value)
        else:
            result[key] = value
    return result


def _deep_merge(base: dict, override: dict) -> dict:
    """Deep merge override into base dict, returning a new dict."""
    result = _deep_copy_dict(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result
