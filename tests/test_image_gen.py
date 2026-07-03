"""
Unit tests for hermes.tools.image_gen module.
"""

from pathlib import Path
import pytest
from hermes.tools.image_gen import generate_image, PNG_HEADER


def test_generate_image_creates_valid_png(tmp_path):
    output_png = tmp_path / "test_output.png"
    prompt = "a futuristic city"

    result_path = generate_image(prompt, output_path=output_png)

    assert result_path.exists()
    assert result_path == output_png.resolve()
    assert output_png.stat().st_size > 0

    with open(output_png, "rb") as f:
        header = f.read(8)
    assert header == PNG_HEADER


def test_generate_image_default_output(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    prompt = "cyberpunk alley"

    result_path = generate_image(prompt)

    assert result_path.name == "output.png"
    assert result_path.exists()
    assert result_path.stat().st_size > 0

    with open(result_path, "rb") as f:
        header = f.read(8)
    assert header == PNG_HEADER
