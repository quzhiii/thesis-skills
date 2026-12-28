# Final Audit HTML

## Module

`30-final-audit-html/build_final_audit_html.py`

## Purpose

Generate a Swiss-inspired static HTML reading surface for `reports/final-audit-report.json`. JSON remains the source of truth.

## Usage

```bash
python 30-final-audit-html/build_final_audit_html.py \
  --project-root thesis
```

When using `--input` on a saved bundle, keep its evidence files beside the input JSON. Links are relative to the HTML output, even if `--output` points elsewhere. Missing evidence is shown as `UNKNOWN` without a link; the renderer does not borrow files from another project.

## Output

- `reports/final-audit-report.html`

## Current Surface

- overall verdict hero
- KPI row
- dimension matrix
- blocking issues
- warnings
- next actions
- source artifact links
- related report links to `index.html`, `readiness-report.json`, `reference-audit-ledger.html`, and `claim-citation-triage.html`
- narrow-screen responsive reading layout

## Boundaries

- Static HTML only.
- No frontend framework.
- No hosted backend.
- No source mutation.
- Does not replace `final-audit-report.json`.
