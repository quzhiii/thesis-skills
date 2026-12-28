# Contributing

Thanks for your interest in improving Thesis Skills.

## Development Rules

- Keep behavior deterministic.
- Do not add hardcoded school-specific logic outside rulesets.
- Keep checker exit code contract stable:
  - `0` pass
  - `1` quality findings (errors)
  - `2` input/config error
  - `3` runtime failure

## Local Validation Before PR

Run from repository root:

```bash
python run_check_once.py --project-root "examples/minimal-latex-project" --ruleset university-generic --skip-compile
python 90-rules/lint_pack.py --pack-path 90-rules/packs/university-generic
python -m unittest discover -s tests -p "test_*.py"
```

`python -m pytest tests/ -q` runs the same suite if you prefer pytest.

## Reporting Issues

Use the issue templates so maintainers get what they need in one round trip:

- **Installation failure** — Python version, OS, install method, and a sanitized error output
- **Missing rule pack** — school or journal, degree level, guide name and version, and a public link to the requirement
- **False positive** — the checker, ruleset, exact commands, and a synthetic minimal reproduction

What never belongs in an issue or PR: thesis text or abstracts, account or application logs, personal data, screenshots of unpublished manuscripts, or content behind paywalls/logins. The repository's synthetic demo projects under `examples/` reproduce nearly every checker behavior — build your reproduction from those instead.

## Pull Request Checklist

- [ ] README updates if behavior changes
- [ ] No generated runtime artifacts committed (`*-report.json`, `__pycache__`)
- [ ] Rule changes include rationale
- [ ] Reproductions and test fixtures use synthetic content only
- [ ] Validation commands pass
