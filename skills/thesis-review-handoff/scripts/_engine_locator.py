"""Locate the thesis-skills engine for an installed Agent Skill.

The skill ships with instructions and thin orchestration scripts; the actual
checkers, rule packs and report builders live in the thesis-skills engine
(repository checkout or pip install). This module resolves the engine root
without any hard-coded personal paths.

Resolution order:

1. Explicit ``engine_root`` argument (or ``--engine-root`` on the CLI).
2. ``THESIS_SKILLS_HOME`` environment variable.
3. ``engine.json`` pointer file written by the installer, searched next to
   this script, in the skill directory and in the skill parent directory.
4. Repository checkout discovered by walking up from this script and from
   the current working directory (covers running from a repo checkout).
5. The running interpreter's import path, when thesis-skills was installed
   with pip into the same Python that runs this script.

A candidate root is valid only when ``run_check_once.py`` and
``90-rules/packs`` exist inside it.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ENGINE_MARKER_FILES = ("run_check_once.py",)
ENGINE_MARKER_DIRS = ("90-rules", "90-rules/packs")

MIN_PYTHON = (3, 10)


class EngineNotFoundError(RuntimeError):
    """Raised when no usable thesis-skills engine can be located."""


def _is_valid_engine(root: Path) -> bool:
    if not root.is_dir():
        return False
    for name in ENGINE_MARKER_FILES:
        if not (root / name).is_file():
            return False
    for name in ENGINE_MARKER_DIRS:
        if not (root / name).exists():
            return False
    return True


def _pointer_roots(script_file: Path) -> list[Path]:
    here = script_file.resolve().parent
    return [here, here.parent, here.parent.parent]


def _read_pointer(pointer_file: Path) -> Path | None:
    try:
        payload = json.loads(pointer_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    root_value = payload.get("engine_root") if isinstance(payload, dict) else None
    if not isinstance(root_value, str) or not root_value.strip():
        return None
    return Path(root_value).expanduser()


def _walk_up(start: Path, depth: int = 6) -> list[Path]:
    roots: list[Path] = []
    current = start.resolve()
    for _ in range(depth):
        roots.append(current)
        if current.parent == current:
            break
        current = current.parent
    return roots


def _candidate_roots(explicit: str | os.PathLike[str] | None) -> list[Path]:
    script_file = Path(__file__)
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    env_home = os.environ.get("THESIS_SKILLS_HOME", "")
    if env_home.strip():
        candidates.append(Path(env_home).expanduser())
    for base in _pointer_roots(script_file):
        candidates.append(base)
        pointer = base / "engine.json"
        if pointer.is_file():
            resolved = _read_pointer(pointer)
            if resolved is not None:
                candidates.append(resolved)
    candidates.extend(_walk_up(script_file.parent))
    candidates.extend(_walk_up(Path.cwd()))
    try:
        import run_check_once  # type: ignore[import-not-found]

        candidates.append(Path(run_check_once.__file__).resolve().parent)
    except (ImportError, AttributeError, TypeError):
        pass
    seen: set[Path] = set()
    unique: list[Path] = []
    for candidate in candidates:
        key = candidate.resolve()
        if key in seen:
            continue
        seen.add(key)
        unique.append(key)
    return unique


def _explicit_roots(explicit: str | os.PathLike[str] | None) -> list[Path]:
    script_file = Path(__file__)
    roots: list[Path] = []
    if explicit and str(explicit).strip():
        roots.append(Path(explicit).expanduser())
    env_home = os.environ.get("THESIS_SKILLS_HOME", "")
    if env_home.strip():
        roots.append(Path(env_home).expanduser())
    for base in _pointer_roots(script_file):
        pointer = base / "engine.json"
        if pointer.is_file():
            resolved = _read_pointer(pointer)
            if resolved is not None:
                roots.append(resolved)
    seen: set[Path] = set()
    unique: list[Path] = []
    for candidate in roots:
        key = candidate.resolve()
        if key in seen:
            continue
        seen.add(key)
        unique.append(key)
    return unique


def _fallback_roots() -> list[Path]:
    script_file = Path(__file__)
    candidates: list[Path] = []
    candidates.extend(_walk_up(script_file.parent))
    candidates.extend(_walk_up(Path.cwd()))
    try:
        import run_check_once  # type: ignore[import-not-found]

        candidates.append(Path(run_check_once.__file__).resolve().parent)
    except (ImportError, AttributeError, TypeError):
        pass
    seen: set[Path] = set()
    unique: list[Path] = []
    for candidate in candidates:
        key = candidate.resolve()
        if key in seen:
            continue
        seen.add(key)
        unique.append(key)
    return unique


def find_engine_root(
    engine_root: str | os.PathLike[str] | None = None,
) -> Path:
    """Return a validated thesis-skills engine root or raise EngineNotFoundError."""
    if sys.version_info < MIN_PYTHON:
        raise EngineNotFoundError(
            "Python %d.%d+ is required (found %s). Re-run this script with a "
            "newer Python, for example `py -3` on Windows."
            % (MIN_PYTHON[0], MIN_PYTHON[1], sys.version.split()[0])
        )
    explicit = _explicit_roots(engine_root)
    if explicit:
        for candidate in explicit:
            if _is_valid_engine(candidate):
                return candidate
        tried = "\n  - ".join(str(path) for path in explicit)
        raise EngineNotFoundError(
            "The engine location given explicitly is not a valid thesis-skills "
            "engine (a directory containing run_check_once.py and 90-rules/packs)."
            "\nLocations given:\n  - " + tried + "\n"
            "Recovery: point --engine-root / THESIS_SKILLS_HOME / engine.json at a "
            "complete thesis-skills checkout or pip install root, or remove the "
            "pointer and let the scripts auto-discover."
        )
    candidates = _fallback_roots()
    for candidate in candidates:
        if _is_valid_engine(candidate):
            return candidate
    tried = "\n  - ".join(str(path) for path in candidates[:12])
    raise EngineNotFoundError(
        "Could not locate a thesis-skills engine (a directory containing "
        "run_check_once.py and 90-rules/packs).\n"
        "Locations tried:\n  - " + tried + "\n"
        "Recovery options (any one is enough):\n"
        "  1. Pass the engine directory explicitly: --engine-root <path-to-thesis-skills-repo>\n"
        "  2. Set the THESIS_SKILLS_HOME environment variable to the repo path.\n"
        "  3. Re-run the installer: python install_openclaw.py skills --host <host>\n"
        "     (it writes an engine.json pointer next to the skill).\n"
        "  4. Install the package into this Python: python -m pip install <path-to-wheel-or-repo>.\n"
        "  5. Clone the repository: git clone https://github.com/quzhiii/thesis-skills.git"
    )


def run_engine_tool(
    engine_root: Path,
    script_relpath: str,
    args: list[str],
    timeout_seconds: int | None = None,
) -> tuple[int, str, str]:
    """Run one engine script with the current interpreter and UTF-8 pipes."""
    script_path = engine_root / script_relpath
    if not script_path.is_file():
        return 2, "", "engine script not found: " + str(script_path)
    env = dict(os.environ)
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    completed = subprocess.run(
        [sys.executable, str(script_path), *args],
        cwd=str(engine_root),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=timeout_seconds,
    )
    return completed.returncode, completed.stdout, completed.stderr
