import click
from skillos.db.session import DBSession


@click.group("init")
def init_group():
    """Initialise SkillOS resources."""
    pass


@init_group.command("db")
@click.option("--path", default="skill_registry.db", show_default=True, help="SQLite database path")
def init_db(path: str):
    """Create and initialise the SQLite skill registry database."""
    DBSession(db_path=path)
    click.echo(f"[OK] Registry database initialised at: {path}")
