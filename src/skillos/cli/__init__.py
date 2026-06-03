import click
from skillos.cli.init import init_group
from skillos.cli.lint import lint_cmd
from skillos.cli.validate import validate_cmd
from skillos.cli.registry import registry_group


@click.group()
def main():
    """ZQ SkillOS CLI — Sprint 0"""
    pass


main.add_command(init_group)
main.add_command(lint_cmd)
main.add_command(validate_cmd)
main.add_command(registry_group)
