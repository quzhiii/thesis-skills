"""thesis-review-handoff: bounded Word<->LaTeX review handoff and re-check.

Subcommands (all read-only unless a subcommand explicitly says otherwise):

- ``recheck``         run the six core checkers + readiness gate (read-only).
- ``review-package``  build the review snapshot, prioritized queue and triage
                      from existing checker reports (03-latex-review-diff).
- ``ingest-feedback`` normalize advisor feedback (a small JSON file) into
                      structured issues with split actions (04-word-review-ingest).
- ``export-preview``  bounded LaTeX->Word export summary (no files written
                      outside the project's reports/ directory).
- ``export-apply``    the same export with --apply true; requires
                      ``--confirm-apply`` typed exactly.
- ``import-preview``  bounded Word-assets->LaTeX migration preview (no writes).

The Word export/migration is bounded by design: review-friendly export only,
degraded constructs are listed, and no lossless round-trip is promised.
Nothing here performs or guarantees school-rule compliance.

Output: JSON payload on stdout (and engine artifacts under ``reports/``).
Exit 0 = ran (business verdicts inside); exit 2 = environment/input error.
"""

from __future__ import annotations

import argparse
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

BOUNDARY_NOTE = (
    "Boundary: review-friendly export may degrade TikZ figures, complex macros, "
    "some math environments, bibliography styles and cross-references; check the "
    "degraded-constructs list in the export summary. No lossless round-trip and "
    "no automatic school-rule compliance are promised."
)


def _read_json(path: Path) -> dict:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _project_precheck(project_root: Path, need_reports: bool) -> str | None:
    if not project_root.is_dir():
        return (
            "Project directory not found: "
            + str(project_root)
            + ". Check the path (quote it if it contains spaces) and try again."
        )
    if not list(project_root.rglob("*.tex")):
        return (
            "No .tex files found under the project directory. This skill works on "
            "LaTeX projects (the Word side is the export/import boundary)."
        )
    if need_reports and not (project_root / "reports").is_dir():
        return (
            "No reports/ directory found. Run `recheck` first so the review "
            "package has checker reports to build from."
        )
    return None


def _feedback_template() -> str:
    return json.dumps(
        {
            "items": [
                {
                    "source_ref": "advisor-comment-1",
                    "text": "Describe the sampling strategy in more detail here.",
                    "category": "methods",
                    "file": "chapters/02-methods.tex",
                    "line": 3,
                    "old_text": "",
                    "suggestions": [],
                }
            ]
        },
        ensure_ascii=False,
        indent=2,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Bounded Word<->LaTeX review handoff and re-check"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    def _common(sub: argparse.ArgumentParser) -> None:
        sub.add_argument("--project-root", required=True, help="LaTeX thesis project directory")
        sub.add_argument("--engine-root", default=None, help="thesis-skills repo or install root (auto-detected)")
        sub.add_argument("--ruleset", default="university-generic", choices=RULESET_CHOICES)
        sub.add_argument("--timeout-seconds", type=int, default=900)

    _common(subparsers.add_parser("recheck", help="Run core checkers and readiness gate (read-only)"))

    _common(subparsers.add_parser("review-package", help="Build review snapshot, queue and triage from existing reports"))

    ingest = subparsers.add_parser("ingest-feedback", help="Normalize advisor feedback JSON into structured issues")
    _common(ingest)
    ingest.add_argument("--input", required=True, help="Feedback JSON file (items array)")

    export_preview = subparsers.add_parser("export-preview", help="LaTeX->Word export summary, nothing written outside reports/")
    _common(export_preview)
    export_preview.add_argument("--output-file", default=None, help="Target .docx path for the summary (still preview-only)")

    export_apply = subparsers.add_parser("export-apply", help="LaTeX->Word export with --apply true")
    _common(export_apply)
    export_apply.add_argument("--output-file", required=True, help="Target .docx path to write")
    export_apply.add_argument(
        "--confirm-apply",
        required=True,
        help='Must be the exact string "confirm-apply" as user confirmation',
    )

    import_preview = subparsers.add_parser("import-preview", help="Word-assets->LaTeX migration preview (no writes)")
    _common(import_preview)
    import_preview.add_argument("--source-root", required=True, help="Directory holding exported Word assets")
    import_preview.add_argument("--spec", required=True, help="migration.json with explicit from/to mappings")

    args = parser.parse_args()

    try:
        engine_root = find_engine_root(args.engine_root)
    except EngineNotFoundError as error:
        print(str(error))
        return 2

    project_root = Path(args.project_root).expanduser().resolve()
    need_reports = args.command == "review-package"
    precheck_error = _project_precheck(project_root, need_reports)
    if precheck_error:
        print(precheck_error)
        return 2

    reports_dir = project_root / "reports"
    step_failures: list[str] = []

    def _run(relpath: str, extra: list[str], label: str) -> tuple[int, str, str]:
        code, stdout, stderr = run_engine_tool(
            engine_root, relpath, extra, timeout_seconds=args.timeout_seconds
        )
        if code not in (0, 1):
            step_failures.append(
                "{} failed (exit {}): {}".format(label, code, (stderr or "").strip()[-500:])
            )
        return code, stdout, stderr

    if args.command == "recheck":
        code, _out, _err = _run(
            "run_check_once.py",
            [
                "--project-root", str(project_root),
                "--ruleset", args.ruleset,
                "--skip-compile",
            ],
            "recheck",
        )
        if code not in (0, 1):
            print("\n".join(step_failures))
            return 2
        readiness = _read_json(reports_dir / "readiness-report.json")
        payload = {
            "command": args.command,
            "project_root": str(project_root),
            "overall_verdict": str(readiness.get("overall_verdict", "UNKNOWN")),
            "readiness_report": str(reports_dir / "readiness-report.json"),
            "boundary": "Read-only: no thesis source file was modified by recheck.",
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    if args.command == "review-package":
        code, stdout, _err = _run(
            "03-latex-review-diff/review_diff.py",
            ["--project-root", str(project_root)],
            "review-package",
        )
        if code not in (0, 1):
            print("\n".join(step_failures))
            return 2
        artifact = _read_json(reports_dir / "review-diff-artifact.json")
        payload = {
            "command": args.command,
            "project_root": str(project_root),
            "artifact": str(reports_dir / "review-diff-artifact.json"),
            "summary": artifact.get("summary", {}),
            "boundary": "Stage A only: snapshot, queue, triage. No source files are rewritten.",
        }
        if step_failures:
            payload["step_failures"] = step_failures
        print(stdout if stdout.strip() else json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    if args.command == "ingest-feedback":
        input_path = Path(args.input).expanduser().resolve()
        if not input_path.is_file():
            print(
                "Feedback file not found: {}. Expected a JSON file like:\n{}".format(
                    input_path, _feedback_template()
                )
            )
            return 2
        code, stdout, stderr = _run(
            "04-word-review-ingest/feedback_ingest.py",
            ["--project-root", str(project_root), "--input", str(input_path)],
            "ingest-feedback",
        )
        artifact_path = reports_dir / "review-ingest-artifact.json"
        if code not in (0, 1) or not artifact_path.is_file() or not stdout.strip():
            # exit 1 can mean either a business result or a crash in this engine
            # script; a missing artifact or empty output always means failure.
            print("Feedback ingest did not produce an artifact.")
            if stderr.strip():
                print("engine stderr (tail): " + stderr.strip()[-800:])
            print(
                "Recovery: check the feedback file is valid JSON without a UTF-8 "
                "BOM (use UTF-8 without BOM when saving on Windows), then re-run."
            )
            if step_failures:
                print("\n".join(step_failures))
            return 2
        payload = {
            "command": args.command,
            "artifact": str(artifact_path),
            "boundary": "Feedback is normalized into issues; fixes are applied separately, preview first.",
        }
        print(stdout if stdout.strip() else json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    if args.command == "export-preview":
        output_file = (
            Path(args.output_file).expanduser()
            if args.output_file
            else reports_dir / "review-export-preview.docx"
        )
        code, stdout, _err = _run(
            "02-latex-to-word/migrate_project.py",
            [
                "--project-root", str(project_root),
                "--output-file", str(output_file),
                "--apply", "false",
            ],
            "export-preview",
        )
        if code not in (0, 1):
            print("\n".join(step_failures))
            return 2
        report = _read_json(reports_dir / "latex_to_word-report.json")
        payload = {
            "command": args.command,
            "project_root": str(project_root),
            "report": str(reports_dir / "latex_to_word-report.json"),
            "degraded_constructs": report.get("degraded_constructs", report.get("warnings", [])),
            "boundary": BOUNDARY_NOTE,
        }
        print(stdout if stdout.strip() else json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    if args.command == "export-apply":
        if args.confirm_apply != "confirm-apply":
            print(
                "Refusing to write the .docx: pass --confirm-apply confirm-apply "
                "after the user has reviewed the export-preview summary."
            )
            return 2
        output_file = Path(args.output_file).expanduser().resolve()
        code, stdout, _err = _run(
            "02-latex-to-word/migrate_project.py",
            [
                "--project-root", str(project_root),
                "--output-file", str(output_file),
                "--apply", "true",
            ],
            "export-apply",
        )
        if code not in (0, 1):
            print("\n".join(step_failures))
            return 2
        payload = {
            "command": args.command,
            "output_file": str(output_file),
            "report": str(reports_dir / "latex_to_word-report.json"),
            "boundary": BOUNDARY_NOTE,
        }
        print(stdout if stdout.strip() else json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    if args.command == "import-preview":
        source_root = Path(args.source_root).expanduser().resolve()
        spec_path = Path(args.spec).expanduser().resolve()
        if not source_root.is_dir():
            print("Source directory not found: " + str(source_root))
            return 2
        if not spec_path.is_file():
            print(
                "Migration spec not found: {}. It must declare chapter_mappings and "
                "bibliography_mappings with explicit from/to pairs.".format(spec_path)
            )
            return 2
        code, stdout, _err = _run(
            "01-word-to-latex/migrate_project.py",
            [
                "--source-root", str(source_root),
                "--target-root", str(project_root),
                "--spec", str(spec_path),
                "--apply", "false",
            ],
            "import-preview",
        )
        if code not in (0, 1):
            print("\n".join(step_failures))
            return 2
        payload = {
            "command": args.command,
            "boundary": "Preview only: no target files were written. Review the mapping, then ask the user before any --apply true run.",
        }
        print(stdout if stdout.strip() else json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print("Unknown command: " + str(args.command))
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("Cancelled by user. No thesis source file was modified; partial reports may remain under reports/.")
        sys.exit(130)
