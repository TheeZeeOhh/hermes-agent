"""
Unit tests for hermes.cli module.
"""

from click.testing import CliRunner
from hermes.cli import main
from hermes.tools.image_gen import PNG_HEADER


def test_cli_help():
    runner = CliRunner()
    result = runner.invoke(main, ["--help"])
    assert result.exit_code == 0
    assert "Hermes Agent" in result.output
    assert "list" in result.output
    assert "run" in result.output
    assert "manage" in result.output
    assert "image_gen" in result.output
    assert "computer_use" in result.output


def test_cli_version():
    runner = CliRunner()
    result = runner.invoke(main, ["--version"])
    assert result.exit_code == 0
    assert "0.1.0" in result.output


def test_cli_list(tmp_path):
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(main, ["--config-dir", str(tmp_path), "list"])
        assert result.exit_code == 0
        assert "Available Hermes Skills:" in result.output


def test_cli_image_gen(tmp_path):
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        out_file = tmp_path / "cli_out.png"
        result = runner.invoke(main, ["--config-dir", str(tmp_path), "image_gen", "a futuristic city", "-o", str(out_file)])
        assert result.exit_code == 0
        assert out_file.exists()
        with open(out_file, "rb") as f:
            header = f.read(8)
        assert header == PNG_HEADER


def test_cli_computer_use(tmp_path):
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(main, ["--config-dir", str(tmp_path), "computer_use", "echo hello"])
        assert result.exit_code == 0
        assert "hello" in result.output
