"""
Unit tests for hermes.tools.computer_use module.
"""

from pathlib import Path
import pytest
from hermes.tools.computer_use import execute_command


def test_execute_command_success():
    res = execute_command("echo hello")
    assert res["success"] is True
    assert res["returncode"] == 0
    assert "hello" in res["stdout"]


def test_execute_command_with_cwd(tmp_path):
    res = execute_command("pwd", cwd=tmp_path)
    assert res["success"] is True
    assert str(tmp_path.resolve()) in res["stdout"].strip()


def test_execute_command_failure():
    res = execute_command("non_existent_cmd_xyz_123")
    assert res["success"] is False
    assert res["returncode"] != 0


def test_execute_command_empty():
    res = execute_command("")
    assert res["success"] is False
    assert res["returncode"] != 0
    assert "Error" in res["stderr"]
