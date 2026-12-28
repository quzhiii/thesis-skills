"""thesis-audit: one-command pre-submission audit driven by the thesis-skills engine.

Read-only and local-only by default: thesis sources are never modified, and no
external database is queried (external verification is a citation-audit opt-in
feature). The script records SHA-256 hashes of every ``*.tex``/``*.bib``
source before and after the run and reports ``sources_modified`` so the agent
can prove the audit did not touch the thesis.

Steps (full mode, the default):

1. ``run_check_once.py --skip-compile`` - six core checkers + readiness gate.
2. ``run_evidence_pipeline.py --skip-external`` - local citation evidence
   (final reference set, hallucination risk, claim-citation triage).
3. Final-audit checks: final cleanup, statistical consistency, manual anchor.
4. Report bundle builders, including the openable ``reports/index.html``.

``--quick`` runs only step 1 for a fast pass.

Output: a prioritized ``reports/thesis-audit-summary.md`` plus a JSON payload
on stdout for the calling agent. Exit code 0 means the audit ran; the
business verdict (PASS/WARN/BLOCK) is inside the summary, not the exit code.
Exit code 2 means an environment or input error with a recovery message.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _engine_locator import EngineNotFoundError, find_engine_root, run_engine_tool

SOURCE_SUFFIXES = (".tex", ".bib")
RULESET_CHOICES = (
    "university-generic",
    "tsinghua-thesis",
    "tsinghua-thesis-experimental",
    "demo-university-thesis",
    "journal-generic",
)

LOCAL_ONLY_STEPS: list[tuple[str, str, list[str]]] = [
    (
        "final-cleanup",
        "23-check-final-cleanup/check_final_cleanup.py",
        ["--project-root", "{project}", "--ruleset", "{ruleset}"],
    ),
    (
        "statistical-consistency",
        "25-check-statistical-consistency/check_statistical_consistency.py",
        ["--project-root", "{project}", "--ruleset", "{ruleset}"],
    ),
    (
        "manual-anchor",
        "26-check-manual-anchor/check_manual_anchor.py",
        ["--project-root", "{project}", "--ruleset", "{ruleset}"],
    ),
]

BUNDLE_STEPS: list[tuple[str, str, list[str]]] = [
    (
        "final-audit-report",
        "27-final-audit-report/build_final_audit_report.py",
        ["--project-root", "{project}", "--ruleset", "{ruleset}"],
    ),
    (
        "reference-audit-ledger",
        "28-reference-audit-ledger/build_reference_audit_ledger.py",
        ["--project-root", "{project}", "--ruleset", "{ruleset}"],
    ),
    (
        "report-index",
        "29-report-index/build_report_index.py",
        ["--project-root", "{project}"],
    ),
    (
        "final-audit-html",
        "30-final-audit-html/build_final_audit_html.py",
        ["--project-root", "{project}"],
    ),
    (
        "reference-ledger-html",
        "31-reference-ledger-html/build_reference_audit_ledger_html.py",
        ["--project-root", "{project}"],
    ),
    (
        "claim-citation-html",
        "32-claim-citation-html/build_claim_citation_html.py",
        ["--project-root", "{project}"],
    ),
]


def _format_args(template: list[str], project_root: Path, ruleset: str) -> list[str]:
    return [
        part.format(project=str(project_root), ruleset=ruleset) for part in template
    ]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _snapshot_sources(project_root: Path) -> dict[str, str]:
    snapshot: dict[str, str] = {}
    for path in sorted(project_root.rglob("*")):
        if (
            path.is_file()
            and path.suffix.lower() in SOURCE_SUFFIXES
            and "reports" not in path.parts
        ):
            snapshot[path.relative_to(project_root).as_posix()] = _sha256(path)
    return snapshot


def _read_json(path: Path) -> dict:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _read_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    try:
        with path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
            return [dict(row) for row in csv.DictReader(handle)]
    except OSError:
        return []


def _project_precheck(project_root: Path) -> str | None:
    if not project_root.is_dir():
        return (
            "Project directory not found: "
            + str(project_root)
            + ". Check the path (quote it if it contains spaces) and try again."
        )
    tex_files = [
        path for path in project_root.rglob("*.tex") if "reports" not in path.parts
    ]
    if not tex_files:
        return (
            "No .tex files found under the project directory. thesis-audit expects "
            "a LaTeX project with a main file such as main.tex. If your thesis is "
            "Word-only, use the thesis-review-handoff skill instead."
        )
    if not any(path.name in {"main.tex", "thesis.tex", "dissertation.tex"} for path in tex_files):
        for path in tex_files:
            if "\\input{" in path.read_text(encoding="utf-8", errors="ignore"):
                return None
        return (
            "Found .tex files but no obvious main file (main.tex / thesis.tex / "
            "dissertation.tex, or a file with \\input lines). Rename your main file "
            "or use a ruleset whose project.main_tex_candidates matches your layout."
        )
    return None


def _evidence_location(row: dict[str, str]) -> str:
    raw_file = str(row.get("file", "?"))
    file_part = raw_file.split("|")[-1] if raw_file else "?"
    return "reports/citation-issues.csv [{}:{}]".format(file_part, row.get("line", "?"))


CHECKER_REPORTS = (
    ("check_bib_quality-report.json", "bib-quality"),
    ("check_format-report.json", "format"),
    ("check_content-report.json", "content"),
    ("check_language-report.json", "language"),
    ("check_language_deep-report.json", "language-deep"),
)


def _checker_findings(reports_dir: Path) -> list[dict[str, object]]:
    items: list[dict[str, object]] = []
    for report_name, area in CHECKER_REPORTS:
        payload = _read_json(reports_dir / report_name)
        findings = payload.get("findings")
        if not isinstance(findings, list):
            continue
        for finding in findings:
            if not isinstance(finding, dict):
                continue
            severity = str(finding.get("severity", "")).lower()
            if severity not in {"error", "warning"}:
                continue
            location = ""
            file_value = str(finding.get("file", "") or "")
            line_value = finding.get("line", "")
            if file_value:
                location = " [{}:{}]".format(file_value, line_value if line_value != "" else "?")
            items.append(
                {
                    "priority": "P0" if severity == "error" else "P1",
                    "area": area,
                    "code": finding.get("code", ""),
                    "title": "{}{}{}".format(
                        finding.get("message", "finding"),
                        location,
                        " | suggestion: {}".format(finding.get("suggestion", ""))
                        if finding.get("suggestion")
                        else "",
                    ),
                    "evidence": "reports/" + report_name,
                }
            )
    return items


def _priority_items(reports_dir: Path) -> list[dict[str, object]]:
    items: list[dict[str, object]] = []

    integrity = _read_json(reports_dir / "citation-integrity-report.json")
    summary = integrity.get("summary") if isinstance(integrity.get("summary"), dict) else {}
    for key, label in (
        ("missing_cited_keys", "Cited in text but missing from the bibliography"),
        ("duplicate_bib_keys", "Duplicate bibliography keys"),
    ):
        count = summary.get(key)
        if isinstance(count, int) and count > 0:
            items.append(
                {
                    "priority": "P0",
                    "area": "references",
                    "title": label + " ({})".format(count),
                    "evidence": "reports/citation-integrity-report.md",
                }
            )

    for row in _read_csv_rows(reports_dir / "citation-issues.csv"):
        severity = str(row.get("severity", "")).upper()
        if severity not in {"BLOCK", "WARN"}:
            continue
        items.append(
            {
                "priority": "P0" if severity == "BLOCK" else "P1",
                "area": "references",
                "code": row.get("code", ""),
                "title": row.get("message", ""),
                "evidence": _evidence_location(row),
            }
        )

    triage = _read_json(reports_dir / "claim-citation-triage-report.json")
    entries = triage.get("entries")
    if isinstance(entries, list):
        weak = [
            entry
            for entry in entries
            if isinstance(entry, dict)
            and str(entry.get("triage_label", "")) in {"WEAK", "ORPHANED", "UNVERIFIABLE"}
        ]
        if weak:
            sample = weak[0]
            items.append(
                {
                    "priority": "P1",
                    "area": "claims",
                    "title": "{} claim-citation pair(s) look weak, orphaned or unverifiable; e.g. [{}:{}] {}".format(
                        len(weak),
                        sample.get("file", "?"),
                        sample.get("line", "?"),
                        str(sample.get("claim_context", ""))[:80],
                    ),
                    "evidence": "reports/claim-citation-triage.md",
                }
            )

    high_risk = _read_csv_rows(reports_dir / "high-risk-references.csv")
    unknown_ext = [row for row in high_risk if str(row.get("risk_label", "")) == "UNSUPPORTED"]
    flagged = [row for row in high_risk if str(row.get("risk_label", "")) == "HIGH_RISK"]
    if unknown_ext:
        items.append(
            {
                "priority": "UNKNOWN",
                "area": "references",
                "title": "{} reference(s) could not be verified (no external check ran); treat as UNKNOWN and verify manually - do not delete or edit them automatically".format(
                    len(unknown_ext)
                ),
                "evidence": "reports/high-risk-references.csv",
            }
        )
    if flagged:
        items.append(
            {
                "priority": "P1",
                "area": "references",
                "title": "{} reference(s) flagged high-risk by local evidence checks; verify manually before submission".format(
                    len(flagged)
                ),
                "evidence": "reports/high-risk-references.csv",
            }
        )

    readiness = _read_json(reports_dir / "readiness-report.json")
    for blocker in readiness.get("blockers", []) or []:
        if isinstance(blocker, dict):
            items.append(
                {
                    "priority": "P0",
                    "area": "readiness",
                    "title": str(blocker.get("reason", "blocker")),
                    "evidence": "reports/readiness-report.json",
                }
            )
    for source in readiness.get("sources", []) or []:
        if isinstance(source, dict) and source.get("status") == "missing":
            items.append(
                {
                    "priority": "UNKNOWN",
                    "area": str(source.get("name", "evidence")),
                    "title": "No evidence for '{}': {} (not part of this audit; not a failure)".format(
                        source.get("name", "?"), source.get("reason", "evidence missing")
                    ),
                    "evidence": str(source.get("path", "reports/readiness-report.json")),
                }
            )

    order = {"P0": 0, "P1": 1, "UNKNOWN": 2}
    items.extend(_checker_findings(reports_dir))
    items.sort(key=lambda item: order.get(str(item.get("priority")), 3))
    return items


def _build_summary_md(
    project_root: Path,
    reports_dir: Path,
    ruleset: str,
    mode: str,
    verdict: str,
    items: list[dict[str, object]],
    sources_modified: bool,
    steps_note: str,
    step_failures: list[str],
) -> str:
    index_html = reports_dir / "index.html"
    lines = [
        "# Thesis Audit Summary (pre-submission, read-only)",
        "",
        "- Project: `{}`".format(project_root.name),
        "- Ruleset: `{}`".format(ruleset),
        "- Mode: {}".format(mode),
        "- Overall verdict: **{}**".format(verdict),
        "- Sources modified: **{}**".format(
            "YES - review immediately" if sources_modified else "no (SHA-256 verified before/after)"
        ),
        "- External database checks: not run (opt-in feature; unverifiable items are marked UNKNOWN, never called fabricated)",
        "- Compile check: not run (no LaTeX needed for this audit; missing compile evidence is listed as UNKNOWN)",
        "",
        steps_note,
        "",
    ]
    if step_failures:
        lines += ["## Steps that could not complete", ""]
        lines += ["- " + failure for failure in step_failures]
        lines.append("")
    lines += ["## Prioritized findings", ""]
    if not items:
        lines.append(
            "No findings recorded by the checkers. This is not a guarantee of "
            "compliance; review the full reports below."
        )
    else:
        for index, item in enumerate(items, start=1):
            lines.append(
                "{}. **[{}] {}** - evidence: {}".format(
                    index,
                    item.get("priority", "?"),
                    item.get("title", "?"),
                    item.get("evidence", "?"),
                )
            )
    lines += [
        "",
        "## Where to look next",
        "",
    ]
    if index_html.is_file():
        lines.append("- Open `reports/index.html` in a browser for the full report bundle.")
    else:
        lines.append("- No HTML bundle in this mode; read the JSON/CSV reports in `reports/`.")
    lines += [
        "- `reports/readiness-report.json` - per-dimension verdict and next actions.",
        "- `reports/citation-integrity-report.md` - human-readable citation findings.",
        "",
        "## Boundaries",
        "",
        "- Deterministic local checks only; no academic-merit judgement, no promise of school-rule compliance.",
        "- UNKNOWN items could not be verified; a human decides what to do.",
        "- Mechanical fixes exist but are separate: preview first, then apply only after you confirm; this audit never edits sources.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run a read-only, local-only pre-submission thesis audit via the thesis-skills engine"
    )
    parser.add_argument("--project-root", required=True, help="LaTeX thesis project directory")
    parser.add_argument(
        "--ruleset",
        default="university-generic",
        choices=RULESET_CHOICES,
        help="Rule pack; default university-generic. Pass your school pack when known.",
    )
    parser.add_argument(
        "--engine-root", default=None, help="thesis-skills repo or install root (auto-detected when omitted)"
    )
    parser.add_argument(
        "--quick", action="store_true", help="Fast mode: only the six core checkers, skip evidence pipeline and HTML bundle"
    )
    parser.add_argument("--timeout-seconds", type=int, default=900, help="Per-step subprocess timeout (default 900)")
    args = parser.parse_args()

    try:
        engine_root = find_engine_root(args.engine_root)
    except EngineNotFoundError as error:
        print(str(error))
        return 2

    project_root = Path(args.project_root).expanduser().resolve()
    precheck_error = _project_precheck(project_root)
    if precheck_error:
        print(precheck_error)
        return 2

    reports_dir = project_root / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    before = _snapshot_sources(project_root)
    step_failures: list[str] = []

    def _run(relpath: str, extra: list[str], label: str, tolerate: bool) -> int:
        code, _stdout, stderr = run_engine_tool(
            engine_root, relpath, extra, timeout_seconds=args.timeout_seconds
        )
        if code in (0, 1):
            return code
        message = "{} failed (exit {}): {}".format(label, code, (stderr or "").strip()[-500:])
        if tolerate:
            step_failures.append(message)
            return code
        print(message)
        print(
            "Recovery: verify the engine with `python -m pytest tests/ -q` inside the "
            "engine repo, or re-run with --engine-root pointing at a healthy checkout."
        )
        return code

    core_code = _run(
        "run_check_once.py",
        [
            "--project-root", str(project_root),
            "--ruleset", args.ruleset,
            "--skip-compile",
        ],
        "core checkers (run_check_once)",
        tolerate=False,
    )
    if core_code not in (0, 1):
        return 2

    if not args.quick:
        _run(
            "run_evidence_pipeline.py",
            [
                "--project-root", str(project_root),
                "--ruleset", args.ruleset,
                "--skip-external",
            ],
            "local evidence pipeline",
            tolerate=True,
        )
        for label, relpath, template in LOCAL_ONLY_STEPS + BUNDLE_STEPS:
            _run(
                relpath,
                _format_args(template, project_root, args.ruleset),
                label,
                tolerate=True,
            )

    after = _snapshot_sources(project_root)
    sources_modified = before != after

    readiness = _read_json(reports_dir / "readiness-report.json")
    verdict = str(readiness.get("overall_verdict", "UNKNOWN"))
    items = _priority_items(reports_dir)
    summary_md = _build_summary_md(
        project_root,
        reports_dir,
        args.ruleset,
        "quick" if args.quick else "full",
        verdict,
        items,
        sources_modified,
        "Quick mode: core checkers only."
        if args.quick
        else "Full mode: core checkers, local evidence pipeline, final-audit checks, HTML bundle.",
        step_failures,
    )
    summary_path = reports_dir / "thesis-audit-summary.md"
    summary_path.write_text(summary_md, encoding="utf-8")

    index_html = reports_dir / "index.html"
    payload = {
        "engine_root": str(engine_root),
        "project_root": str(project_root),
        "ruleset": args.ruleset,
        "mode": "quick" if args.quick else "full",
        "overall_verdict": verdict,
        "priority_items": items,
        "sources_modified": sources_modified,
        "step_failures": step_failures,
        "summary_md": str(summary_path),
        "report_index_html": str(index_html) if index_html.is_file() else None,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("Cancelled by user. No thesis source file was modified; partial reports may remain under reports/.")
        sys.exit(130)
