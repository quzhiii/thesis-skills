# Release Checklist

This checklist is for publishing `thesis-skills` as a reusable public GitHub repository.

## v3.6.0 Release Contract

The public v3.6.0 line includes:

- bibliography intake from Zotero / EndNote
- Word-to-LaTeX migration and review-friendly LaTeX-to-Word handoff
- deterministic checks for references, language, format, content, and compile evidence
- Citation Integrity, external metadata verification, hallucination-risk screening, and claim-citation support triage
- `PASS / WARN / BLOCK` readiness gating
- final-audit foundation checks and local HTML review surfaces
- bounded, preview-first low-risk fixers
- `33-final-delivery/run_final_delivery.py` for evidence generation, final-audit checks, optional bounded fixes, and bundle rebuild
- reusable university / journal rule packs

## P0 — Repository Alignment

- [x] `README.md` identifies the public line as v3.6.0
- [x] `README.zh-CN.md` identifies the public line as v3.6.0
- [x] `pyproject.toml` version is `3.6.0`
- [x] `skills-manifest.json` version is `3.6.0`
- [x] Roadmap identifies v3.6.0 as the current public baseline
- [x] v3.6.0 entry exists in `CHANGELOG.md`
- [x] Top-level `LICENSE`, `SECURITY.md`, `CONTRIBUTING.md`, and `THIRD_PARTY_NOTICES.md` are present
- [x] CI workflows are present

## P1 — Public Onboarding

- [x] A minimal demo exists under `examples/minimal-latex-project`
- [x] The minimal demo can be run with `--skip-compile` without a local LaTeX installation
- [x] `docs/quickstart.md` documents Windows PowerShell separately where shell commands differ
- [x] A short Chinese beginner entry exists at `START_HERE.zh-CN.md`
- [ ] README / site navigation should make the 3-minute demo the first beginner route and treat full LaTeX setup as the second route
- [ ] Reconcile the default ruleset (`tsinghua-thesis`) with the public beginner examples (`university-generic`) before claiming a zero-surprise default experience

## P2 — Release Verification

Run from repository root before creating the GitHub Release:

1. `python -m pytest tests/ -v`
2. `python run_check_once.py --project-root examples/minimal-latex-project --ruleset university-generic --skip-compile`
3. `python run_fix_cycle.py --project-root examples/minimal-latex-project --ruleset university-generic --apply false`
4. `python 90-rules/lint_pack.py --pack-path 90-rules/packs/university-generic`
5. From a fresh source archive in a separate directory, before running tests or demos there: `python -m build`.
6. Inspect wheel/sdist file lists against `PACKAGE-FILES.txt`, exclude generated local reports, install both in clean virtualenvs, and verify the CLI entrypoints. Check the full source ZIP Skill installer separately. Never reuse earlier binaries or promote an unsigned candidate without fresh hashes.

GitHub Actions should also be green for the release commit across the supported Python matrix.

## P3 — GitHub Release Metadata

Before publishing the release page:

- [ ] Create tag `v3.6.0` at the verified release commit
- [ ] Create GitHub Release `thesis-skills v3.6.0`
- [ ] Use the v3.6.0 changelog entry as the release-note baseline
- [ ] Link the 3-minute quickstart and the public showcase
- [ ] State the product boundary explicitly: CLI-first, report-first, no automatic thesis writing, review-friendly Word export only
- [ ] Mark `v3.6.0` as latest only after owner approval and release verification; pushing site changes to main also triggers Pages.

## Release Blockers

Do not publish a stable release if:

- repository version identifiers disagree
- required tests fail
- the minimal demo exits with runtime/config failure (`2` or `3`)
- release notes describe a capability that is still roadmap-only
- Word export is described as submission-perfect or Word-native when the implemented contract is review-friendly LaTeX-to-Word handoff
