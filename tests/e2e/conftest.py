"""
Shared Pytest Fixtures for Opaque-Box E2E Test Suite.
Guarantees clean environment and home directory isolation.
"""

import os
import sys
import subprocess
from pathlib import Path
import pytest


@pytest.fixture
def isolated_home(tmp_path, monkeypatch):
    """Provides an isolated HOME directory to prevent touching real ~/.hermes/."""
    home_dir = tmp_path / "home"
    home_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("HOME", str(home_dir))
    return home_dir


@pytest.fixture
def hermes_runner(isolated_home, tmp_path):
    """
    Helper fixture to execute hermes CLI in a subprocess with full HOME isolation.
    """
    def _run(args, cwd=None, extra_env=None):
        project_root = Path(__file__).resolve().parents[2]
        src_dir = project_root / "src"

        env = os.environ.copy()
        env["HOME"] = str(isolated_home)
        
        # Prepend src to PYTHONPATH for execution isolation
        pythonpath = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = f"{src_dir}:{pythonpath}" if pythonpath else str(src_dir)
        
        if extra_env:
            env.update(extra_env)

        work_dir = cwd or (tmp_path / "cwd")
        work_dir.mkdir(parents=True, exist_ok=True)

        # Execute hermes via python module entrypoint for reliable cross-environment testing
        cmd = [sys.executable, "-m", "hermes.cli"] + list(args)

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=str(work_dir),
            env=env,
        )
        return result, work_dir, isolated_home

    return _run
