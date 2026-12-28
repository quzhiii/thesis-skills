# Tutorial 1: Pre-submission citation integrity check

This tutorial runs the local Citation Integrity checker on the repository's synthetic demo projects, reads the reports it writes, and shows exactly where the checker stops and human review starts.

What you will do:

1. understand how the checker discovers your files (the "file declarations")
2. run the checker on a clean demo project (`PASS`, exit code 0)
3. run it on a deliberately broken demo project (`BLOCK`, exit code 1)
4. read the JSON / Markdown / CSV reports it writes
5. run it on your own LaTeX project and decide what needs human review

What this tutorial does **not** cover: external metadata verification, hallucination-risk scoring, claim-citation triage, or any automatic fixing. Those are later, separate evidence layers.

Requirements: Python 3.10+. No LaTeX, no API key, no account. Everything stays on your machine.

Evidence in this tutorial was recorded on 2026-12-26, Windows 11, Python 3.11, on the `v3.5.0` code line, using only the repository's synthetic demo projects (no real thesis content).

## Step 0: Get the repository

```bash
git clone https://github.com/quzhiii/thesis-skills.git
cd thesis-skills
```

## Step 1: Understand the file declarations

The checker never guesses where your files are. It reads them from the rule pack you pass with `--ruleset`. Every pack declares its project layout in `rules.yaml` under `project:` — for the built-in `university-generic` pack:

```yaml
project:
  main_tex_candidates:      # checked in priority order
    - main.tex
    - thesis.tex
  chapter_globs:            # chapter files are discovered by these patterns
    - chapters/*.tex
    - data/chap*.tex
  bibliography_files:
    - ref/refs.bib
    - ref/refs-import.bib
```

`10-check-references/check_references.py` reads exactly these three declarations (see its `--help` and the pack docs in [`90-rules/`](../../90-rules/)). If your thesis uses other file names, either rename your files, or copy the pack (`python 90-rules/create_pack.py --pack-id my-school --starter university-generic`) and edit the `project:` section to declare your own layout.

Both demo projects used below follow the default declarations: a `main.tex` at the project root and a bibliography at `ref/refs.bib`.

## Step 2: Run on the clean demo

```bash
python 10-check-references/check_references.py \
  --project-root examples/citation-integrity-clean \
  --ruleset university-generic
```

Actual result: exit code `0`, and four artifacts under `examples/citation-integrity-clean/reports/`:

- `check_references-report.json`
- `citation-integrity-report.json`
- `citation-integrity-report.md`
- `citation-issues.csv`

The Markdown report (actual output):

```text
# Citation Integrity Report

**Status:** PASS

## Summary

- `bib_entries`: 1
- `cited_keys`: 1
- `missing_cited_keys`: 0
- `duplicate_bib_keys`: 0
- `unused_bib_entries`: 0

## Blocking Issues

- None
```

`PASS` means *local consistency holds*: every cited key resolves, no duplicates, no field-level warnings. It does **not** mean the references are real or appropriate — that judgment stays with you.

## Step 3: Run on the broken demo

```bash
python 10-check-references/check_references.py \
  --project-root examples/citation-integrity-broken \
  --ruleset university-generic
```

Actual result: exit code `1`. Exit code 1 here means "quality findings exist" (see [`CONTRIBUTING.md`](../../CONTRIBUTING.md) for the exit-code contract) — it is a business result, not a crash. The demo deliberately contains: a cited key missing from the `.bib` file, a duplicate key with conflicting metadata, a non-numeric year, a malformed and missing DOI, four unused entries, a missing figure label, and an undefined-citation warning in `main.log`.

The Markdown report (actual output, abridged):

```text
# Citation Integrity Report

**Status:** BLOCK

## Summary

- `bib_entries`: 6
- `cited_keys`: 2
- `missing_cited_keys`: 1
- `duplicate_bib_keys`: 1
- `unused_bib_entries`: 4

## Blocking Issues

- `CI-DUPLICATE-KEY-CONFLICT` ref/refs.bib|ref/refs.bib:9 - Duplicate bibliography key `duplicate2024` appears in multiple entries.
- `CI-LOG-UNDEFINED-CITATION` main.tex:5 - Citation undefined during compilation: missing2024
- `CI-MISSING-KEY` main.tex:5 - Citation key `missing2024` is cited but not found in bibliography files.
```

Every finding carries a code, a `file:line` location, and a suggested action — for example the duplicate-key finding lists both conflicting locations (`ref/refs.bib:9` and `ref/refs.bib:17`) so you can compare them directly.

## Step 4: Read the reports

- **`citation-integrity-report.md`** — human-readable summary; start here.
- **`citation-integrity-report.json`** — machine-readable source of truth; each issue has `code`, `severity` (`BLOCK`/`WARN`), `file`, `line`, `evidence`, and `suggested_action`.
- **`citation-issues.csv`** — the same issues in spreadsheet form, for advisor or service handoff.
- **`check_references-report.json`** — the compatibility reference-checker report.

How to triage:

- `BLOCK` issues break local consistency (missing cited key, duplicate key, undefined citation in a compile log). Fix these before submission or advisor handoff.
- `WARN` issues (missing DOI, non-numeric year, unused entry, missing publisher) need **your** decision: your school or journal may not require DOIs, and "unused" may be intentional if BibTeX handles it.
- The checker's suggested actions are review prompts, not verdicts.

## Step 5: Fix and re-run

Fix the underlying files yourself (add the missing entry, merge duplicates, correct fields), then re-run the Step 3 command. When the report shows `PASS` and the exit code returns to `0`, local integrity holds again.

The repository also ships preview-first fixers (for example `20-fix-references/fix_references.py` and the v3.5 bounded auto-fix modules). They always run preview/dry-run first and require explicit confirmation; this tutorial deliberately stops at reading reports, so you stay in control of every edit. Nothing in this workflow edits your files automatically.

## Step 6: Run on your own thesis

```bash
python 10-check-references/check_references.py \
  --project-root path/to/your/thesis \
  --ruleset university-generic
```

If your file names differ from the declared layout, the checker will report that it found nothing — fix the declarations first (Step 1). Chinese-language bibliographies are checked for local consistency the same way; whether entries exist in external databases is a different, opt-in verification layer not covered here.

## The human-review boundary

Citation Integrity is a local consistency checker. Keep these limits in mind:

- It checks only what is declared locally: cited keys vs. bibliography entries, duplicates, field formats, and compile-log warnings.
- It does not query CrossRef, OpenAlex, Semantic Scholar, or any other external database; a `PASS` never certifies that a reference is real, current, or appropriate.
- It never inserts, deletes, or rewrites citations or bibliography entries.
- `BLOCK` and `WARN` are findings to review, not final judgments; suggested actions are prompts for you.

Where to go next: [`docs/quickstart.md`](../quickstart.md) for the full check pipeline, [`docs/examples.md`](../examples.md) for more scenario outputs, and the [before/after demo page](../../site/demo-citation-before-after.html) for a side-by-side view of the two reports used in this tutorial.
