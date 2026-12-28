from __future__ import annotations

import json
from html.parser import HTMLParser
import subprocess
import sys
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

from core.final_audit import FINAL_AUDIT_SOURCES, build_final_audit_report
from core.final_audit_html import render_final_audit_html, write_final_audit_html
from tests.helpers import materialize_project, workspace_tempdir


ROOT = Path(__file__).resolve().parents[1]
CLI_SCRIPT = ROOT / "30-final-audit-html" / "build_final_audit_html.py"


class _RenderedLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []
        self.labels: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a" and "href" in dict(attrs):
            self.hrefs.append(dict(attrs)["href"])

    def handle_data(self, data):
        self.labels.append(data.strip())


class FinalAuditHtmlTest(unittest.TestCase):
    def test_render_outputs_swiss_inspired_sections(self) -> None:
        html = render_final_audit_html(
            {
                "overall_verdict": "WARN",
                "summary": {
                    "headline": "Final audit verdict: WARN",
                    "dimension_count": 3,
                    "blocker_count": 0,
                    "warning_count": 2,
                    "missing_required_evidence_count": 0,
                    "source_of_truth": "JSON remains authoritative.",
                },
                "dimensions": {
                    "final_cleanup": {
                        "title": "Final cleanup",
                        "verdict": "PASS",
                        "evidence_status": "present",
                        "reason": "checker reported no findings",
                        "source": "final-cleanup-report.json",
                        "summary": {"checker": "check_final_cleanup"},
                    },
                    "readiness": {
                        "title": "Readiness gate",
                        "verdict": "WARN",
                        "evidence_status": "missing",
                        "reason": "optional evidence missing",
                        "source": "readiness-report.json",
                    },
                },
                "blockers": [],
                "warnings": [
                    {
                        "dimension": "readiness",
                        "title": "Readiness gate",
                        "verdict": "WARN",
                        "evidence_status": "missing",
                        "reason": "optional evidence missing",
                        "source": "readiness-report.json",
                    }
                ],
                "next_actions": ["Generate or repair evidence for readiness."],
                "sources": [
                    {
                        "id": "final_cleanup",
                        "title": "Final cleanup",
                        "path": "final-cleanup-report.json",
                        "status": "present",
                        "required": True,
                    }
                ],
            }
        )

        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn("终稿<br>审计", html)
        self.assertIn("data-lang-btn=\"zh\"", html)
        self.assertIn("data-lang-btn=\"en\"", html)
        self.assertIn("Dimension Matrix", html)
        self.assertIn("维度矩阵", html)
        self.assertIn("Blocking Issues", html)
        self.assertIn("阻断问题", html)
        self.assertIn("Warnings", html)
        self.assertIn("警告问题", html)
        self.assertIn("Source Artifacts", html)
        self.assertIn("源产物", html)
        self.assertIn("Related Reports", html)
        self.assertIn("相关报告", html)
        self.assertIn("readiness-report.json", html)
        self.assertIn("final-cleanup-report.json", html)
        self.assertIn('id="warning-issues-zh"', html)
        self.assertIn('id="warning-issues-en"', html)
        self.assertIn("reference-audit-ledger.html#evidence-rows-zh", html)
        self.assertIn("reference-audit-ledger.html#evidence-rows-en", html)
        self.assertIn("claim-citation-triage.html#zh-review-groups", html)
        self.assertIn("claim-citation-triage.html#en-review-groups", html)
        self.assertIn("终稿清理检查", html)
        self.assertIn("缺少可选证据", html)

    def test_issue_cards_have_risk_level_css_classes(self) -> None:
        html = render_final_audit_html(
            {
                "overall_verdict": "WARN",
                "summary": {
                    "headline": "Final audit verdict: WARN",
                    "dimension_count": 1,
                    "blocker_count": 0,
                    "warning_count": 2,
                    "missing_required_evidence_count": 0,
                },
                "dimensions": {
                    "final_cleanup": {
                        "title": "Final cleanup",
                        "verdict": "WARN",
                        "evidence_status": "present",
                        "reason": "residue found",
                        "source": "final-cleanup-report.json",
                    },
                },
                "blockers": [],
                "warnings": [
                    {
                        "dimension": "final_cleanup",
                        "title": "Final cleanup",
                        "verdict": "WARN",
                        "evidence_status": "present",
                        "reason": "TODO marker found",
                        "source": "final-cleanup-report.json",
                        "risk_level": "P0",
                    },
                    {
                        "dimension": "statistical_consistency",
                        "title": "Statistical consistency",
                        "verdict": "WARN",
                        "evidence_status": "present",
                        "reason": "mixed notation",
                        "source": "statistical-consistency-report.json",
                        "risk_level": "P1",
                    },
                ],
                "next_actions": ["Review final cleanup."],
                "sources": [],
            }
        )

        self.assertIn("risk-level-p0", html)
        self.assertIn("risk-level-p1", html)

    def test_html_has_accessibility_features(self) -> None:
        html = render_final_audit_html(
            {
                "overall_verdict": "PASS",
                "summary": {
                    "headline": "Final audit verdict: PASS",
                    "dimension_count": 0,
                    "blocker_count": 0,
                    "warning_count": 0,
                    "missing_required_evidence_count": 0,
                },
                "dimensions": {},
                "blockers": [],
                "warnings": [],
                "next_actions": [],
                "sources": [],
            }
        )

        self.assertIn('id="main-content"', html)
        self.assertIn('tabindex="-1"', html)
        self.assertIn("focus-visible", html)
        self.assertIn("skip-to-content", html.lower())

    def test_html_has_print_styles(self) -> None:
        html = render_final_audit_html(
            {
                "overall_verdict": "PASS",
                "summary": {
                    "headline": "Final audit verdict: PASS",
                    "dimension_count": 0,
                    "blocker_count": 0,
                    "warning_count": 0,
                    "missing_required_evidence_count": 0,
                },
                "dimensions": {},
                "blockers": [],
                "warnings": [],
                "next_actions": [],
                "sources": [],
            }
        )

        self.assertIn("@media print", html)

    def test_evidence_targets_and_unknowns_follow_output_location(self) -> None:
        absent = {"external_verification", "doi_candidates", "url_verification"}
        with workspace_tempdir("final-audit-links-") as base:
            project = base / "课题 #1"
            reports = project / "reports"
            reports.mkdir(parents=True)
            present = set()
            missing = set()
            for spec in FINAL_AUDIT_SOURCES:
                target = project / spec.path
                if spec.id in absent:
                    missing.add(target.name)
                else:
                    target.write_text("{}", encoding="utf-8")
                    present.add(target.name)
            payload = build_final_audit_report(project, "university-generic")
            raw = reports / "final-audit-report.json"
            raw.write_text(json.dumps(payload), encoding="utf-8")
            for output in (reports / "audit.html", base / "output" / "nested" / "audit.html"):
                with self.subTest(layout=output.parent.name):
                    write_final_audit_html(raw, output)
                    parsed = _RenderedLinks()
                    rendered = output.read_text(encoding="utf-8")
                    parsed.feed(rendered)
                    self.assertNotIn(str(base), rendered)
                    targets = set()
                    for href in parsed.hrefs:
                        target = (output.parent / unquote(urlsplit(href).path)).resolve()
                        if target.name in present | missing:
                            self.assertNotIn(target.name, missing)
                            self.assertEqual(target, (reports / target.name).resolve())
                            self.assertTrue(target.is_file())
                            targets.add(target.name)
                    self.assertEqual(targets, present)
                    for name in missing:
                        self.assertIn("UNKNOWN · " + name, parsed.labels)

    def test_cli_explicit_bundle_does_not_borrow_evidence_from_project(self) -> None:
        with workspace_tempdir("final-audit-two-projects-") as base:
            project = base / "new-project"
            reports = project / "reports"
            reports.mkdir(parents=True)
            bundle = base / "导出 #1"
            bundle.mkdir()
            name = "final-cleanup-report.json"
            only_in_project = "manual-anchor-report.json"
            for filename in (name, only_in_project):
                (reports / filename).write_text("{}", encoding="utf-8")
            # The selected archived JSON claims both were present; only one
            # companion survives in THIS bundle, with intentionally distinct bytes.
            (bundle / name).write_text('{"archived":true}', encoding="utf-8")
            selected = bundle / "snapshot #1.json"
            selected.write_text(json.dumps(build_final_audit_report(project, "university-generic")), encoding="utf-8")
            out = project / "rendered" / "detail.html"
            proc = subprocess.run(
                [sys.executable, str(CLI_SCRIPT), "--project-root", str(project),
                 "--input", str(selected), "--output", str(out)], capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            parsed = _RenderedLinks()
            parsed.feed(out.read_text(encoding="utf-8"))
            targets = {(out.parent / unquote(urlsplit(h).path)).resolve() for h in parsed.hrefs}
            self.assertIn((bundle / name).resolve(), targets)
            self.assertIn(selected.resolve(), targets)
            self.assertNotIn((reports / name).resolve(), targets)
            self.assertFalse(any(t.name == only_in_project for t in targets))
            self.assertIn("UNKNOWN · " + only_in_project, parsed.labels)

    def test_missing_or_stale_evidence_does_not_become_a_link(self) -> None:
        with workspace_tempdir("final-audit-stale-") as base:
            reports = base / "reports"
            reports.mkdir()
            cleanup = reports / "final-cleanup-report.json"
            cleanup.write_text("{}", encoding="utf-8")
            raw = reports / "final-audit-report.json"
            raw.write_text(json.dumps(build_final_audit_report(base, "university-generic")), encoding="utf-8")
            # One file disappeared since the audit; another appeared too late.
            cleanup.unlink()
            (reports / "missing-doi-candidates.json").write_text("{}", encoding="utf-8")
            output = reports / "audit.html"
            write_final_audit_html(raw, output)
            parsed = _RenderedLinks()
            parsed.feed(output.read_text(encoding="utf-8"))
            for name in (cleanup.name, "missing-doi-candidates.json"):
                self.assertFalse(any(name in href for href in parsed.hrefs))
                self.assertIn("UNKNOWN · " + name, parsed.labels)

    def test_write_and_cli_generate_html(self) -> None:
        with workspace_tempdir("final-audit-html-") as base:
            project = materialize_project(
                base / "project",
                {
                    "reports/final-audit-report.json": json.dumps(
                        {
                            "overall_verdict": "PASS",
                            "summary": {
                                "headline": "Final audit verdict: PASS",
                                "dimension_count": 3,
                                "blocker_count": 0,
                                "warning_count": 0,
                                "missing_required_evidence_count": 0,
                                "source_of_truth": "JSON reports remain authoritative.",
                            },
                            "dimensions": {},
                            "blockers": [],
                            "warnings": [],
                            "next_actions": [],
                            "sources": [],
                        },
                        ensure_ascii=False,
                    )
                },
            )
            write_final_audit_html(
                project / "reports" / "final-audit-report.json",
                project / "reports" / "custom-final-audit-report.html",
            )
            result = subprocess.run(
                [sys.executable, str(CLI_SCRIPT), "--project-root", str(project)],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            default_output = project / "reports" / "final-audit-report.html"
            custom_output = project / "reports" / "custom-final-audit-report.html"
            default_exists = default_output.exists()
            custom_exists = custom_output.exists()
            html = default_output.read_text(encoding="utf-8")

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(default_exists)
        self.assertTrue(custom_exists)
        self.assertIn("Final audit verdict: PASS", html)
        self.assertIn("终稿<br>审计", html)
        self.assertIn("总体结论", html)


if __name__ == "__main__":
    unittest.main()
