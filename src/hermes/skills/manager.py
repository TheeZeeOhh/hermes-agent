"""
Hermes Agent - Skill Manager Subsystem
Provides local skill discovery, metadata management, lifecycle state control, and safe execution isolation.
"""

import os
import sys
import time
import yaml
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from hermes.config import ensure_config_exists, load_config, DEFAULT_CONFIG_DIR


class SkillError(Exception):
    """Base exception for skill subsystem errors."""
    pass


class SkillNotFoundError(SkillError):
    """Raised when requested skill does not exist."""
    pass


class SkillDisabledError(SkillError):
    """Raised when attempting to execute a disabled skill."""
    pass


class SkillConfigError(SkillError):
    """Raised on invalid skill configuration or manifest."""
    pass


@dataclass
class Skill:
    """Skill definition container."""
    name: str
    description: str
    version: str = "0.1.0"
    path: Optional[Path] = None
    entrypoint: str = "main.py"
    enabled: bool = True
    author: str = "unknown"
    tags: List[str] = field(default_factory=list)
    env: Dict[str, str] = field(default_factory=dict)
    timeout: int = 300


@dataclass
class SkillExecutionResult:
    """Skill execution output and metrics container."""
    skill_name: str
    success: bool
    returncode: int
    stdout: str
    stderr: str
    execution_time: float


class SkillManager:
    """Manages skill discovery, state, configuration, and subprocess execution."""

    def __init__(
        self,
        config_dir: Union[str, Path] = DEFAULT_CONFIG_DIR,
        skills_dir: Optional[Union[str, Path]] = None
    ):
        self.config_dir = Path(config_dir).expanduser().resolve() if config_dir else Path.home() / ".hermes"
        self.config_path = ensure_config_exists(config_dir=self.config_dir)
        self.config = load_config(config_dir=self.config_dir)
        
        if skills_dir:
            self.skills_dir = Path(skills_dir).expanduser().resolve()
        else:
            conf_skills_dir = self.config.get("skills_dir", "~/.hermes/skills")
            self.skills_dir = Path(conf_skills_dir).expanduser().resolve()
            
        self.skills: Dict[str, Skill] = {}
        self.reload()

    def reload(self) -> None:
        """Reload skill registry from storage directory and config."""
        self.skills.clear()
        self._ensure_skills_dir()
        self._discover_directory_skills()
        self._discover_config_skills()

    def _ensure_skills_dir(self) -> None:
        """Ensure ~/.hermes/skills directory exists."""
        self.skills_dir.mkdir(parents=True, exist_ok=True)

    def _discover_directory_skills(self) -> None:
        """Discover skills in the skills directory."""
        if not self.skills_dir.exists():
            return

        for item in self.skills_dir.iterdir():
            if item.is_dir():
                manifest_path = item / "skill.yaml"
                if manifest_path.exists():
                    try:
                        with open(manifest_path, "r", encoding="utf-8") as f:
                            data = yaml.safe_load(f) or {}
                        skill = Skill(
                            name=data.get("name", item.name),
                            description=data.get("description", f"Skill {item.name}"),
                            version=str(data.get("version", "0.1.0")),
                            path=item,
                            entrypoint=data.get("entrypoint", "main.py"),
                            enabled=bool(data.get("enabled", True)),
                            author=data.get("author", "unknown"),
                            tags=data.get("tags", []),
                            env=data.get("env", {}),
                            timeout=int(data.get("timeout", 300)),
                        )
                        self.skills[skill.name] = skill
                    except Exception as e:
                        print(f"Warning: Failed to parse manifest at {manifest_path}: {e}", file=sys.stderr)
                else:
                    entry = "main.py" if (item / "main.py").exists() else ("run.sh" if (item / "run.sh").exists() else None)
                    if entry:
                        self.skills[item.name] = Skill(
                            name=item.name,
                            description=f"Local skill directory {item.name}",
                            path=item,
                            entrypoint=entry,
                        )

    def _discover_config_skills(self) -> None:
        """Discover and merge skills registered in config.yaml."""
        config_skills = self.config.get("skills", {})
        if isinstance(config_skills, dict):
            for name, data in config_skills.items():
                if isinstance(data, dict):
                    skill_path = Path(data.get("path")).expanduser().resolve() if data.get("path") else None
                    existing = self.skills.get(name)
                    if existing:
                        existing.enabled = data.get("enabled", existing.enabled)
                        if "env" in data and isinstance(data["env"], dict):
                            existing.env.update(data["env"])
                    else:
                        self.skills[name] = Skill(
                            name=name,
                            description=data.get("description", f"Config-defined skill {name}"),
                            version=str(data.get("version", "0.1.0")),
                            path=skill_path,
                            entrypoint=data.get("entrypoint", "main.py"),
                            enabled=bool(data.get("enabled", True)),
                            author=data.get("author", "unknown"),
                            tags=data.get("tags", []),
                            env=data.get("env", {}),
                            timeout=int(data.get("timeout", 300)),
                        )

    def list_skills(self, show_disabled: bool = False) -> List[Skill]:
        """Return list of discovered skills."""
        if show_disabled:
            return list(self.skills.values())
        return [s for s in self.skills.values() if s.enabled]

    def get_skill(self, name: str) -> Skill:
        """Retrieve a skill by name or raise SkillNotFoundError."""
        if name not in self.skills:
            raise SkillNotFoundError(f"Skill '{name}' is not registered.")
        return self.skills[name]

    def run_skill(
        self,
        name: str,
        args: Optional[List[str]] = None,
        env_overrides: Optional[Dict[str, str]] = None
    ) -> SkillExecutionResult:
        """Execute a skill safely in an isolated subprocess."""
        skill = self.get_skill(name)
        if not skill.enabled:
            raise SkillDisabledError(f"Skill '{name}' is disabled.")

        args = args or []
        env = dict(os.environ)
        env.update(skill.env)
        if env_overrides:
            env.update(env_overrides)

        # Build execution command
        if skill.path and (skill.path / skill.entrypoint).exists():
            entry_path = skill.path / skill.entrypoint
            if skill.entrypoint.endswith(".py"):
                cmd = [sys.executable, str(entry_path)] + args
            elif skill.entrypoint.endswith(".sh"):
                cmd = ["bash", str(entry_path)] + args
            else:
                cmd = [str(entry_path)] + args
        elif skill.entrypoint.endswith(".py"):
            cmd = [sys.executable, skill.entrypoint] + args
        elif skill.entrypoint.endswith(".sh"):
            cmd = ["bash", skill.entrypoint] + args
        else:
            cmd = skill.entrypoint.split() + args

        start_time = time.time()
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(skill.path) if skill.path else None,
                env=env,
                capture_output=True,
                text=True,
                timeout=skill.timeout,
            )
            duration = time.time() - start_time
            return SkillExecutionResult(
                skill_name=name,
                success=(proc.returncode == 0),
                returncode=proc.returncode,
                stdout=proc.stdout,
                stderr=proc.stderr,
                execution_time=duration,
            )
        except subprocess.TimeoutExpired as e:
            duration = time.time() - start_time
            return SkillExecutionResult(
                skill_name=name,
                success=False,
                returncode=-1,
                stdout=e.stdout or "",
                stderr=f"Skill execution timed out after {skill.timeout} seconds.",
                execution_time=duration,
            )
        except Exception as e:
            duration = time.time() - start_time
            return SkillExecutionResult(
                skill_name=name,
                success=False,
                returncode=1,
                stdout="",
                stderr=str(e),
                execution_time=duration,
            )

    def manage_skill(self, action: str, target: str, **kwargs) -> Dict[str, Any]:
        """Perform management action: 'add', 'remove', 'enable', 'disable', 'info', 'list'."""
        action = action.lower()
        if action == "enable":
            skill = self.get_skill(target)
            skill.enabled = True
            return {"status": "ok", "message": f"Skill '{target}' enabled successfully."}
        elif action == "disable":
            skill = self.get_skill(target)
            skill.enabled = False
            return {"status": "ok", "message": f"Skill '{target}' disabled successfully."}
        elif action in ("info", "inspect"):
            skill = self.get_skill(target)
            return {
                "status": "ok",
                "name": skill.name,
                "description": skill.description,
                "version": skill.version,
                "enabled": skill.enabled,
                "author": skill.author,
                "path": str(skill.path) if skill.path else None,
                "entrypoint": skill.entrypoint,
            }
        elif action in ("remove", "delete"):
            if target in self.skills:
                del self.skills[target]
                return {"status": "ok", "message": f"Skill '{target}' removed."}
            raise SkillNotFoundError(f"Skill '{target}' is not registered.")
        elif action == "add":
            desc = kwargs.get("description", f"Added skill {target}")
            entry = kwargs.get("entrypoint", "main.py")
            skill_dir = self.skills_dir / target
            skill_dir.mkdir(parents=True, exist_ok=True)
            manifest_path = skill_dir / "skill.yaml"
            manifest_data = {
                "name": target,
                "description": desc,
                "version": "0.1.0",
                "entrypoint": entry,
                "enabled": True
            }
            with open(manifest_path, "w", encoding="utf-8") as f:
                yaml.safe_dump(manifest_data, f)
            main_py = skill_dir / entry
            if not main_py.exists() and entry.endswith(".py"):
                with open(main_py, "w", encoding="utf-8") as f:
                    f.write(f'print("Hello from skill {target}")\n')
            self.reload()
            return {"status": "ok", "message": f"Skill '{target}' added successfully."}
        elif action == "list":
            skills_list = [s.name for s in self.list_skills(show_disabled=kwargs.get("show_disabled", True))]
            return {"status": "ok", "skills": skills_list}
        else:
            raise ValueError(f"Unsupported management action '{action}'. Valid actions: enable, disable, info, remove, add, list.")
