from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from my_skills.catalog import (
    SkillManagerError,
    catalog,
    catalog_path,
    default_target,
    install as install_skill,
    remove as remove_skill,
    select_skills,
    state,
)

app = typer.Typer(
    name="my-skills",
    help="Install and manage the personal Codex skill catalog.",
    no_args_is_help=True,
)

TargetOption = Annotated[
    Path,
    typer.Option(
        "--target",
        "-t",
        help="Skills installation folder.",
        file_okay=False,
        dir_okay=True,
        resolve_path=True,
    ),
]


def _fail(error: SkillManagerError) -> None:
    typer.secho(f"Error: {error}", fg=typer.colors.RED, err=True)
    raise typer.Exit(2)


@app.command("list")
def list_catalog(
    target: TargetOption = default_target(),
) -> None:
    """List catalog skills and their state in TARGET."""
    typer.echo(f"Catalog: {catalog_path()}")
    typer.echo(f"Target:  {target}")
    for skill in catalog().values():
        typer.echo(f"{skill.name:<38} {state(skill, target):<10} {skill.description}")


@app.command()
def install(
    names: Annotated[list[str] | None, typer.Argument(help="Skill names to install.")] = None,
    target: TargetOption = default_target(),
    install_all: Annotated[
        bool, typer.Option("--all", help="Install every skill in the catalog.")
    ] = False,
    force: Annotated[
        bool,
        typer.Option("--force", help="Back up and replace a differing destination."),
    ] = False,
    link: Annotated[
        bool,
        typer.Option("--link", help="Create symlinks instead of copied installations."),
    ] = False,
) -> None:
    """Install one or more catalog skills into TARGET."""
    try:
        selected = select_skills(names or [], install_all)
        for skill in selected:
            typer.echo(install_skill(skill, target, force=force, link=link))
    except SkillManagerError as error:
        _fail(error)


@app.command()
def remove(
    names: Annotated[list[str] | None, typer.Argument(help="Skill names to remove.")] = None,
    target: TargetOption = default_target(),
    remove_all: Annotated[
        bool, typer.Option("--all", help="Remove every catalog skill from TARGET.")
    ] = False,
    force: Annotated[
        bool,
        typer.Option("--force", help="Back up and remove a modified installation."),
    ] = False,
) -> None:
    """Remove managed skills from TARGET, retaining recoverable backups."""
    try:
        selected = select_skills(names or [], remove_all)
        for skill in selected:
            typer.echo(remove_skill(skill, target, force=force))
    except SkillManagerError as error:
        _fail(error)


@app.command()
def path() -> None:
    """Print the source catalog folder."""
    typer.echo(catalog_path())


if __name__ == "__main__":
    app()
