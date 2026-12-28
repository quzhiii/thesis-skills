"""Verify package contents using deliberately dirty synthetic source copies."""
import importlib.util
import os
import time
from json import loads as json_loads
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(importlib.util.find_spec("build") and importlib.util.find_spec("wheel"),
                     "packaging regression requires build and wheel")
class ReleasePackagingTest(unittest.TestCase):
    def test_clean_and_dirty_builds_have_same_public_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            clean = base / "clean"
            clean.mkdir()
            files = [line.strip() for line in (ROOT / "PACKAGE-FILES.txt").read_text().splitlines()
                     if line.strip() and not line.startswith("#")]
            for filename in files:
                dest = clean / filename
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / filename, dest)
            dirty = base / "dirty"
            shutil.copytree(clean, dirty)
            for relative in [
                "90-rules/packs/university-generic/pack-lint-report.json",
                "90-rules/LOCAL-DO-NOT-PUBLISH.json",
                "examples/minimal-latex-project/reports/readiness-report.json",
                "examples/extra-paper/private.tex",
                "core/generated_private_report.py",
                "docs/LOCAL-DO-NOT-PUBLISH.md",
            ]:
                path = dirty / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("SYNTHETIC-PRIVATE-REPORT")

            def build(src, out):
                completed = subprocess.run(
                    [sys.executable, "-m", "build", "--no-isolation", "--outdir", str(out), str(src)],
                    capture_output=True, text=True, timeout=120)
                self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
                with zipfile.ZipFile(next(out.glob("*.whl"))) as bundle:
                    wheel = {n: bundle.read(n) for n in bundle.namelist() if ".dist-info/" not in n}
                with tarfile.open(next(out.glob("*.tar.gz"))) as bundle:
                    sdist = {m.name.split("/", 1)[1]: bundle.extractfile(m).read()
                             for m in bundle if m.isfile() and "/" in m.name
                             and not m.name.endswith("/PKG-INFO")}
                self.assertFalse(any("install_openclaw.py" in p or p.startswith("skills/") for p in sdist))
                self.assertIn("run_check_once.py", wheel)
                self.assertIn("examples/synthetic-submission-demo/main.tex", wheel)
                self.assertEqual(json_loads(wheel["examples/minimal-latex-project/reports/run-summary.json"])["project_root"], ".")
                self.assertIn("examples/citation-hallucination-fabricated/reports/high-risk-references.csv", wheel)
                return wheel, sdist

            self.assertEqual(build(clean, base / "clean-dist"), build(dirty, base / "dirty-dist"))

    def test_pep517_build_accepts_crlf_synthetic_fixture(self):
        # Exercise the actual backend, not direct execution of setup.py.
        with tempfile.TemporaryDirectory() as tmp:
            src, out = Path(tmp) / "source", Path(tmp) / "dist"
            for name in (ROOT / "PACKAGE-FILES.txt").read_text(encoding="utf-8").splitlines():
                if not name or name.startswith("#"):
                    continue
                target = src / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / name, target)
            name = "examples/citation-hallucination-chinese-unsupported/reports/high-risk-references.csv"
            fixture = src / name
            crlf = fixture.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            self.assertIn(b"\r\n", crlf)
            fixture.write_bytes(crlf)
            run = subprocess.run(
                [sys.executable, "-m", "build", "--sdist", "--no-isolation", "--outdir", str(out), str(src)],
                capture_output=True, text=True, timeout=120)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            # Only the hash check normalizes the line endings, never the source or shipped bytes.
            with tarfile.open(next(out.glob("*.tar.gz"))) as bundle:
                entry, = [m for m in bundle if m.isfile() and m.name.split("/", 1)[-1] == name]
                self.assertEqual(bundle.extractfile(entry).read(), crlf)
            self.assertEqual(fixture.read_bytes(), crlf)

    def test_overwritten_intended_report_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)
            for f in ("setup.py", "PACKAGE-FILES.txt", "MANIFEST.in", "pyproject.toml"):
                shutil.copy2(ROOT / f, src / f)
            for line in (ROOT / "PACKAGE-FILES.txt").read_text().splitlines():
                if "/reports/" in line:
                    dest = src / line
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(ROOT / line, dest)
            fixture = src / "examples/minimal-latex-project/reports/run-summary.json"
            fixture.write_text("SYNTHETIC-PRIVATE-REPORT")
            process = subprocess.run([sys.executable, "setup.py", "--name"], cwd=src,
                                     capture_output=True, text=True)
            self.assertNotEqual(process.returncode, 0)
            self.assertIn("Modified synthetic report fixture", process.stderr)


    def test_stale_same_name_build_output_cannot_be_published(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "source"
            src.mkdir()
            for line in (ROOT / "PACKAGE-FILES.txt").read_text().splitlines():
                if not line.strip() or line.startswith("#"):
                    continue
                dest = src / line
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / line, dest)
            stale = src / "build/lib/examples/minimal-latex-project/reports/run-summary.json"
            stale.parent.mkdir(parents=True, exist_ok=True)
            stale.write_text("SYNTHETIC-PRIVATE-REPORT")
            future = time.time() + 86400
            os.utime(stale, (future, future))
            process = subprocess.run(
                [sys.executable, "-m", "build", "--wheel", "--no-isolation", "--outdir",
                 str(Path(tmp) / "dist"), str(src)],
                capture_output=True, text=True, timeout=120)
            self.assertNotEqual(process.returncode, 0, process.stdout + process.stderr)
            self.assertIn("Stale files in build directory", process.stdout + process.stderr)
            self.assertFalse(list((Path(tmp) / "dist").glob("*.whl")))
