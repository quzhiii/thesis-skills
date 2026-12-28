from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path


def _load_manifest(repo_root: Path) -> dict[str, object]:
    return json.loads((repo_root / "skills-manifest.json").read_text(encoding="utf-8"))


def _slug(module_id: str) -> str:
    return f"thesis-skills-{module_id}"


def _render_skill(module: dict[str, object], entry_text: str, repo_root: Path) -> str:
    module_id = str(module["id"])
    module_type = str(module.get("type", "workflow"))
    description = f"Thesis Skills module for {module_id} ({module_type})"
    return "\n".join(
        [
            "---",
            f"name: {_slug(module_id)}",
            f"description: {description}",
            "---",
            "",
            f"Repository root: `{repo_root.as_posix()}`",
            "",
            "This skill was installed from the `thesis-skills` repository for OpenClaw.",
            "When you run commands, prefer absolute paths pointing back to the repository root above, or run from that directory.",
            "",
            entry_text.strip(),
            "",
        ]
    )


def install_openclaw_skills(
    repo_root: str | Path, target_root: str | Path
) -> list[Path]:
    repo_root = Path(repo_root).resolve()
    target_root = Path(target_root).expanduser().resolve()
    target_root.mkdir(parents=True, exist_ok=True)
    manifest = _load_manifest(repo_root)
    written: list[Path] = []
    for module in manifest.get("modules", []):
        if not isinstance(module, dict):
            continue
        entry = module.get("entry")
        module_id = module.get("id")
        if not isinstance(entry, str) or not isinstance(module_id, str):
            continue
        source = repo_root / entry
        if not source.exists():
            continue
        skill_dir = target_root / _slug(module_id)
        skill_dir.mkdir(parents=True, exist_ok=True)
        body = source.read_text(encoding="utf-8")
        skill_file = skill_dir / "SKILL.md"
        skill_file.write_text(_render_skill(module, body, repo_root), encoding="utf-8")
        written.append(skill_file)
    return written


FRONTMATTER_NAME_PATTERN = re.compile(r"^name:\s*([A-Za-z0-9][A-Za-z0-9-]*)\s*$", re.MULTILINE)


def _parse_frontmatter(skill_md: Path) -> dict[str, str]:
    text = skill_md.read_text(encoding="utf-8")
    if not text.startswith("---"):
        raise ValueError(f"{skill_md}: missing frontmatter")
    end = text.find("\n---", 3)
    if end < 0:
        raise ValueError(f"{skill_md}: unterminated frontmatter")
    block = text[3:end]
    fields: dict[str, str] = {}
    lines = block.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        index += 1
        if ":" not in line or line.startswith(" "):
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if value in {">-", ">", "|", "|-", "|+"}:
            folded: list[str] = []
            while index < len(lines) and lines[index].startswith(" "):
                folded.append(lines[index].strip())
                index += 1
            value = " ".join(part for part in folded if part)
        fields[key] = value
    return fields


def install_user_skills(
    repo_root: str | Path, target_root: str | Path
) -> list[Path]:
    """Install the three user-level skills (agentskills.io layout).

    Copies each ``skills/<name>/`` directory (SKILL.md, references/,
    scripts/) into ``<target_root>/<name>/`` and writes an ``engine.json``
    pointer so installed scripts can find the thesis-skills engine on this
    machine. The pointer is generated locally; the repository itself never
    stores personal absolute paths.
    """
    repo_root = Path(repo_root).resolve()
    target_root = Path(target_root).expanduser().resolve()
    manifest = _load_manifest(repo_root)
    entries = manifest.get("user_skills", [])
    if not isinstance(entries, list) or not entries:
        raise ValueError("skills-manifest.json has no user_skills entries")
    installed: list[Path] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        skill_id = entry.get("id")
        skill_source = repo_root / str(entry.get("entry", ""))
        if not isinstance(skill_id, str) or not skill_source.is_file():
            continue
        source_dir = skill_source.parent
        dest_dir = target_root / skill_id
        if dest_dir.exists():
            shutil.rmtree(dest_dir)
        shutil.copytree(
            source_dir,
            dest_dir,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        fields = _parse_frontmatter(dest_dir / "SKILL.md")
        name = fields.get("name", "")
        if name != skill_id:
            raise ValueError(
                f"{skill_id}: frontmatter name '{name}' does not match directory name"
            )
        if not fields.get("description"):
            raise ValueError(f"{skill_id}: empty description in SKILL.md")
        pointer = {
            "engine_root": repo_root.as_posix(),
            "version": str(manifest.get("version", "unknown")),
            "skill_id": skill_id,
            "installed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        (dest_dir / "engine.json").write_text(
            json.dumps(pointer, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        installed.append(dest_dir / "SKILL.md")
    if not installed:
        raise ValueError("no user skills were installed; check skills-manifest.json")
    return installed


HOST_TARGETS = {
    "opencode": Path.home() / ".config" / "opencode" / "skills",
    "codex": Path.home() / ".codex" / "skills",
    "claude": Path.home() / ".claude" / "skills",
    "agents": Path.home() / ".agents" / "skills",
    "openclaw": Path.home() / ".openclaw" / "skills",
}


def main() -> int:
    argv = sys.argv[1:]
    if argv and argv[0] in {"openclaw", "skills"}:
        command = argv.pop(0)
        if command == "skills":
            parser = argparse.ArgumentParser(
                description="Install the thesis-skills user skills into an agent host skills directory"
            )
            group = parser.add_mutually_exclusive_group(required=True)
            group.add_argument("--host", choices=sorted(HOST_TARGETS))
            group.add_argument("--target", help="Explicit skills directory to install into")
            parser.add_argument(
                "--list-hosts",
                action="store_true",
                help="Print the known host default directories and exit",
            )
            args = parser.parse_args(argv)
            if args.list_hosts:
                for host, path in HOST_TARGETS.items():
                    print(f"{host}: {path}")
                return 0
            repo_root = Path(__file__).resolve().parent
            target = (
                Path(args.target).expanduser() if args.target else HOST_TARGETS[args.host]
            )
            written = install_user_skills(repo_root, target)
            print(
                f"Installed {len(written)} thesis-skills user skills into {target}: "
                + ", ".join(sorted(path.parent.name for path in written))
            )
            print(
                "Restart or reload your agent host so it re-scans its skills directories."
            )
            return 0
        # explicit "openclaw" subcommand: legacy behavior
        parser = argparse.ArgumentParser(
            description="Install thesis-skills modules into an OpenClaw skills directory"
        )
        parser.add_argument("--target", default=str(Path.home() / ".openclaw" / "skills"))
        args = parser.parse_args(argv)
        repo_root = Path(__file__).resolve().parent
        written = install_openclaw_skills(repo_root, args.target)
        print(
            f"Installed {len(written)} OpenClaw skills into {Path(args.target).expanduser().resolve().as_posix()}"
        )
        return 0

    # legacy invocation without subcommand
    parser = argparse.ArgumentParser(
        description="Install thesis-skills modules into an OpenClaw skills directory"
    )
    parser.add_argument("--target", default=str(Path.home() / ".openclaw" / "skills"))
    args = parser.parse_args(argv)
    repo_root = Path(__file__).resolve().parent
    written = install_openclaw_skills(repo_root, args.target)
    print(
        f"Installed {len(written)} OpenClaw skills into {Path(args.target).expanduser().resolve().as_posix()}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
