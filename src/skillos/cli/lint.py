import click
from pathlib import Path
from skillos.validator.schema_gate import SchemaGate


@click.command("lint")
@click.argument("path", type=click.Path(exists=True, path_type=Path))
def lint_cmd(path: Path):
    """Lint a skill YAML file against the S3 schema."""
    gate = SchemaGate()
    result = gate.check(path)
    if result.status.value == "PASS":
        click.echo(f"[PASS] {path.name} — schema valid")
    else:
        click.echo(f"[FAIL] {path.name} — {result.reason}", err=True)
        raise click.exceptions.Exit(1)
