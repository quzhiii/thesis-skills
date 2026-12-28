# Changelog

All notable changes to Thesis Skills are summarized here.

## v3.6.0

- Fixed Windows CRLF checkout builds: a change of line endings alone no longer invalidates protected example reports under the PEP 517 backend. Changed content and stale build files must still be rejected.
- The final-audit HTML links to available evidence relative to its actual output location. Missing evidence, including external checks that were not run, is shown as UNKNOWN instead of a dead link.

- Added three user-level Agent Skills in the standard `skills/<name>/SKILL.md` layout (agentskills.io specification): `thesis-audit` (read-only pre-submission audit with a prioritized, evidence-linked summary and openable HTML bundle), `citation-audit` (local bib/cite consistency with external metadata checks strictly opt-in; unconfirmed references stay UNKNOWN and are never labeled fabricated), and `thesis-review-handoff` (bounded Word↔LaTeX review export, advisor-feedback ingest, review package, re-check; writes need preview plus explicit confirmation).
- Added a shared engine locator used by all skill scripts: engine root resolves from `--engine-root`, `THESIS_SKILLS_HOME`, an installer-written `engine.json` pointer, repository walk-up, or a pip install — so installed skills keep working without personal absolute paths baked into the repo.
- Extended `install_openclaw.py` with a `skills` subcommand (`--host opencode|codex|claude|agents|openclaw` or `--target <dir>`) that installs the three user skills and writes the engine pointer; the legacy 39-module OpenClaw installer behavior is unchanged. `skills-manifest.json` gained a `user_skills` section as the single install source.
- Added `examples/synthetic-submission-demo` (fully synthetic, clearly marked) used by E2E tests for the skills.
- Added `tests/test_user_skills.py` (24 tests): spec compliance of SKILL.md frontmatter, no personal absolute paths, installer behavior, engine resolution including failure recovery, and script-level error paths.
- Added `docs/skills.md` install/distribution guide (Git/manual verified; `npx skills add` documented as draft until the layout is published).

- Tightened wheel/sdist publication: exact CLI resource allowlist, protected synthetic report snapshots, clean-source builds, and a regression for local report leakage.
- Added bilingual safe update guidance and explicit distinction between source Skill installation and CLI-only Python distributions. Added a reproducible synthetic citation report demo.

## v3.5.0

- Fixed wheel/sdist packaging so the `thesis-check` and `thesis-fix` console entries work after a clean `pip install`: the wheel now ships the top-level runner modules, all checker/fixer scripts, rule packs, adapters, and example projects (previously `packages = ["core"]` omitted them, causing `ModuleNotFoundError: No module named 'run_check_once'`).
- Added bounded, preview-first auto-fix modules for final cleanup residue, statistical notation consistency, manual anchor insertion, and truly unused bibliography entries.
- Added `33-final-delivery/run_final_delivery.py` to orchestrate citation evidence generation, final-audit checks, optional bounded fixes, and final report-bundle rebuild in one workflow.
- Extended `run_fix_cycle.py` with `final-audit` and `all` modes so the new low-risk fixers can be reviewed before explicit application.
- Kept local HTML report surfaces for final audit, reference audit, and claim-citation review, with JSON / CSV artifacts remaining the source of truth.
- Kept citation verification conservative: external metadata, hallucination-risk, and claim-citation signals remain evidence for human review rather than automatic truth judgments or citation rewriting.
- Aligned the public README, roadmap, package metadata, manifest, examples, and site surfaces to the v3.5.0 public contract.

## v3.4.1

- Polished local HTML report navigation across `reports/index.html`, `reports/final-audit-report.html`, `reports/reference-audit-ledger.html`, and `reports/claim-citation-triage.html`.
- Added claim-citation HTML P0 / P1 / P2 / P3 review groups and issue-card summaries with evidence, rationale, and suggested action.
- Added deeper report links across readiness / references / claim-citation / final-audit surfaces and narrow-screen readability improvements for local HTML review.
- Kept raw JSON / CSV artifacts explicit as source-of-truth links while improving local handoff UX.
- Kept JSON / Markdown / CSV / CLI contracts unchanged while expanding only the local HTML reading surfaces.
- Calibrated claim-citation support-risk heuristics to avoid duplicating `possible_overclaim` when a `PASS` reference is already flagged by the more specific `possible_topic_mismatch` signal.

## v3.4.0

- Added final-audit foundation checkers for final cleanup residue, statistical notation consistency, and manual `\addcontentsline` / `\phantomsection` anchor review.
- Added `reports/final-audit-report.json` and `reports/reference-audit-ledger.csv` as handoff-oriented aggregation artifacts over existing JSON / CSV evidence.
- Added static local report surfaces: `reports/index.html`, `reports/final-audit-report.html`, and `reports/reference-audit-ledger.html`.
- Enriched claim-citation support review with conservative advisory signals: `possible_topic_mismatch`, `possible_outdated_support`, and `possible_overclaim`.
- Kept JSON / CSV source-of-truth behavior, CLI-first operation, and no automatic thesis or bibliography rewriting.

## v3.3.0

- Added a final reference set layer that parses `.aux` and `.bbl` artifacts, reports unused bib entries vs actually rendered bibliography entries, and falls back to TeX citation parsing when compile artifacts are missing.
- New artifacts: `reports/final-reference-set-report.json`, `reports/final-reference-set-report.csv`, `reports/missing-doi-candidates.json`, `reports/missing-doi-candidates.csv`, `reports/url-verification-report.json`, and `reports/url-verification-flagged.csv`.
- Hardened `18-verify-references/verify_external_references.py` with `--scope final|cited|all`, `--resume`, `--only-key`, and crash-safe partial report writes.
- Expanded external mismatch taxonomy with subtitle, author count/order, year, venue, and volume/issue/pages mismatches; added `CONFIRMED_MATCH` and `LIKELY_MATCH_WITH_METADATA_DIFF` statuses.
- Added deterministic DOI candidate extraction and URL resolution verification for policy / web references.
- Updated the unified evidence pipeline, public docs, manifest, and package metadata for v3.3.0.

## v3.2.0

- Integrated V3.0 hallucination risk and V3.1 claim-citation triage into the readiness gate as advisory dimensions.
- New dimensions in `readiness-report.json`: `hallucination_risk` (advisory) and `claim_citation` (advisory, BLOCK on ORPHANED).
- New unified runner: `run_evidence_pipeline.py` orchestrates all four citation evidence layers in a single command.
- Gate now surfaces up to 9 dimensions (was 7), including the full citation evidence stack.

## v3.1.0

- Added claim-citation support triage that extracts citation context from LaTeX source text, pairs each `\cite{}` with its surrounding sentence, and produces triage labels (`WELL_SUPPORTED`, `SUPPORTED`, `WEAK`, `ORPHANED`, `UNVERIFIABLE`) based on deterministic scoring.
- New CLI: `20-check-claim-citation/check_claim_citation.py` writes `reports/claim-citation-triage-report.json`, `reports/claim-citation-triage.md`, and `reports/claim-citation-triage.csv`.
- Scoring integrates V3.0 hallucination risk labels, bibliography metadata completeness, citation context quality, grouping analysis, and citation frequency — all without LLM.
- Exit code 1 when any claim-citation pair is `ORPHANED` (cited key has no bib entry).
- Three new demo projects: mixed claim-citation patterns, orphaned keys, Chinese references.
- Updated README, Chinese README, roadmap, modules, examples, manifest, and pyproject.toml for v3.1.

## v3.0.0

- Added deterministic hallucination risk scoring per bibliography entry based on local metadata and V2.0 external verification evidence.
- New CLI: `19-check-hallucination-risk/check_hallucination_risk.py` writes `reports/hallucination-risk-report.json` and `reports/high-risk-references.csv`.
- Risk labels: `PASS`, `WARN`, `REVIEW`, `HIGH_RISK`, `UNSUPPORTED`.
- Chinese-language references are marked `UNSUPPORTED` rather than `HIGH_RISK`.
- No LLM usage, no automatic citation rewriting, no live network calls.
- Three new demo projects: field mismatch, fabricated reference, Chinese unsupported.
- Updated README, Chinese README, roadmap, modules, examples, and manifest for V3.0.

## v2.0.0-alpha

- Added external metadata verification for bibliography entries via CrossRef and OpenAlex.
- New CLI: `18-verify-references/verify_external_references.py` writes `reports/external-verification-report.json`.
- Optional bridge flag `--with-external-verification` on `10-check-references/check_references.py`.
- Local JSON cache under `reports/.external-cache/` for repeat runs.
- Alpha scope: no readiness blocking, no hallucination score, no automatic citation rewriting.
- Network failures degrade to `UNAVAILABLE`, never crash the local checker path.

## v2.0.0

- Added Semantic Scholar as the third external verification source alongside CrossRef and OpenAlex.
- Added multi-source consensus candidates using DOI exact match and title similarity.
- Added `generated_at` timestamps to `external-verification-report.json`.
- Added `external_verification` as a readiness advisory dimension while preserving local References blocking logic.
- Updated examples, roadmap, and artifact gallery for the stable external verification workflow.

## v1.0.0

- Stabilized the public README story around citation sync, deterministic checks, safe fixes, readiness gate, and defense preparation.
- Added a runnable minimal LaTeX demo under `examples/minimal-latex-project` for `--skip-compile` quickstart validation.
- Hardened rule-pack documentation and module references for public use.
- Documented the boundary that Thesis Skills checks and prepares thesis workflows; it does not generate thesis content.

## v1.1.0

- Added the local-first Citation Integrity Engine under `10-check-references`.
- Added `reports/citation-integrity-report.json` alongside the compatibility `check_references-report.json`.
- Added local checks for missing cited keys, unused bibliography entries, duplicate key conflicts, BibTeX field warnings, DOI/year shape warnings, and local undefined-citation log evidence.
- Integrated Citation Integrity evidence into the References dimension of the readiness gate.

## v1.2.0

- Added Markdown and CSV Citation Integrity outputs for review-friendly service reports.
- Added a clean Citation Integrity demo alongside the intentionally broken demo.

## v0.8.x

- Added defense preparation workflows for outlines, figure inventories, candidate visuals, and talk notes.
- Improved static showcase and rule-pack scorecard/lint/completeness tooling.

## v0.7.x

- Added the `PASS / WARN / BLOCK` readiness gate.
- Hardened review-summary and feedback-ingest workflows.

## v0.6.0

- Added review-friendly LaTeX-to-Word export.
- Added compile-log parsing and review-loop workflows.

## v0.5.x

- Added deterministic and deep language review.
- Added selective patch previews for safer fixes.

## v0.4.0

- Added EndNote XML/RIS/BibTeX import.
- Added DOI deduplication and stable `refNNN` reference IDs.

## v0.3.0

- Restructured the public repository.
- Added bilingual README coverage, CI, and Zotero-first bibliography workflow.
