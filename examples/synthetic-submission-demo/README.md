# Synthetic Submission Demo

**SYNTHETIC CONTENT NOTICE**: every name, title, journal, DOI-like string and result in
this example is invented for testing the agent skills (`thesis-audit`,
`citation-audit`, `thesis-review-handoff`). Nothing here is a real paper, real
person, or real publication. Do not cite, publish, or redistribute it as research.

The project deliberately contains typical pre-submission gaps:

- `missing2024` is cited in a chapter but absent from `ref/refs.bib`.
- `duplicate2024` appears twice with conflicting metadata.
- `wang2021survey` has no DOI and no journal (field warnings).
- `unused2020book` is present in the bibliography but never cited.
- A `\ref{fig:missing}` points to a label that does not exist.
- A `% TODO` marker is left in `chapters/02-methods.tex`.
- The results chapter cites a claim without any citation (claim-citation gap).

This project has no compile log and does not require LaTeX to be installed;
runners treat compile/export evidence as unknown (SKIPPED / evidence missing).

Run the user-level skill script instead of memorizing module commands:

```bash
python skills/thesis-audit/scripts/thesis_audit.py \
  --project-root examples/synthetic-submission-demo
```

Expected artifacts land in `reports/` of the project copy, including
`thesis-audit-summary.md` with a prioritized, evidence-linked issue list.
