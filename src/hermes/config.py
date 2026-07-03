"""
Hermes Agent - Configuration Subsystem
Guarantees safe initialization and non-destructive persistence of user settings in ~/.hermes/config.yaml.
"""

import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Union
import yaml

DEFAULT_CONFIG_DIR = "~/.hermes"
DEFAULT_CONFIG_FILE = "config.yaml"

DEFAULT_CONFIG_DATA: Dict[str, Any] = {
    "version": "1.0",
    "skills_dir": "~/.hermes/skills",
    "environment": {},
    "default_model": "ollama/llama3",
    "tools": {
        "image_gen": {
            "enabled": True,
            "default_output": "output.png"
        },
        "computer_use": {
            "enabled": True,
            "timeout": 30
        }
    }
}


def resolve_config_path(
    config_dir: Union[str, Path] = DEFAULT_CONFIG_DIR,
    config_file: Union[str, Path] = DEFAULT_CONFIG_FILE
) -> Path:
    """Resolve absolute Path for configuration file from directory and file inputs or environment."""
    # Check environment variable overrides first if defaults are passed
    env_path = os.environ.get("HERMES_CONFIG_PATH")
    if env_path and config_dir == DEFAULT_CONFIG_DIR and config_file == DEFAULT_CONFIG_FILE:
        return Path(env_path).expanduser().resolve()

    env_dir = os.environ.get("HERMES_CONFIG_DIR")
    if env_dir and config_dir == DEFAULT_CONFIG_DIR:
        config_dir = env_dir

    dir_path = Path(config_dir).expanduser()
    
    # If config_dir is already a path pointing to a yaml file, use it directly
    if str(dir_path).endswith((".yaml", ".yml")):
        return dir_path.resolve()

    file_path = Path(config_file)
    if file_path.is_absolute() or str(file_path).endswith((".yaml", ".yml")) and "/" in str(file_path):
        return file_path.expanduser().resolve()

    return (dir_path / file_path).resolve()


def ensure_config_exists(
    config_dir: Union[str, Path] = DEFAULT_CONFIG_DIR,
    config_file: Union[str, Path] = DEFAULT_CONFIG_FILE
) -> Path:
    """
    Ensures that the config directory and config.yaml exist.
    STRICT GUARANTEE: Never overwrites config.yaml or any existing file if it already exists.
    Returns the absolute Path to config.yaml.
    """
    target_path = resolve_config_path(config_dir, config_file)
    target_dir = target_path.parent

    # Ensure parent configuration directory exists
    target_dir.mkdir(parents=True, exist_ok=True)

    # Strict check: if target path already exists, DO NOT overwrite!
    if target_path.exists():
        return target_path

    # Write default config atomically with exclusive file creation mode ('x')
    try:
        with open(target_path, "x", encoding="utf-8") as f:
            yaml.safe_dump(DEFAULT_CONFIG_DATA, f, default_flow_style=False, sort_keys=False)
    except FileExistsError:
        # File was created by another process concurrently; preserve existing file
        pass

    return target_path


def load_config(
    config_dir: Union[str, Path] = DEFAULT_CONFIG_DIR,
    config_file: Union[str, Path] = DEFAULT_CONFIG_FILE
) -> Dict[str, Any]:
    """
    Loads configuration settings from config.yaml.
    Auto-initializes defaults if file does not exist.
    Guarantees existing files are preserved without overwrite.
    """
    target_path = ensure_config_exists(config_dir, config_file)
    try:
        with open(target_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            if isinstance(data, dict):
                return data
            return DEFAULT_CONFIG_DATA.copy()
    except Exception:
        # Return fallback default copy on unreadable or corrupt file without overwriting
        return DEFAULT_CONFIG_DATA.copy()


def save_config(
    config_data: Dict[str, Any],
    config_dir: Union[str, Path] = DEFAULT_CONFIG_DIR,
    config_file: Union[str, Path] = DEFAULT_CONFIG_FILE
) -> None:
    """
    Explicitly saves configuration dictionary to target config file.
    Overwrites content ONLY when explicitly invoked.
    """
    target_path = resolve_config_path(config_dir, config_file)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    with open(target_path, "w", encoding="utf-8") as f:
        yaml.safe_dump(config_data, f, default_flow_style=False, sort_keys=False)
