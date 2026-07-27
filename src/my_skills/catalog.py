from __future__ import annotations

import hashlib
import os
import shutil
import tempfile
from dataclasses import dataclass
from datetime import datetime
from importlib.resources import files
from pathlib import Path


class SkillManagerError(RuntimeError):
    """A user-facing skill management error."""


@dataclass(frozen=True)
class Skill:
    name: str
    path: Path
    description: str


def catalog_path() -> Path:
    return Path(str(files("my_skills").joinpath("skills")))


def default_target() -> Path:
    codex_home = os.environ.get("CODEX_HOME")
    return Path(codex_home).expanduser() / "skills" if codex_home else Path.home() / ".codex" / "skills"


def _frontmatter_value(path: Path, key: str) -> str:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        return ""
    prefix = f"{key}:"
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if line.startswith(prefix):
            return line.removeprefix(prefix).strip()
    return ""


def catalog() -> dict[str, Skill]:
    result: dict[str, Skill] = {}
    root = catalog_path()
    for child in sorted(root.iterdir()):
        manifest = child / "SKILL.md"
        if not child.is_dir() or not manifest.is_file():
            continue
        declared_name = _frontmatter_value(manifest, "name")
        if declared_name != child.name:
            raise SkillManagerError(
                f"{manifest}: frontmatter name {declared_name!r} does not match directory {child.name!r}"
            )
        result[child.name] = Skill(
            name=child.name,
            path=child,
            description=_frontmatter_value(manifest, "description"),
        )
    return result


def select_skills(names: list[str], install_all: bool) -> list[Skill]:
    available = catalog()
    if install_all and names:
        raise SkillManagerError("Pass skill names or --all, not both.")
    if not install_all and not names:
        raise SkillManagerError("Pass at least one skill name, or use --all.")
    unknown = sorted(set(names) - set(available))
    if unknown:
        raise SkillManagerError(
            f"Unknown skill(s): {', '.join(unknown)}. Available: {', '.join(available)}"
        )
    chosen = available.values() if install_all else (available[name] for name in names)
    return list(chosen)


def _tree_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(path.rglob("*")):
        relative_path = item.relative_to(path)
        if (
            item.is_dir()
            or "__pycache__" in relative_path.parts
            or item.suffix in {".pyc", ".pyo"}
            or item.name == ".DS_Store"
        ):
            continue
        relative = relative_path.as_posix()
        digest.update(relative.encode())
        digest.update(b"\0")
        if item.is_symlink():
            digest.update(os.readlink(item).encode())
        else:
            with item.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
        digest.update(b"\0")
    return digest.hexdigest()


def state(skill: Skill, target: Path) -> str:
    destination = target / skill.name
    if not destination.exists() and not destination.is_symlink():
        return "missing"
    if destination.is_symlink():
        return "linked" if destination.resolve() == skill.path.resolve() else "modified"
    if not destination.is_dir():
        return "modified"
    return "installed" if _tree_digest(destination) == _tree_digest(skill.path) else "modified"


def _backup(destination: Path, target: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = target / ".skill-manager-backups" / stamp / destination.name
    backup.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(destination), str(backup))
    return backup


def install(skill: Skill, target: Path, *, force: bool = False, link: bool = False) -> str:
    target = target.expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)
    destination = target / skill.name
    current = state(skill, target)
    if current in {"installed", "linked"} and (not link or current == "linked"):
        return f"{skill.name}: already {current}"
    if (destination.exists() or destination.is_symlink()) and not force:
        raise SkillManagerError(
            f"{skill.name}: target exists and differs; use --force to back it up and replace it"
        )
    backup: Path | None = None
    if destination.exists() or destination.is_symlink():
        backup = _backup(destination, target)

    if link:
        destination.symlink_to(skill.path, target_is_directory=True)
    else:
        temporary = Path(tempfile.mkdtemp(prefix=f".{skill.name}-", dir=target))
        try:
            staged = temporary / skill.name
            shutil.copytree(skill.path, staged, symlinks=True)
            os.replace(staged, destination)
        finally:
            shutil.rmtree(temporary, ignore_errors=True)

    suffix = f" (backup: {backup})" if backup else ""
    mode = "linked" if link else "installed"
    return f"{skill.name}: {mode} -> {destination}{suffix}"


def remove(skill: Skill, target: Path, *, force: bool = False) -> str:
    target = target.expanduser().resolve()
    destination = target / skill.name
    current = state(skill, target)
    if current == "missing":
        return f"{skill.name}: already missing"
    if current == "modified" and not force:
        raise SkillManagerError(
            f"{skill.name}: installed copy differs; use --force to move it into backups"
        )
    backup = _backup(destination, target)
    return f"{skill.name}: removed (backup: {backup})"
