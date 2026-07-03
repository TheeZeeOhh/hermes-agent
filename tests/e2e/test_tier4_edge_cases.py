"""
Tier 4: Edge Cases, Isolation & Subshell Robustness E2E Tests.
"""

import pytest


def test_computer_use_escaping_and_quotes(hermes_runner):
    """Verify computer_use handles special characters and quotes without breaking."""
    cmd = 'echo "hello \'hermes\' $HOME"'
    result, _, isolated_home = hermes_runner(["computer_use", cmd])
    assert result.returncode == 0
    assert "hello 'hermes'" in result.stdout
    assert str(isolated_home) in result.stdout


def test_computer_use_failing_command(hermes_runner):
    """Verify computer_use relays non-zero exit codes for failing shell commands."""
    result, _, _ = hermes_runner(["computer_use", "exit 42"])
    assert result.returncode == 42


def test_skills_cli_lifecycle(hermes_runner, isolated_home):
    """
    Verify full CLI skill management lifecycle: manage add -> list -> run.
    """
    # 1. Add skill
    res_add, _, _ = hermes_runner(["manage", "add", "custom_cli_skill"])
    assert res_add.returncode == 0

    # 2. List skills
    res_list, _, _ = hermes_runner(["list"])
    assert res_list.returncode == 0
    assert "custom_cli_skill" in res_list.stdout

    # 3. Run skill
    res_run, _, _ = hermes_runner(["run", "custom_cli_skill"])
    assert res_run.returncode == 0
    assert "Hello from skill custom_cli_skill" in res_run.stdout
