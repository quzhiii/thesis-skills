# User Skills (agentskills.io format)

Three intent-level skills that package the 39 deterministic thesis-skills
modules behind goals a student actually has. Each follows the Agent Skills
specification (https://agentskills.io/specification): a `SKILL.md` with
frontmatter, optional `references/` loaded on demand, and `scripts/` that run
the existing engine. The 39 numbered modules remain the single engine source;
these skills only orchestrate them.

| Skill | Intent | Reads/writes |
|---|---|---|
| `thesis-audit/` | Pre-submission audit with prioritized findings | read-only; writes reports only |
| `citation-audit/` | Bib/cite consistency; external check opt-in | read-only; writes reports only |
| `thesis-review-handoff/` | Word<->LaTeX review handoff, feedback ingest, re-check | preview-first; `.docx`/migration writes need confirmation |

## Install

From a full Git checkout or repository source ZIP (Python 3.10+), not a Python wheel/sdist. Host discovery varies by version. OpenCode/Codex install paths were checked; Claude/OpenClaw/npx real host invocation is NOT_RUN. Back up existing customizations before replacing matching skill directories:

```bash
# opencode (global skills dir)
python install_openclaw.py skills --host opencode

# other hosts
python install_openclaw.py skills --host codex
python install_openclaw.py skills --host claude
python install_openclaw.py skills --host agents        # ~/.agents/skills (shared)

# or any explicit directory
python install_openclaw.py skills --target <dir>
```

The installer copies each `skills/<name>/` directory into the host's skills
folder and writes an `engine.json` pointer recording where the thesis-skills
engine lives on this machine, so the scripts keep working after installation.
No personal absolute paths are stored in this repository; the pointer is
created locally, per machine, at install time.

Skill discovery paths used by hosts (verify with your host's docs):
opencode reads `~/.config/opencode/skills`, `~/.agents/skills` and project
`.opencode/skills`; codex reads `~/.codex/skills`; claude reads
`~/.claude/skills`.

## After editing a skill

Re-run the installer to refresh installed copies. `engine.json` is regenerated
with the same engine root.

## Uninstall

Delete the three skill folders from the host skills directory, e.g.
`~/.config/opencode/skills/thesis-audit`. Nothing else is written outside the
skills directory and the project-local `reports/` folders at run time.
