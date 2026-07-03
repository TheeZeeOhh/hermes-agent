"""
Tier 2: Configuration & Environment Persistence Invariant E2E Tests (R3).
"""

import yaml
from pathlib import Path
import pytest


def test_config_first_run_creation(hermes_runner, isolated_home):
    """
    Verify that on first run in a fresh environment, ~/.hermes/ directory
    and ~/.hermes/config.yaml file are automatically created.
    """
    hermes_dir = isolated_home / ".hermes"
    config_file = hermes_dir / "config.yaml"

    assert not hermes_dir.exists()
    assert not config_file.exists()

    # Run hermes CLI command
    result, _, _ = hermes_runner(["--help"])
    assert result.returncode == 0

    # Verify directory and config file creation
    assert hermes_dir.exists()
    assert config_file.exists()

    with open(config_file, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    assert data["version"] == "1.0"
    assert "tools" in data


def test_config_strict_non_overwrite(hermes_runner, isolated_home):
    """
    Verify that existing ~/.hermes/config.yaml is STRICTLY preserved without overwrite.
    """
    hermes_dir = isolated_home / ".hermes"
    hermes_dir.mkdir(parents=True, exist_ok=True)
    config_file = hermes_dir / "config.yaml"

    custom_data = {
        "version": "42.0",
        "custom_key": "user_protected_secret",
        "tools": {"custom": True},
    }
    with open(config_file, "w", encoding="utf-8") as f:
        yaml.safe_dump(custom_data, f)

    # Invoke CLI multiple times
    result1, _, _ = hermes_runner(["list"])
    assert result1.returncode == 0

    result2, _, _ = hermes_runner(["image_gen", "test prompt"])
    assert result2.returncode == 0

    # Read back config file to ensure NO modification occurred
    with open(config_file, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    assert data["version"] == "42.0"
    assert data["custom_key"] == "user_protected_secret"
    assert data["tools"] == {"custom": True}
