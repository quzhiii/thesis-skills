# Engine: what thesis-audit runs and where reports come from

## Engine resolution

The skill scripts need the `thesis-skills` engine (the repo checkout or a pip
install). Resolution order, first match wins:

1. `--engine-root <path>` passed on the command line.
2. `THESIS_SKILLS_HOME` environment variable.
3. `engine.json` pointer file next to the installed skill (written by the
   installer at install time; contains `engine_root` and `version`).
4. Walk-up discovery: the nearest ancestor of the skill directory or the
   current working directory that contains `run_check_once.py` and
   `90-rules/packs` (covers running from a repo checkout).
5. The running Python interpreter's own install, when thesis-skills was pip
   installed into it.

If nothing matches, the script prints every location it tried plus recovery
options and exits 2. A valid engine root must contain both `run_check_once.py`
and `90-rules/packs/` (with at least one rule pack inside).

## Steps in full mode (default)

| Step | Engine script | Produces |
|---|---|---|
| Core checkers + readiness | `run_check_once.py --skip-compile` | `reports/check_bib_quality-report.json`, `check_references-report.json`, `check_language-report.json`, `check_language_deep-report.json`, `check_format-report.json`, `check_content-report.json`, `readiness-report.json`, `run-summary.json` |
| Local evidence pipeline | `run_evidence_pipeline.py --skip-external` | `final-reference-set-report.json`, `hallucination-risk-report.json`, `high-risk-references.csv`, `claim-citation-triage-report.json/.md/.html/.csv`, `citation-integrity-report.json/.md`, `citation-issues.csv` |
| Final-audit checks | `23-check-final-cleanup`, `25-check-statistical-consistency`, `26-check-manual-anchor` | their reports under `reports/` |
| Report bundle | `27`...`32` builders | `final-audit-report.html`, `reference-audit-ledger.html`, `claim-citation-triage.html`, `index.html` |

`--quick` runs only the first row.

Compile is skipped by design (`--skip-compile`): the audit must work without
LaTeX installed. When no compile log exists, the readiness gate lists compile
evidence as missing, which the summary reports as `UNKNOWN`, not as failure.

## Priority labels used in the summary

- `P0`: blocking issues - cited keys missing from the bibliography, duplicate
  bib keys with conflicting metadata, broken `\ref` targets, checker errors.
- `P1`: warnings worth fixing before submission - missing DOI/journal/publisher
  fields, unused bib entries, weak/orphaned claim-citation pairs, high-risk
  locally flagged references, checker warnings.
- `UNKNOWN`: evidence not produced in this audit (compile, export,
  review-debt) or references that could not be verified. Never guess; report
  them as-is for the human to decide.

## Rulesets

Rule packs live in `<engine>/90-rules/packs/<name>`: `university-generic`
(safe default), `tsinghua-thesis`, `tsinghua-thesis-experimental`,
`demo-university-thesis`, `journal-generic`. The pack decides which main-file
names, chapter globs and bibliography paths are discovered, plus format and
language rules. When the user names a school that has no pack here, say so and
keep `university-generic`; do not borrow another school's pack silently.
