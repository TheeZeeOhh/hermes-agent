"""
Unit tests for hermes.config module.
"""

import os
from pathlib import Path
import pytest
import yaml
from hermes.config import ensure_config_exists, load_config, save_config, DEFAULT_CONFIG_DATA


def test_ensure_config_creates_dir_and_file(tmp_path):
    config_dir = tmp_path / ".hermes"
    assert not config_dir.exists()

    config_path = ensure_config_exists(config_dir=config_dir)
    assert config_dir.exists()
    assert config_path.exists()
    assert config_path.name == "config.yaml"

    with open(config_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    assert data["version"] == "1.0"
    assert "tools" in data


def test_ensure_config_never_overwrites_existing(tmp_path):
    config_dir = tmp_path / ".hermes"
    config_dir.mkdir(parents=True, exist_ok=True)
    custom_file = config_dir / "config.yaml"

    custom_content = {
        "version": "99.0",
        "custom_setting": "do_not_overwrite_me",
        "user_defined": True,
    }
    with open(custom_file, "w", encoding="utf-8") as f:
        yaml.safe_dump(custom_content, f)

    # Call ensure_config_exists
    res_path = ensure_config_exists(config_dir=config_dir)

    # Verify returned path is target custom file
    assert res_path == custom_file.resolve()

    # Read back content and verify it was NOT modified
    with open(custom_file, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    assert data["version"] == "99.0"
    assert data["custom_setting"] == "do_not_overwrite_me"
    assert data["user_defined"] is True
    assert "tools" not in data  # Default schema was NOT written over existing content!


def test_load_config_loads_existing(tmp_path):
    config_dir = tmp_path / ".hermes"
    config_dir.mkdir(parents=True, exist_ok=True)
    custom_file = config_dir / "config.yaml"

    custom_data = {"version": "2.0", "custom_key": "custom_val"}
    with open(custom_file, "w", encoding="utf-8") as f:
        yaml.safe_dump(custom_data, f)

    loaded = load_config(config_dir=config_dir)
    assert loaded["version"] == "2.0"
    assert loaded["custom_key"] == "custom_val"


def test_save_config(tmp_path):
    config_dir = tmp_path / ".hermes"
    new_data = {"version": "1.1", "saved": True}
    save_config(new_data, config_dir=config_dir)

    target_file = config_dir / "config.yaml"
    assert target_file.exists()
    with open(target_file, "r", encoding="utf-8") as f:
        loaded = yaml.safe_load(f)
    assert loaded["saved"] is True
