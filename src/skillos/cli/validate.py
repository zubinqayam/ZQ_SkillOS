import click
from pathlib import Path
from skillos.validator.schema_gate import SchemaGate
from skillos.validator.security_gate import SecurityGate


@click.command("validate")
@click.argument("path", type=click.Path(exists=True, path_type=Path))
def validate_cmd(path: Path):
    """Run Stage 1 (schema) and Stage 2 (security) validation on a skill."""
    schema_gate = SchemaGate()
    security_gate = SecurityGate()

    schema_result = schema_gate.check(path)
    security_result = security_gate.check(path)

    for result in [schema_result, security_result]:
        icon = "[PASS]" if result.status.value == "PASS" else "[FAIL]"
        click.echo(f"{icon} {result.gate_name}: {result.reason or ', '.join(result.details)}")

    if any(r.status.value == "FAIL" for r in [schema_result, security_result]):
        raise click.exceptions.Exit(1)
