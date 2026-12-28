# Installing the Thesis Skills user skills

Three user-level skills (`thesis-audit`, `citation-audit`,
`thesis-review-handoff`) package the deterministic thesis-skills checkers
behind intents you can hand to a local coding agent. They follow the Agent
Skills format (https://agentskills.io/specification): each is a folder with a
`SKILL.md`, `references/` and `scripts/`.

Status legend used below: **VERIFIED** = actually tested on this repository
state; **DRAFT / NOT_RUN** = documented but not yet executed end to end
(publishing/pushing is gated on release approval).

## 1. Install from full repository source (no Node needed)

Use a Git checkout or the full repository ZIP. Python wheel and sdist are CLI distributions; they intentionally omit `install_openclaw.py` and `skills/`. They cannot install native Skills directly.

The installer and path checks are distinct from a live agent/model invocation. OpenCode/Codex paths are checked; Claude/OpenClaw/npx live host calls remain NOT_RUN.

```bash
git clone https://github.com/quzhiii/thesis-skills.git
cd thesis-skills
python install_openclaw.py skills --host opencode    # or codex / claude / agents
```

`--host` maps to the host's default skills directory:

| Host | Directory (Windows) | Discovery verified against |
|---|---|---|
| opencode | `%USERPROFILE%\.config\opencode\skills` | opencode docs (skills), also reads `~/.agents/skills` and project `.opencode/skills` |
| codex | `%USERPROFILE%\.codex\skills` | codex CLI 0.179.0 local feature list |
| claude | `%USERPROFILE%\.claude\skills` | path only; load behavior NOT_RUN |
| agents | `%USERPROFILE%\.agents\skills` | shared dir read by opencode |
| openclaw | `%USERPROFILE%\.openclaw\skills` | legacy module installer target |

Use `--target <dir>` for any other location (including a project-local
`.opencode/skills`). The installer writes an `engine.json` pointer into each
installed skill folder recording where the thesis-skills engine lives on this
machine; that is how the scripts locate the checkers after installation.
After installing, restart/reload the agent host so it rescans skills.

Locked version: `git checkout v3.6.0` before installing once the tag exists
(the installer records the manifest version in `engine.json`). Update: follow the [safe Git/ZIP update instructions](../README.md#updating-your-local-copy), then re-run the same install command. Back up customized Skill directories first: the installer removes and replaces matching directories. Uninstall: delete the three skill
folders from the host skills directory; nothing else is installed outside
that directory.

## 2. Manual install without Python (VERIFIED for layout)

Copy each `skills/<name>/` folder into the host skills directory by hand.
Python 3.10+ is still needed to *run* the skill scripts (standard library
only, no pip packages). Without an engine pointer (`engine.json`), set
`THESIS_SKILLS_HOME` to the cloned repository path, or pass
`--engine-root <repo>` when invoking a script.

## 3. `npx skills add quzhiii/thesis-skills` (DRAFT / NOT_RUN)

The skills.sh CLI (https://skills.sh/docs/cli, checked 2026-12-26) installs
from a GitHub repository:

```bash
npx skills add quzhiii/thesis-skills      # after the skills/ layout is pushed
npx skills update                         # pull newer versions later
DISABLE_TELEMETRY=1                       # opt out of anonymous install counts
```

NOT_RUN and why: this path requires the `skills/` layout to exist on the
public GitHub repository (or a published release tag), and pushing/publishing
is explicitly out of scope for this iteration. The command has not been
executed against `quzhiii/thesis-skills`. Also unverified: how the CLI
chooses which agents to configure and whether it preserves the
`skills/<name>/` layout unchanged - verify both on the first real run, then
flip this section to VERIFIED.

## 4. Host compatibility notes

- Hosts load only the skill `description` at startup and pull the full
  `SKILL.md` body when activated; keep descriptions accurate so the right
  skill triggers.
- Skill IDs come from the folder name (`thesis-audit`, `citation-audit`,
  `thesis-review-handoff`). Keep folder names and frontmatter `name` equal.
- A duplicate ID from another source overrides an earlier one (opencode
  precedence); avoid installing the same skill twice in two scanned paths.
- MCP servers / cloud workbenches: out of scope by design; these skills are
  plain folders executed by your local agent.
