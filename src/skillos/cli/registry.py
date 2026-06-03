import click
from pathlib import Path
import yaml
from skillos.db.session import DBSession
from skillos.registry.repository import RegistryRepository
from skillos.schemas.s3_models import SkillDefinition


def _get_repo(db_path: str) -> RegistryRepository:
    return RegistryRepository(DBSession(db_path=db_path))


@click.group("registry")
def registry_group():
    """Manage the skill registry."""
    pass


@registry_group.command("add")
@click.argument("path", type=click.Path(exists=True, path_type=Path))
@click.option("--db", default="skill_registry.db", show_default=True)
def registry_add(path: Path, db: str):
    """Register a skill YAML file into the registry."""
    raw_text = path.read_text(encoding="utf-8")
    raw = yaml.safe_load(raw_text)
    skill = SkillDefinition(**raw)
    repo = _get_repo(db)
    try:
        repo.register_skill(skill, raw_text)
        click.echo(f"[OK] Registered: {skill.meta.id} v{skill.meta.version}")
    except ValueError as e:
        click.echo(f"[FAIL] {e}", err=True)
        raise click.exceptions.Exit(1)


@registry_group.command("list")
@click.option("--db", default="skill_registry.db", show_default=True)
def registry_list(db: str):
    """List all registered skills."""
    repo = _get_repo(db)
    skills = repo.list_skills()
    if not skills:
        click.echo("No skills registered.")
        return
    for s in skills:
        click.echo(f"  {s['skill_id']:30s}  v{s['current_version']:<12s}  {s['hash'][:12]}...")


@registry_group.command("get")
@click.argument("skill_id")
@click.option("--version", default=None)
@click.option("--db", default="skill_registry.db", show_default=True)
def registry_get(skill_id: str, version: str, db: str):
    """Retrieve a skill from the registry."""
    repo = _get_repo(db)
    skill = repo.get_skill(skill_id, version)
    if skill:
        click.echo(f"[OK] {skill.meta.id} v{skill.meta.version} by {skill.meta.author}")
    else:
        click.echo(f"[NOT FOUND] {skill_id}", err=True)
        raise click.exceptions.Exit(1)
