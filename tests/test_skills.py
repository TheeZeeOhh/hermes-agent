"""
Unit tests for hermes.skills.manager module.
"""

import pytest
import yaml
from pathlib import Path
from hermes.skills.manager import (
    SkillManager,
    SkillNotFoundError,
    SkillDisabledError,
)


def test_skill_manager_discovery(tmp_path):
    skills_dir = tmp_path / "skills"
    skills_dir.mkdir(parents=True, exist_ok=True)

    # Create dummy skill dir 1 with manifest
    skill1_dir = skills_dir / "test_skill_1"
    skill1_dir.mkdir()
    manifest = {
        "name": "test_skill_1",
        "description": "Test skill 1 description",
        "version": "1.0.0",
        "entrypoint": "main.py",
        "enabled": True,
    }
    with open(skill1_dir / "skill.yaml", "w", encoding="utf-8") as f:
        yaml.safe_dump(manifest, f)
    with open(skill1_dir / "main.py", "w", encoding="utf-8") as f:
        f.write('print("Skill 1 output")\n')

    # Create dummy skill dir 2 without manifest but with main.py
    skill2_dir = skills_dir / "test_skill_2"
    skill2_dir.mkdir()
    with open(skill2_dir / "main.py", "w", encoding="utf-8") as f:
        f.write('print("Skill 2 output")\n')

    sm = SkillManager(config_dir=tmp_path / "conf", skills_dir=skills_dir)
    skills = sm.list_skills()
    assert len(skills) == 2
    names = [s.name for s in skills]
    assert "test_skill_1" in names
    assert "test_skill_2" in names


def test_skill_manager_run_success(tmp_path):
    skills_dir = tmp_path / "skills"
    skill_dir = skills_dir / "echo_skill"
    skill_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "name": "echo_skill",
        "description": "Echoes arguments",
        "entrypoint": "main.py",
        "enabled": True,
    }
    with open(skill_dir / "skill.yaml", "w", encoding="utf-8") as f:
        yaml.safe_dump(manifest, f)
    with open(skill_dir / "main.py", "w", encoding="utf-8") as f:
        f.write('import sys; print(" ".join(sys.argv[1:]))\n')

    sm = SkillManager(config_dir=tmp_path / "conf", skills_dir=skills_dir)
    res = sm.run_skill("echo_skill", ["hello", "hermes"])
    assert res.success is True
    assert res.returncode == 0
    assert "hello hermes" in res.stdout


def test_skill_manager_disabled_skill(tmp_path):
    skills_dir = tmp_path / "skills"
    skill_dir = skills_dir / "disabled_tool"
    skill_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "name": "disabled_tool",
        "description": "Disabled tool",
        "entrypoint": "main.py",
        "enabled": False,
    }
    with open(skill_dir / "skill.yaml", "w", encoding="utf-8") as f:
        yaml.safe_dump(manifest, f)

    sm = SkillManager(config_dir=tmp_path / "conf", skills_dir=skills_dir)
    with pytest.raises(SkillDisabledError):
        sm.run_skill("disabled_tool")


def test_skill_manager_not_found(tmp_path):
    sm = SkillManager(config_dir=tmp_path / "conf", skills_dir=tmp_path / "skills")
    with pytest.raises(SkillNotFoundError):
        sm.get_skill("non_existent")


def test_skill_manager_manage_actions(tmp_path):
    skills_dir = tmp_path / "skills"
    sm = SkillManager(config_dir=tmp_path / "conf", skills_dir=skills_dir)

    # Add skill
    add_res = sm.manage_skill("add", "my_new_skill", description="Brand new skill")
    assert add_res["status"] == "ok"
    assert "my_new_skill" in sm.skills

    # Disable skill
    dis_res = sm.manage_skill("disable", "my_new_skill")
    assert dis_res["status"] == "ok"
    assert sm.get_skill("my_new_skill").enabled is False

    # Enable skill
    en_res = sm.manage_skill("enable", "my_new_skill")
    assert en_res["status"] == "ok"
    assert sm.get_skill("my_new_skill").enabled is True

    # Info skill
    info_res = sm.manage_skill("info", "my_new_skill")
    assert info_res["name"] == "my_new_skill"

    # Remove skill
    rem_res = sm.manage_skill("remove", "my_new_skill")
    assert rem_res["status"] == "ok"
    assert "my_new_skill" not in sm.skills
