# Reading the reports so you can explain them

## readiness-report.json

- `overall_verdict`: `PASS` / `WARN` / `BLOCK`. This is a business result:
  `WARN`/`BLOCK` mean "findings exist", not "the tool crashed".
- `dimensions`: per-area verdict (`references`, `language`, `format`,
  `content`, `compile`, `export`, `review_debt`). `evidence_status: missing`
  means the audit did not produce that evidence - say "not checked here".
- `blockers` / `warnings`: short reasons per dimension.
- `next_actions`: engine-suggested next steps; relay them, do not invent more.
- `sources`: which report files were present or missing when the gate ran.

## citation-integrity-report.md / citation-issues.csv

Human-readable citation findings; the CSV adds `severity, code, file, line,
message, suggested_action` per issue. Important codes:

- `CI-MISSING-KEY`: cited in text but absent from the bibliography (P0).
- `CI-DUPLICATE-KEY-CONFLICT`: same bib key defined more than once (P0).
- `CI-MISSING-DOI` / `CI-MISSING-JOURNAL` / `CI-MISSING-PUBLISHER`: field
  completeness warnings (P1).
- `CI-UNUSED-BIB-ENTRY`: in the bib but never cited (P1).
- `CI-MISSING-LABEL`: `\ref` target without `\label` (P1).

## claim-citation-triage-report.json

Per claim-citation pair: `triage_label` (`SUPPORTED` / `WEAK` / `ORPHANED` /
`UNVERIFIABLE`), `file`, `line`, `claim_context`,
`hallucination_risk_label`. WEAK/ORPHANED pairs are P1 items: quote the claim
context when presenting them so the author can judge quickly.

## high-risk-references.csv

Rows carry `citation_key, risk_label, title, evidence_summary,
recommended_action`. Two readings matter:

- `HIGH_RISK`: local evidence contradicts or cannot support the reference.
- `UNSUPPORTED`: nothing could verify it. With no external check run, most
  unverifiable rows are UNKNOWN - present them as "verify manually", never as
  "this reference is fake".

## check_*-report.json findings

Each finding has `severity` (error/warning/info), `code`, `file`, `line`,
`message`, `suggestion`. Errors become P0, warnings P1. Keep the code (e.g.
`FMT_BROKEN_REF`) in your answer so the author can grep it.

## index.html bundle

The openable entry point: final audit, reference audit ledger, claim-citation
triage. Give the user the path; browsers open it directly, no server needed.

## Presenting results

1. Lead with the verdict and the P0 count, then list P0s with file:line.
2. Group P1s by area (references / format / claims / language).
3. List UNKNOWNs explicitly as "not verified in this audit".
4. Remind: this audit changed nothing (`sources_modified: false`), external
   databases were not queried, and fixes are a separate confirmed step.
