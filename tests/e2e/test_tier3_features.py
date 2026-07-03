"""
Tier 3: Core Functional Subcommand E2E Tests (R2 & R4).
"""

import os
from pathlib import Path
import pytest
from hermes.tools.image_gen import PNG_HEADER


def test_image_gen_png_output(hermes_runner, tmp_path):
    """
    Verify hermes image_gen "a futuristic city" produces a valid PNG file in CWD.
    """
    cwd = tmp_path / "img_cwd"
    cwd.mkdir(parents=True, exist_ok=True)

    result, work_dir, _ = hermes_runner(["image_gen", "a futuristic city"], cwd=cwd)

    assert result.returncode == 0
    assert "Image generated successfully" in result.stdout or "output.png" in result.stdout

    png_file = work_dir / "output.png"
    assert png_file.exists()
    assert png_file.stat().st_size > 0

    with open(png_file, "rb") as f:
        header = f.read(8)
    assert header == PNG_HEADER, "Generated file must start with valid PNG header bytes"


def test_image_gen_custom_output(hermes_runner, tmp_path):
    """
    Verify hermes image_gen with custom -o flag.
    """
    cwd = tmp_path / "img_cwd_custom"
    cwd.mkdir(parents=True, exist_ok=True)
    custom_name = "city_skyline.png"

    result, work_dir, _ = hermes_runner(["image_gen", "cyberpunk city", "-o", custom_name], cwd=cwd)

    assert result.returncode == 0
    png_file = work_dir / custom_name
    assert png_file.exists()
    assert png_file.stat().st_size > 0

    with open(png_file, "rb") as f:
        header = f.read(8)
    assert header == PNG_HEADER


def test_computer_use_echo(hermes_runner):
    """
    Verify hermes computer_use "echo hello" returns hello in stdout and exit code 0.
    """
    result, _, _ = hermes_runner(["computer_use", "echo hello"])
    assert result.returncode == 0
    assert "hello" in result.stdout


def test_computer_use_multiline_output(hermes_runner):
    """
    Verify hermes computer_use handles multiline stdout correctly.
    """
    result, _, _ = hermes_runner(["computer_use", "echo line1 && echo line2"])
    assert result.returncode == 0
    assert "line1" in result.stdout
    assert "line2" in result.stdout
