"""
Hermes Agent - Command Line Interface (CLI) Entry Point
Provides click-based subcommand routing, automated config check, and tool execution.
"""

import sys
import json
from pathlib import Path
import click

from hermes import __version__
from hermes.config import ensure_config_exists, load_config
from hermes.skills.manager import SkillManager, SkillNotFoundError, SkillDisabledError
from hermes.tools.image_gen import generate_image
from hermes.tools.computer_use import execute_command


@click.group(invoke_without_command=False, context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(version=__version__, prog_name="hermes")
@click.option("--config-dir", "config_dir", default="~/.hermes", help="Custom configuration directory")
@click.pass_context
def main(ctx: click.Context, config_dir: str):
    """Hermes Agent - Developer Tooling & AI Assistance CLI."""
    ctx.ensure_object(dict)
    actual_config_path = ensure_config_exists(config_dir=config_dir)
    ctx.obj["config_dir"] = config_dir
    ctx.obj["config_path"] = actual_config_path
    ctx.obj["config"] = load_config(config_dir=config_dir)
    ctx.obj["skill_manager"] = SkillManager(config_dir=config_dir)


@main.command("list")
@click.option("--all", "-a", "show_all", is_flag=True, help="Show all skills including disabled.")
@click.option("--json", "as_json", is_flag=True, help="Output skills list as JSON.")
@click.pass_context
def list_skills_cmd(ctx: click.Context, show_all: bool, as_json: bool):
    """List available Hermes skills."""
    sm: SkillManager = ctx.obj["skill_manager"]
    skills = sm.list_skills(show_disabled=show_all)

    if as_json:
        skills_data = [
            {
                "name": s.name,
                "description": s.description,
                "version": s.version,
                "enabled": s.enabled,
                "entrypoint": s.entrypoint,
            }
            for s in skills
        ]
        click.echo(json.dumps(skills_data, indent=2))
        return

    click.echo("Available Hermes Skills:")
    click.echo("-" * 50)
    if not skills:
        click.echo("  (No skills currently registered)")
    else:
        for s in skills:
            status = "ENABLED" if s.enabled else "DISABLED"
            click.echo(f"* {s.name} (v{s.version}) [{status}]")
            click.echo(f"  {s.description}")
    click.echo("-" * 50)


@main.command("run")
@click.argument("skill_name")
@click.argument("args", nargs=-1)
@click.pass_context
def run_skill_cmd(ctx: click.Context, skill_name: str, args: tuple):
    """Run a specific Hermes skill."""
    sm: SkillManager = ctx.obj["skill_manager"]
    try:
        res = sm.run_skill(skill_name, list(args))
        if res.stdout:
            click.echo(res.stdout, nl=False)
        if res.stderr:
            click.echo(res.stderr, err=True, nl=False)
        sys.exit(res.returncode)
    except (SkillNotFoundError, SkillDisabledError) as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Unexpected error running skill '{skill_name}': {e}", err=True)
        sys.exit(1)


@main.command("manage")
@click.argument("action", type=click.Choice(["add", "remove", "delete", "list", "enable", "disable", "info", "inspect"], case_sensitive=False))
@click.argument("args", nargs=-1)
@click.pass_context
def manage_cmd(ctx: click.Context, action: str, args: tuple):
    """Manage skills (add, remove, enable, disable, info, list)."""
    sm: SkillManager = ctx.obj["skill_manager"]
    target = args[0] if args else ""
    try:
        res = sm.manage_skill(action, target)
        if "message" in res:
            click.echo(res["message"])
        elif action in ("info", "inspect"):
            click.echo(json.dumps(res, indent=2))
        elif action == "list":
            click.echo(f"Registered skills: {', '.join(res.get('skills', []))}")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@main.command("image_gen")
@click.argument("prompt")
@click.option("-o", "--output", default="output.png", help="Output PNG file path")
@click.pass_context
def image_gen_cmd(ctx: click.Context, prompt: str, output: str):
    """Generate a PNG image from a prompt."""
    out_path = generate_image(prompt, output)
    click.echo(f"Image generated successfully: {out_path}")


@main.command("computer_use")
@click.argument("command")
@click.pass_context
def computer_use_cmd(ctx: click.Context, command: str):
    """Execute safe sandboxed shell command."""
    res = execute_command(command)
    if res["stdout"]:
        click.echo(res["stdout"], nl=False)
    if res["stderr"]:
        click.echo(res["stderr"], err=True, nl=False)
    sys.exit(res["returncode"])


if __name__ == "__main__":
    main()
