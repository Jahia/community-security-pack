# CLAUDE.md

@AGENTS.md

## Notes for Claude Code

- `AGENTS.md`, imported above, is the guide for this repository. Update `AGENTS.md`, not this
  file, when a rule or a procedure changes, so that the other agents read the same rules.
- Use the `jahia-env` skill of Cortex to start, reset or remove a lab, and run its tools as
  `cd ~/cortex && mise exec -- <tool>`.
- Use the `plain-technical-english` skill when you change `README.md` or `AGENTS.md`, and run its
  linter:
  `python3 ~/cortex/.claude/skills/plain-technical-english/scripts/style_check.py README.md`.
- Ask the maintainer before you reset or remove a lab: a lab can be in use.
