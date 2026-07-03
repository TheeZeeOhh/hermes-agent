"""
Tier 1: Opaque-Box E2E Smoke & CLI Entrypoint Contract Tests (R1).
"""

import pytest


def test_hermes_help(hermes_runner):
    """Verify hermes --help returns exit code 0 and lists usage & subcommands."""
    result, _, _ = hermes_runner(["--help"])
    assert result.returncode == 0
    stdout = result.stdout
    assert "Usage:" in stdout or "usage:" in stdout or "Hermes Agent" in stdout
    assert "list" in stdout
    assert "run" in stdout
    assert "manage" in stdout
    assert "image_gen" in stdout
    assert "computer_use" in stdout


def test_hermes_version(hermes_runner):
    """Verify hermes --version returns 0 and displays version."""
    result, _, _ = hermes_runner(["--version"])
    assert result.returncode == 0
    assert "0.1.0" in result.stdout


def test_hermes_unknown_subcommand(hermes_runner):
    """Verify running unknown subcommand returns non-zero exit code."""
    result, _, _ = hermes_runner(["non_existent_command_xyz"])
    assert result.returncode != 0
    assert "Error:" in result.stderr or "No such command" in result.stderr
