"""Packaging configuration for thesis-skills.

The runtime layout keeps the checker/fixer scripts, rule packs, adapters, and
example projects as top-level directories whose names are not valid Python
identifiers (digit-prefixed, dashed). The `tool.setuptools.packages` key in
pyproject.toml rejects such names, so these directories are declared here via
the legacy setup.py keywords purely for file placement inside site-packages.

Nothing imports them as modules: the console entry points (`thesis-check`,
`thesis-fix`) and every checker script locate these directories as siblings
of the installed `run_check_once` / `run_fix_cycle` modules.
"""

from hashlib import sha256
from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py

# Directory names are kept verbatim (digit-prefixed, dashed) on purpose.
RUNTIME_DIRS = [
    "00-bib-endnote",
    "00-bib-zotero",
    "01-word-to-latex",
    "02-latex-to-word",
    "03-latex-review-diff",
    "04-word-review-ingest",
    "10-check-references",
    "11-check-language",
    "12-check-format",
    "13-check-content",
    "14-check-language-deep",
    "15-check-compile",
    "16-check-readiness",
    "17-defense-pack",
    "17-final-reference-set",
    "18-verify-references",
    "19-check-hallucination-risk",
    "20-check-claim-citation",
    "20-fix-references",
    "21-fix-language-style",
    "22-fix-format-structure",
    "23-check-final-cleanup",
    "23-fix-final-cleanup",
    "24-fix-language-deep",
    "25-check-statistical-consistency",
    "25-fix-statistical-consistency",
    "26-check-manual-anchor",
    "26-fix-manual-anchor",
    "27-final-audit-report",
    "28-fix-reference-audit-ledger",
    "28-reference-audit-ledger",
    "29-report-index",
    "30-final-audit-html",
    "31-reference-ledger-html",
    "32-claim-citation-html",
    "33-final-delivery",
    "90-rules",
    "99-runner",
    "adapters",
    "examples",
]


ROOT = Path(__file__).resolve().parent
# This file list contains only reviewed, repository-owned files.  A checkout
# can contain private generated reports (even ignored files); never glob them.
APPROVED = frozenset(
    line.strip() for line in (ROOT / "PACKAGE-FILES.txt").read_text(encoding="utf-8").splitlines()
    if line.strip() and not line.startswith("#")
)
PACKAGES = ["core", "core.citation_integrity"] + RUNTIME_DIRS
manifest = (ROOT / "MANIFEST.in").read_text(encoding="utf-8").splitlines()
directives = [line.strip() for line in manifest if line.strip() and not line.startswith("#")]
if not directives or directives[0] != "global-exclude *" or set(directives[1:]) != {
    "include " + filename for filename in APPROVED
}:
    raise RuntimeError("MANIFEST.in must match the explicit PACKAGE-FILES.txt allowlist")

# These are intentionally committed synthetic fixtures, not fresh reports.
# Reject overwritten snapshots rather than accidentally packaging their new
# contents. Normalize CRLF for text fixtures in a Windows checkout.
FROZEN_REPORTS = {
    'examples/citation-hallucination-chinese-unsupported/reports/high-risk-references.csv': '8f51a7de8fdedb645578deeb5e96e9f3c63716c4ae936eb94760b550556f2031',
    'examples/citation-hallucination-fabricated/reports/high-risk-references.csv': '44197998246e4de4585662485ea4543052cc5ae17cb7a69c67b1f3e8d043e2bb',
    'examples/citation-hallucination-field-mismatch/reports/high-risk-references.csv': '8a196e165cf24ec2ec126acf797e4ec3dbd09689cc39756ec9ba821b515b543b',
    'examples/minimal-latex-project-verify/reports/fix-summary.json': 'fe30851df27002121fe72119a976f1e77350c743fff10fe0da9e86e46fa15624',
    'examples/minimal-latex-project-verify/reports/run-summary.json': '1dac3a5db532a169310d831667ec4f6aab49a40884ea73bfa35c57dccd9f4082',
    'examples/minimal-latex-project/reports/fix-summary.json': '33a9a44ff3cfaabf10a327f51671761a7fc7a43560d40cae377ac8b63a7b511e',
    'examples/minimal-latex-project/reports/run-summary.json': 'e9bd26afd7a77ee940baa0c87d6a011e4c8feaeb7cf7549a2a86fe70ae396a12',
}
for filename, expected in FROZEN_REPORTS.items():
    # Some PEP 517 backends rewrite escaped newline literals in setup.py.
    content = (ROOT / filename).read_bytes().replace(bytes((13, 10)), bytes((10,)))
    if sha256(content).hexdigest() != expected:
        raise RuntimeError(f"Modified synthetic report fixture: {filename}; build from a clean source archive")


class ApprovedBuildPy(build_py):
    """Prevent incidental Python files in a package root from being shipped."""

    def run(self):
        super().run()
        # Fail closed if a reused build directory contains stale outputs.
        for path in Path(self.build_lib).rglob("*"):
            if not path.is_file():
                continue
            relative = path.relative_to(self.build_lib).as_posix()
            source = ROOT / relative
            # A stale same-name file can be newer than the source, causing
            # setuptools to skip copying. Names alone cannot establish bytes.
            if (path.is_symlink() or relative not in APPROVED or not source.is_file()
                    or path.read_bytes() != source.read_bytes()):
                raise RuntimeError("Stale files in build directory; build from a clean source archive")

    def find_package_modules(self, package, package_dir):
        return [
            entry for entry in super().find_package_modules(package, package_dir)
            if Path(entry[2]).resolve().relative_to(ROOT).as_posix() in APPROVED
        ]


def approved_data(package):
    prefix = package.replace(".", "/") + "/"
    # Package-root Python files are copied via ApprovedBuildPy; nested runtime
    # resources are explicitly listed, never discovered by recursive globs.
    return sorted(
        path[len(prefix):] for path in APPROVED
        if path.startswith(prefix) and not path.endswith(".py")
    )


setup(
    py_modules=["run_check_once", "run_fix_cycle"],
    packages=PACKAGES,
    include_package_data=False,
    package_data={package: approved_data(package) for package in PACKAGES},
    cmdclass={"build_py": ApprovedBuildPy},
)
