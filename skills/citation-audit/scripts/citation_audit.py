"""citation-audit: local bib/cite consistency audit via the thesis-skills engine.

Local-only by default:

1. ``run_evidence_pipeline.py --skip-external`` - references, final reference
   set, hallucination risk, claim-citation triage. No network access.
2. Reference audit ledger + HTML reports (28/31/32) for readable output.

``--external`` is a separate, explicit opt-in that additionally runs
``18-verify-references/verify_external_references.py`` (public metadata APIs).
Every reference that cannot be confirmed is reported as UNKNOWN with its
evidence status; the report never labels a reference as fabricated, and no
citation or bib entry is ever modified by this script.

Output: ``reports/citation-audit-summary.md`` plus a JSON payload on stdout.
Exit 0 = pipeline ran (business verdict inside); exit 2 = environment/input
error with recovery message.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _engine_locator import EngineNotFoundError, find_engine_root, run_engine_tool

RULESET_CHOICES = (
    "university-generic",
    "tsinghua-thesis",
    "tsinghua-thesis-experimental",
    "demo-university-thesis",
    "journal-generic",
)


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
    if not list(project_root.rglob("*.tex")):
        return (
            "No .tex files found under the project directory. citation-audit "
            "expects a LaTeX project. Check the path and try again."
        )
    return None


def _evidence_location(row: dict[str, str]) -> str:
    raw_file = str(row.get("file", "?"))
    file_part = raw_file.split("|")[-1] if raw_file else "?"
    return "[{}:{}]".format(file_part, row.get("line", "?"))


def _build_summary_md(
    project_root: Path,
    reports_dir: Path,
    ruleset: str,
    external: bool,
    external_note: str,
    step_failures: list[str],
) -> str:
    integrity = _read_json(reports_dir / "citation-integrity-report.json")
    summary = integrity.get("summary") if isinstance(integrity.get("summary"), dict) else {}
    integrity_status = str(integrity.get("status", "UNKNOWN"))

    triage = _read_json(reports_dir / "claim-citation-triage-report.json")
    triage_summary = triage.get("summary") if isinstance(triage.get("summary"), dict) else {}

    lines = [
        "# Citation Audit Summary (local bib/cite consistency)",
        "",
        "- Project: `{}`".format(project_root.name),
        "- Ruleset: `{}`".format(ruleset),
        "- Citation integrity status: **{}**".format(integrity_status),
        "- External metadata check: {}".format(external_note),
        "- This audit never modifies citations or bibliography files, and it never labels a reference as fabricated; unconfirmed items are UNKNOWN.",
        "",
        "## Local consistency counts",
        "",
        "- bib entries: {}".format(summary.get("bib_entries", "?")),
        "- cited keys: {}".format(summary.get("cited_keys", "?")),
        "- cited keys missing from bib: **{}**".format(summary.get("missing_cited_keys", "?")),
        "- duplicate bib keys: **{}**".format(summary.get("duplicate_bib_keys", "?")),
        "- unused bib entries: {}".format(summary.get("unused_bib_entries", "?")),
        "- field warnings (missing DOI/journal/publisher...): {}".format(summary.get("field_warnings", "?")),
        "",
        "## Blocking issues",
        "",
    ]
    blocks = [row for row in _read_csv_rows(reports_dir / "citation-issues.csv") if str(row.get("severity", "")).upper() == "BLOCK"]
    if blocks:
        for row in blocks:
            lines.append(
                "- {} {} - {}".format(
                    row.get("code", "?"),
                    _evidence_location(row),
                    row.get("message", "?"),
                )
            )
    else:
        lines.append("- None recorded.")
    lines += ["", "## Claim-citation triage", ""]
    if triage_summary:
        lines += [
            "- pairs: {}, weak: {}, orphaned: {}, unverifiable: {}".format(
                triage_summary.get("claim_citation_pairs", "?"),
                triage_summary.get("weak_pairs", "?"),
                triage_summary.get("orphaned_pairs", "?"),
                triage_summary.get("unverifiable_pairs", "?"),
            ),
            "- review the itemized table in `reports/claim-citation-triage.md`.",
        ]
    else:
        lines.append("- No triage report found (evidence pipeline may have been skipped).")

    if external:
        ext = _read_json(reports_dir / "external-verification-report.json")
        lines += ["", "## External verification (opt-in run)", ""]
        ext_status = str(ext.get("status", "")).upper()
        ext_entries = ext.get("entries") if isinstance(ext.get("entries"), list) else []
        if ext_entries:
            unconfirmed = [
                entry
                for entry in ext_entries
                if isinstance(entry, dict)
                and str(entry.get("match_status", entry.get("verification_status", entry.get("status", "")))).upper()
                != "CONFIRMED_MATCH"
            ]
            lines.append(
                "- report status: {}".format(ext_status or "UNKNOWN")
            )
            lines.append(
                "- {} entr(ies) checked; {} could not be confirmed and stay UNKNOWN (manual verification required; do not delete or edit automatically).".format(
                    len(ext_entries), len(unconfirmed)
                )
            )
            if ext_status == "UNAVAILABLE":
                lines.append(
                    "- Providers were unreachable (offline or blocked). NOTHING was confirmed; every external status stays UNKNOWN - do not treat any reference as fake."
                )
            lines.append("- details: `reports/external-verification-report.json`, DOI candidates: `reports/missing-doi-candidates.csv`.")
        else:
            lines.append(
                "- External run produced no usable report (offline, blocked, or providers unavailable). All external statuses remain UNKNOWN; nothing was marked fabricated."
            )

    high_risk = _read_csv_rows(reports_dir / "high-risk-references.csv")
    if high_risk:
        lines += [
            "",
            "## Manual verification queue",
            "",
            "- {} reference(s) in `reports/high-risk-references.csv`; each row keeps its evidence summary and recommended action. Verify against DOI, journal site, database record, or source PDF yourself.".format(
                len(high_risk)
            ),
        ]

    if step_failures:
        lines += ["", "## Steps that could not complete", ""]
        lines += ["- " + failure for failure in step_failures]

    lines += [
        "",
        "## Reports",
        "",
    ]
    for name, label in (
        ("citation-integrity-report.md", "citation integrity (readable)"),
        ("reference-audit-ledger.html", "reference audit ledger (HTML)"),
        ("claim-citation-triage.html", "claim-citation triage (HTML)"),
        ("high-risk-references.csv", "manual verification queue (CSV)"),
    ):
        if (reports_dir / name).is_file():
            lines.append("- `reports/{}` - {}".format(name, label))
    lines += [
        "",
        "## Boundaries",
        "",
        "- Local checks are deterministic; they do not prove a reference exists.",
        "- Chinese-language papers are often absent from the queried databases; absence is UNKNOWN, not evidence of fabrication.",
        "- No automatic citation editing; suggested fixes are suggestions only.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Local bib/cite consistency audit (external metadata query is opt-in)"
    )
    parser.add_argument("--project-root", required=True, help="LaTeX thesis project directory")
    parser.add_argument(
        "--ruleset",
        default="university-generic",
        choices=RULESET_CHOICES,
        help="Rule pack; default university-generic.",
    )
    parser.add_argument("--engine-root", default=None, help="thesis-skills repo or install root (auto-detected)")
    parser.add_argument(
        "--external",
        action="store_true",
        help="Opt-in: also query public external metadata databases (network). Without this flag nothing touches the network.",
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
            "Recovery: verify the engine with `python -m pytest tests/ -q` in the engine "
            "repo, or re-run with --engine-root pointing at a healthy checkout."
        )
        return code

    evidence_args = [
        "--project-root", str(project_root),
        "--ruleset", args.ruleset,
    ]
    if not args.external:
        evidence_args.append("--skip-external")
    core_code = _run("run_evidence_pipeline.py", evidence_args, "evidence pipeline", tolerate=False)
    if core_code not in (0, 1):
        return 2

    for label, relpath, extra in (
        ("reference-audit-ledger", "28-reference-audit-ledger/build_reference_audit_ledger.py", ["--project-root", str(project_root), "--ruleset", args.ruleset]),
        ("reference-ledger-html", "31-reference-ledger-html/build_reference_audit_ledger_html.py", ["--project-root", str(project_root)]),
        ("claim-citation-html", "32-claim-citation-html/build_claim_citation_html.py", ["--project-root", str(project_root)]),
    ):
        _run(relpath, extra, label, tolerate=True)

    external_note = (
        "RUN (opt-in accepted; unconfirmed items are UNKNOWN, never fabricated)"
        if args.external
        else "NOT RUN (opt-in only; all external statuses are UNKNOWN)"
    )
    summary_md = _build_summary_md(
        project_root, reports_dir, args.ruleset, args.external, external_note, step_failures
    )
    summary_path = reports_dir / "citation-audit-summary.md"
    summary_path.write_text(summary_md, encoding="utf-8")

    integrity = _read_json(reports_dir / "citation-integrity-report.json")
    payload = {
        "engine_root": str(engine_root),
        "project_root": str(project_root),
        "ruleset": args.ruleset,
        "external_check": "run" if args.external else "not_run",
        "citation_integrity_status": str(integrity.get("status", "UNKNOWN")),
        "summary_md": str(summary_path),
        "step_failures": step_failures,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("Cancelled by user. No thesis source file was modified; partial reports may remain under reports/.")
        sys.exit(130)
