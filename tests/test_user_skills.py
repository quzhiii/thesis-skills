from __future__ import annotations

import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / "skills"
USER_SKILL_IDS = ("thesis-audit", "citation-audit", "thesis-review-handoff")

ABSOLUTE_PATH_PATTERN = re.compile(
    r"[A-Za-z]:\\\\|^[A-Za-z]:[\\/]|/Users/|/home/|\bquzhi\b", re.MULTILINE
)


def _repo_python() -> str:
    return sys.executable


class UserSkillsManifestTest(unittest.TestCase):
    def test_manifest_declares_user_skills(self) -> None:
        manifest = json.loads((ROOT / "skills-manifest.json").read_text(encoding="utf-8"))
        entries = manifest.get("user_skills")
        self.assertIsInstance(entries, list)
        ids = [entry.get("id") for entry in entries if isinstance(entry, dict)]
        self.assertEqual(sorted(ids), sorted(USER_SKILL_IDS))
        for entry in entries:
            self.assertTrue((ROOT / entry["entry"]).exists(), entry["entry"])
            self.assertTrue((ROOT / entry["script"]).exists(), entry["script"])

    def test_modules_untouched(self) -> None:
        manifest = json.loads((ROOT / "skills-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["modules"]), 39)


class SkillFormatTest(unittest.TestCase):
    def _read_frontmatter(self, skill_md: Path) -> dict[str, str]:
        text = skill_md.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---"), skill_md)
        end = text.find("\n---", 3)
        self.assertGreater(end, 0, skill_md)
        fields: dict[str, str] = {}
        lines = text[3:end].splitlines()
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

    def test_frontmatter_matches_spec(self) -> None:
        for skill_id in USER_SKILL_IDS:
            skill_md = SKILLS_DIR / skill_id / "SKILL.md"
            fields = self._read_frontmatter(skill_md)
            self.assertEqual(fields.get("name"), skill_id, skill_md)
            self.assertLessEqual(len(fields.get("name", "")), 64)
            self.assertTrue(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", skill_id), skill_id)
            description = fields.get("description", "")
            self.assertTrue(description, skill_md)
            self.assertLessEqual(len(description), 1024, skill_md)
            self.assertGreater(len(description), 10, skill_md)
            if "compatibility" in fields:
                self.assertLessEqual(len(fields["compatibility"]), 500, skill_md)

    def test_skill_md_under_500_lines(self) -> None:
        for skill_id in USER_SKILL_IDS:
            skill_md = SKILLS_DIR / skill_id / "SKILL.md"
            self.assertLess(
                len(skill_md.read_text(encoding="utf-8").splitlines()),
                500,
                skill_md,
            )

    def test_no_absolute_personal_paths(self) -> None:
        for path in SKILLS_DIR.rglob("*"):
            if not path.is_file() or path.suffix not in {".md", ".py", ".json"}:
                continue
            text = path.read_text(encoding="utf-8")
            match = ABSOLUTE_PATH_PATTERN.search(text)
            self.assertIsNone(match, f"{path}: personal absolute path leaked: {match.group(0) if match else ''}")

    def test_reference_and_script_files_exist(self) -> None:
        expected = {
            "thesis-audit": {"references/engine.md", "references/report-reading.md", "scripts/thesis_audit.py", "scripts/_engine_locator.py"},
            "citation-audit": {"references/report-reading.md", "scripts/citation_audit.py", "scripts/_engine_locator.py"},
            "thesis-review-handoff": {"references/handoff-boundaries.md", "scripts/review_handoff.py", "scripts/_engine_locator.py"},
        }
        for skill_id, files in expected.items():
            for relative in files:
                self.assertTrue((SKILLS_DIR / skill_id / relative).is_file(), relative)

    def test_engine_locator_copies_identical(self) -> None:
        blobs = {
            (SKILLS_DIR / skill_id / "scripts" / "_engine_locator.py").read_text(
                encoding="utf-8"
            )
            for skill_id in USER_SKILL_IDS
        }
        self.assertEqual(len(blobs), 1, "_engine_locator.py copies drifted apart")

    def test_scripts_compile(self) -> None:
        for skill_id in USER_SKILL_IDS:
            for script in (SKILLS_DIR / skill_id / "scripts").glob("*.py"):
                py_compile.compile(str(script), doraise=True)


class InstallerTest(unittest.TestCase):
    def test_install_user_skills_to_temp_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "host-skills"
            result = subprocess.run(
                [
                    _repo_python(),
                    str(ROOT / "install_openclaw.py"),
                    "skills",
                    "--target",
                    str(target),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=str(ROOT),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            for skill_id in USER_SKILL_IDS:
                skill_md = target / skill_id / "SKILL.md"
                self.assertTrue(skill_md.is_file(), skill_md)
                pointer_path = target / skill_id / "engine.json"
                pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
                self.assertEqual(pointer["skill_id"], skill_id)
                self.assertIn("engine_root", pointer)
                self.assertTrue(
                    (target / skill_id / "scripts").is_dir(), skill_id
                )
            cache_dirs = list(target.rglob("__pycache__"))
            self.assertEqual(cache_dirs, [], "pycache must not be installed")

    def test_legacy_openclaw_install_still_works(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "openclaw-skills"
            result = subprocess.run(
                [
                    _repo_python(),
                    str(ROOT / "install_openclaw.py"),
                    "--target",
                    str(target),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=str(ROOT),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            installed = list(target.glob("*/SKILL.md"))
            self.assertEqual(len(installed), 39)


class EngineLocatorTest(unittest.TestCase):
    def _load_locator(self):
        sys.path.insert(0, str(SKILLS_DIR / "thesis-audit" / "scripts"))
        import _engine_locator  # type: ignore[import-not-found]

        return _engine_locator

    def test_find_engine_root_by_walk_up(self) -> None:
        locator = self._load_locator()
        self.assertEqual(locator.find_engine_root(), ROOT)

    def test_find_engine_root_explicit(self) -> None:
        locator = self._load_locator()
        self.assertEqual(locator.find_engine_root(ROOT), ROOT)

    def test_engine_json_pointer_resolution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pointer_dir = Path(tmp) / "skills" / "thesis-audit" / "scripts"
            pointer_dir.mkdir(parents=True)
            shutil.copy(
                SKILLS_DIR / "thesis-audit" / "scripts" / "_engine_locator.py",
                pointer_dir / "_engine_locator.py",
            )
            pointer = {
                "engine_root": str(ROOT),
                "version": "test",
                "skill_id": "thesis-audit",
            }
            (pointer_dir.parent / "engine.json").write_text(
                json.dumps(pointer), encoding="utf-8"
            )
            import importlib

            spec = importlib.util.spec_from_file_location(
                "_engine_locator_pointer", pointer_dir / "_engine_locator.py"
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)  # type: ignore[union-attr]
            self.assertEqual(module.find_engine_root(), ROOT)

    def test_error_lists_recovery_options(self) -> None:
        locator = self._load_locator()
        original = locator._is_valid_engine
        try:
            locator._is_valid_engine = lambda root: False  # type: ignore[assignment]
            with self.assertRaises(locator.EngineNotFoundError) as ctx:
                locator.find_engine_root()
            message = str(ctx.exception)
            self.assertIn("THESIS_SKILLS_HOME", message)
            self.assertIn("--engine-root", message)
            self.assertIn("install_openclaw.py skills", message)
        finally:
            locator._is_valid_engine = original  # type: ignore[assignment]

    def test_python_version_guard_message(self) -> None:
        locator = self._load_locator()
        original_info = sys.version_info
        try:
            sys.version_info = (3, 9, 0, "final", 0)  # type: ignore[assignment]
            with self.assertRaises(locator.EngineNotFoundError) as ctx:
                locator.find_engine_root()
            self.assertIn("3.10", str(ctx.exception))
        finally:
            sys.version_info = original_info  # type: ignore[assignment]

    def test_run_engine_tool_missing_script(self) -> None:
        locator = self._load_locator()
        code, _stdout, stderr = locator.run_engine_tool(ROOT, "does/not/exist.py", [])
        self.assertEqual(code, 2)
        self.assertIn("not found", stderr)


class ThesisAuditScriptTest(unittest.TestCase):
    def test_audit_runs_local_only_and_read_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "project"
            shutil.copytree(ROOT / "examples" / "synthetic-submission-demo", project)
            for stale in project.rglob("__pycache__"):
                shutil.rmtree(stale, ignore_errors=True)
            result = subprocess.run(
                [
                    _repo_python(),
                    str(SKILLS_DIR / "thesis-audit" / "scripts" / "thesis_audit.py"),
                    "--project-root",
                    str(project),
                    "--quick",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=str(tmp),
                env={**os.environ, "PYTHONUTF8": "1"},
            )
            self.assertEqual(result.returncode, 0, result.stderr[-2000:])
            payload = json.loads(result.stdout)
            self.assertFalse(payload["sources_modified"])
            self.assertEqual(payload["mode"], "quick")
            codes = {item.get("code") for item in payload["priority_items"]}
            self.assertIn("CI-MISSING-KEY", codes)
            self.assertIn("CI-DUPLICATE-KEY-CONFLICT", codes)
            summary = Path(payload["summary_md"])
            self.assertTrue(summary.is_file())
            self.assertIn("[P0]", summary.read_text(encoding="utf-8"))

    def test_audit_error_paths(self) -> None:
        script = str(SKILLS_DIR / "thesis-audit" / "scripts" / "thesis_audit.py")
        with tempfile.TemporaryDirectory() as tmp:
            missing = subprocess.run(
                [_repo_python(), script, "--project-root", str(Path(tmp) / "nope")],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=str(tmp),
            )
            self.assertEqual(missing.returncode, 2)
            self.assertIn("not found", missing.stdout)
            empty = Path(tmp) / "empty"
            empty.mkdir()
            no_tex = subprocess.run(
                [_repo_python(), script, "--project-root", str(empty)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=str(tmp),
            )
            self.assertEqual(no_tex.returncode, 2)
            self.assertIn("No .tex files", no_tex.stdout)


class CitationAuditScriptTest(unittest.TestCase):
    def test_local_only_default_and_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "project"
            shutil.copytree(ROOT / "examples" / "synthetic-submission-demo", project)
            for stale in project.rglob("__pycache__"):
                shutil.rmtree(stale, ignore_errors=True)
            result = subprocess.run(
                [
                    _repo_python(),
                    str(SKILLS_DIR / "citation-audit" / "scripts" / "citation_audit.py"),
                    "--project-root",
                    str(project),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=str(tmp),
                env={**os.environ, "PYTHONUTF8": "1"},
            )
            self.assertEqual(result.returncode, 0, result.stderr[-2000:])
            payload = json.loads(result.stdout)
            self.assertEqual(payload["external_check"], "not_run")
            summary = Path(payload["summary_md"]).read_text(encoding="utf-8")
            self.assertIn("NOT RUN", summary)
            self.assertIn("UNKNOWN", summary)
            self.assertIn("never labels a reference as fabricated", summary)


class ReviewHandoffScriptTest(unittest.TestCase):
    def _run(self, *args: str, cwd: str | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(
            [
                _repo_python(),
                str(SKILLS_DIR / "thesis-review-handoff" / "scripts" / "review_handoff.py"),
                *args,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=cwd or str(ROOT),
            env={**os.environ, "PYTHONUTF8": "1"},
        )

    def _fresh_project(self, tmp: str) -> Path:
        project = Path(tmp) / "project"
        shutil.copytree(ROOT / "examples" / "synthetic-submission-demo", project)
        for stale in project.rglob("__pycache__"):
            shutil.rmtree(stale, ignore_errors=True)
        return project

    def test_recheck_read_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._fresh_project(tmp)
            result = self._run("recheck", "--project-root", str(project))
            self.assertEqual(result.returncode, 0, result.stderr[-2000:])
            payload = json.loads(result.stdout)
            self.assertIn(payload["overall_verdict"], {"PASS", "WARN", "BLOCK"})

    def test_review_package_needs_reports(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._fresh_project(tmp)
            result = self._run("review-package", "--project-root", str(project))
            self.assertEqual(result.returncode, 2)
            self.assertIn("recheck", result.stdout)

    def test_export_apply_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._fresh_project(tmp)
            output = project / "reports" / "out.docx"
            refused = self._run(
                "export-apply",
                "--project-root", str(project),
                "--output-file", str(output),
                "--confirm-apply", "wrong",
            )
            self.assertEqual(refused.returncode, 2)
            self.assertIn("Refusing", refused.stdout)

    def test_ingest_feedback_template_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._fresh_project(tmp)
            result = self._run(
                "ingest-feedback",
                "--project-root", str(project),
                "--input", str(Path(tmp) / "missing.json"),
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("Feedback file not found", result.stdout)
            self.assertIn("items", result.stdout)

    def test_ingest_feedback_bom_file_surfaces_engine_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self._fresh_project(tmp)
            bom_path = Path(tmp) / "bom-feedback.json"
            bom_path.write_bytes(
                b"\xef\xbb\xbf" + json.dumps({"items": []}).encode("utf-8")
            )
            result = self._run(
                "ingest-feedback",
                "--project-root", str(project),
                "--input", str(bom_path),
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("did not produce an artifact", result.stdout)
            self.assertIn("BOM", result.stdout)


if __name__ == "__main__":
    unittest.main()
