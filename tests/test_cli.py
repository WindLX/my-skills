from pathlib import Path

from typer.testing import CliRunner

from my_skills.cli import app


runner = CliRunner()


def test_list_shows_bundled_skills(tmp_path: Path) -> None:
    result = runner.invoke(app, ["list", "--target", str(tmp_path)])
    assert result.exit_code == 0
    assert "pi-deepseek-book-translation" in result.stdout
    assert "write-technical-literature-review" in result.stdout
    assert "missing" in result.stdout


def test_install_and_remove_round_trip(tmp_path: Path) -> None:
    name = "write-technical-literature-review"
    installed = runner.invoke(app, ["install", name, "--target", str(tmp_path)])
    assert installed.exit_code == 0, installed.output
    assert (tmp_path / name / "SKILL.md").is_file()

    status = runner.invoke(app, ["list", "--target", str(tmp_path)])
    assert status.exit_code == 0
    assert "installed" in status.stdout

    removed = runner.invoke(app, ["remove", name, "--target", str(tmp_path)])
    assert removed.exit_code == 0, removed.output
    assert not (tmp_path / name).exists()
    assert list((tmp_path / ".skill-manager-backups").glob(f"*/*{name}"))


def test_modified_install_requires_force_and_is_backed_up(tmp_path: Path) -> None:
    name = "pi-deepseek-book-translation"
    assert runner.invoke(app, ["install", name, "-t", str(tmp_path)]).exit_code == 0
    (tmp_path / name / "local-note.txt").write_text("keep me", encoding="utf-8")

    refused = runner.invoke(app, ["install", name, "-t", str(tmp_path)])
    assert refused.exit_code == 2
    assert "use --force" in refused.output

    forced = runner.invoke(app, ["install", name, "-t", str(tmp_path), "--force"])
    assert forced.exit_code == 0, forced.output
    notes = list((tmp_path / ".skill-manager-backups").glob("*/pi-deepseek-book-translation/local-note.txt"))
    assert len(notes) == 1
    assert notes[0].read_text(encoding="utf-8") == "keep me"


def test_link_mode(tmp_path: Path) -> None:
    name = "pi-deepseek-book-translation"
    result = runner.invoke(app, ["install", name, "-t", str(tmp_path), "--link"])
    assert result.exit_code == 0, result.output
    assert (tmp_path / name).is_symlink()
