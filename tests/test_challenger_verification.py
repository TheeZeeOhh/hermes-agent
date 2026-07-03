"""
Challenger 2 Empirical Verification Test Suite.
Tests PNG magic bytes, computer_use subshells/timeouts/multiline output, and config non-overwrite invariant.
"""

import os
import stat
import tempfile
from pathlib import Path
import pytest
import yaml

from hermes.tools.image_gen import generate_image, _create_raw_png_bytes, PNG_HEADER
from hermes.tools.computer_use import execute_command
from hermes.config import ensure_config_exists, load_config, DEFAULT_CONFIG_DATA


def test_png_magic_bytes_constant():
    assert PNG_HEADER == b"\x89PNG\r\n\x1a\n"
    assert [b for b in PNG_HEADER] == [0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A]


def test_raw_png_generator_magic_bytes():
    raw_bytes = _create_raw_png_bytes("empiric prompt")
    assert raw_bytes.startswith(PNG_HEADER)
    assert b"IHDR" in raw_bytes
    assert b"IDAT" in raw_bytes
    assert b"IEND" in raw_bytes


def test_generate_image_outputs_valid_png(tmp_path):
    out_file = tmp_path / "empiric.png"
    gen_path = generate_image("a futuristic city", output_path=out_file)
    assert gen_path.exists()
    header = gen_path.read_bytes()[:8]
    assert header == PNG_HEADER


def test_generate_image_edge_cases(tmp_path):
    for prompt, filename in [("", "empty.png"), ("🚀 Afro-Futurist", "unicode.png"), ("x" * 1000, "long.png")]:
        p = generate_image(prompt, tmp_path / filename)
        assert p.read_bytes()[:8] == PNG_HEADER


def test_computer_use_subshells():
    cmd = '( ( echo "subshell_1" && ( echo "subshell_2" | cat ) ) )'
    res = execute_command(cmd)
    assert res["success"] is True
    assert "subshell_1" in res["stdout"]
    assert "subshell_2" in res["stdout"]


def test_computer_use_substitution_and_env():
    cmd = 'FOO="hermes_val"; echo $(($(echo 20) + $(echo 22))) "$FOO"'
    res = execute_command(cmd)
    assert res["success"] is True
    assert "42 hermes_val" in res["stdout"].strip()


def test_computer_use_timeout():
    res = execute_command("sleep 5", timeout=1)
    assert res["success"] is False
    assert res["returncode"] == -1
    assert "timed out" in res["stderr"]


def test_computer_use_multiline_output():
    cmd = 'python3 -c "for i in range(100): print(f\'line_{i}\')"'
    res = execute_command(cmd)
    lines = res["stdout"].strip().splitlines()
    assert res["success"] is True
    assert len(lines) == 100
    assert lines[0] == "line_0"
    assert lines[-1] == "line_99"


def test_computer_use_stdout_stderr_mixed():
    cmd = 'echo "out_line" && echo "err_line" >&2'
    res = execute_command(cmd)
    assert res["success"] is True
    assert "out_line" in res["stdout"]
    assert "err_line" in res["stderr"]


def test_config_non_overwrite_existing_file(tmp_path):
    cfg_dir = tmp_path / ".hermes"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    cfg_file = cfg_dir / "config.yaml"
    custom_text = "version: '99.0'\ncustom_setting: 'do_not_overwrite'\n"
    cfg_file.write_text(custom_text, encoding="utf-8")

    res_path = ensure_config_exists(config_dir=cfg_dir)
    assert res_path == cfg_file.resolve()
    assert cfg_file.read_text(encoding="utf-8") == custom_text

    loaded = load_config(config_dir=cfg_dir)
    assert loaded["version"] == "99.0"
    assert loaded["custom_setting"] == "do_not_overwrite"
    assert cfg_file.read_text(encoding="utf-8") == custom_text


def test_config_non_overwrite_corrupt_yaml(tmp_path):
    cfg_dir = tmp_path / ".hermes"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    cfg_file = cfg_dir / "config.yaml"
    corrupt_text = "invalid: [yaml: {structure"
    cfg_file.write_text(corrupt_text, encoding="utf-8")

    ensure_config_exists(config_dir=cfg_dir)
    assert cfg_file.read_text(encoding="utf-8") == corrupt_text

    loaded = load_config(config_dir=cfg_dir)
    assert loaded["version"] == "1.0"
    assert cfg_file.read_text(encoding="utf-8") == corrupt_text


def test_config_non_overwrite_empty_file(tmp_path):
    cfg_dir = tmp_path / ".hermes"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    cfg_file = cfg_dir / "config.yaml"
    cfg_file.touch()

    ensure_config_exists(config_dir=cfg_dir)
    assert cfg_file.stat().st_size == 0


def test_config_non_overwrite_readonly(tmp_path):
    cfg_dir = tmp_path / ".hermes"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    cfg_file = cfg_dir / "config.yaml"
    cfg_file.write_text("readonly: true\n", encoding="utf-8")
    cfg_file.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)

    ensure_config_exists(config_dir=cfg_dir)
    assert cfg_file.read_text(encoding="utf-8") == "readonly: true\n"
