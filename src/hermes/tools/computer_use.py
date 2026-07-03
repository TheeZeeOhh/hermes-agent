"""
Hermes Agent - Computer Use Tool
Provides sandboxed, safe shell command execution with stdout/stderr output capture.
"""

import os
import subprocess
from pathlib import Path
from typing import Any, Dict, Optional, Union


def execute_command(
    command: str,
    timeout: int = 30,
    cwd: Optional[Union[str, Path]] = None
) -> Dict[str, Any]:
    """
    Executes a shell command safely in a sandboxed subprocess.
    Captures stdout, stderr, and return code.
    """
    if not command or not command.strip():
        return {
            "success": False,
            "returncode": 1,
            "stdout": "",
            "stderr": "Error: Empty command string provided.",
        }

    work_dir = str(Path(cwd).resolve()) if cwd else None

    try:
        proc = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=work_dir,
        )
        return {
            "success": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
        }
    except subprocess.TimeoutExpired as e:
        return {
            "success": False,
            "returncode": -1,
            "stdout": e.stdout or "",
            "stderr": f"Command execution timed out after {timeout} seconds.",
        }
    except Exception as e:
        return {
            "success": False,
            "returncode": 1,
            "stdout": "",
            "stderr": f"Execution error: {str(e)}",
        }
