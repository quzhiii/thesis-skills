# Reading citation-audit reports

## citation-integrity-report.json / .md (the core)

`summary` counts that matter:

- `missing_cited_keys`: cited in text, missing from bib (blocking).
- `duplicate_bib_keys`: same key defined multiple times (blocking when
  conflicting metadata).
- `unused_bib_entries`: in bib, never cited.
- `field_warnings`: missing DOI / journal / publisher etc.
- `latex_log_warnings`: citation problems found in an existing compile log.

`status` is `PASS`, `WARN` or `BLOCK` - a business result, not a crash.

## citation-issues.csv

One row per issue: `severity, code, category, file, line, message,
suggested_action`. Use file+line verbatim when presenting; codes are stable
(`CI-MISSING-KEY`, `CI-DUPLICATE-KEY-CONFLICT`, `CI-MISSING-DOI`,
`CI-UNUSED-BIB-ENTRY`, `CI-MISSING-LABEL`, ...).

## claim-citation-triage-report.json

`entries[]` each link a claim to its citation: `triage_label`
(`SUPPORTED`/`WEAK`/`ORPHANED`/`UNVERIFIABLE`), `triage_score`,
`claim_context`, `file`, `line`, `citation_key`,
`hallucination_risk_label`, `support_review_label`. ORPHANED means the cited
key has no bibliography entry. WEAK pairs need the author's judgement; quote
the `claim_context` when presenting.

## hallucination-risk-report.json / high-risk-references.csv

Rows: `citation_key, risk_label, hallucination_risk_score, title, year, doi,
evidence_summary, recommended_action`.

- `HIGH_RISK`: local evidence could not support the entry.
- `UNSUPPORTED`: nothing verified it. Without an external run this is the
  expected label for most entries - it means UNKNOWN, not fake.
- The `recommended_action` column is written for humans; pass it through.

## external-verification-report.json (only with --external)

`entries[]` with per-provider evidence (Crossref / OpenAlex / Semantic
Scholar) and an overall `verification_status`. Statuses that mean "not
confirmed": `UNKNOWN`, `UNVERIFIED`, `NOT_FOUND`, `ERROR`, `SKIPPED`. Count
them and say "stays UNKNOWN, verify manually". Also generated:
`missing-doi-candidates.csv` (candidate DOIs to check by hand) and
`url-verification-report.json` (bib URL liveness).

## reference-audit-ledger (28/31 outputs)

The per-reference ledger: where each key is cited, its integrity findings,
risk label and triage link. The HTML version
(`reference-audit-ledger.html`) is the artifact to hand to an advisor.
