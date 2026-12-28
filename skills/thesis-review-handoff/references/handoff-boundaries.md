# Handoff boundaries and schemas

## Export profile (02-latex-to-word, review-friendly)

Primary supported mode: review-friendly export for advisors and committee
review. Expected degradations (the export report lists them per project):

| LaTeX feature | Review-friendly behavior |
|---|---|
| TikZ figures | omitted; listed as unsupported |
| Custom macros | expanded when simple; warned when complex |
| Math environments (`align`, `gather`) | converted to Word equation fields; layout may shift |
| Bibliography / citations | raw `[1]` style or basic author-year; no CSL guarantee |
| Cross-references (`\ref`, `\cite`) | may become static text |

Submission-friendly export is a future contract, not a current promise. Do
not promise journal-template compliance.

## Import direction (01-word-to-latex)

Word assets are mapped into the LaTeX project through an explicit
`migration.json` (declare `chapter_mappings` and `bibliography_mappings` as
from/to pairs). Always preview first (`--apply false`); the preview prints the
planned mapping without writing. Runs that write require user confirmation in
the conversation, and the originals must be preserved by the caller.

## Feedback JSON schema (04-word-review-ingest)

```json
{
  "items": [
    {
      "source_ref": "advisor-comment-1",
      "text": "Describe the sampling strategy in more detail here.",
      "category": "methods",
      "file": "chapters/02-methods.tex",
      "line": 3,
      "old_text": "",
      "suggestions": []
    }
  ]
}
```

Only `text` is strictly required; `file`/`line` make the item actionable.
Short or hedged texts (`maybe`, `consider`, fewer than 3 words) are flagged
`ambiguous: true` and routed to human review instead of mechanical fixing.
The ingest artifact splits actions: mechanical candidates vs.
review-required - relay that split honestly.

## Review package (03-latex-review-diff)

Stage A only: snapshot of source scope, prioritized queue from existing
checker findings, cluster-based triage. It rewrites nothing; advisor
judgement and semantic concerns stay human.

## Confirmation policy

- `export-preview`, `import-preview`, `ingest-feedback`, `recheck`,
  `review-package`: read-only or `reports/`-only writes; safe to run.
- `export-apply`: needs `--confirm-apply confirm-apply` AND the user's
  explicit go-ahead in conversation.
- Originals are never deleted by this skill; the caller decides about backups.
