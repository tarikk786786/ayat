# 07 — Skill format and installation

## Agent Skills format

A skill is a directory containing `SKILL.md` with YAML front matter (`name`, `description`) and focused instructions. Supporting files may live beside it in `scripts/`, `references/` or `assets/`. Skills should be narrow, independently useful and described clearly so the agent can select them appropriately.

## Antigravity

For the Antigravity IDE, put workspace skills here:

```text
<repository-root>/.agents/skills/<skill-folder>/SKILL.md
```

Antigravity's documented global skill folder is `~/.gemini/config/skills/<skill-folder>/`. Check the current Antigravity Customizations/Skills panel to confirm discovery. Mention a skill by name in the prompt when you need to explicitly activate it. Keep skill descriptions specific and include negative triggers to reduce incorrect activation.

## Claude Code

For Claude Code project skills, copy the same skill folders here:

```text
<repository-root>/.claude/skills/<skill-folder>/SKILL.md
```

Personal/global Claude Code skills use `~/.claude/skills/`. The skill format is broadly compatible, but discovery directories and product behaviour are not identical.

## Installing this pack

1. Extract the ZIP into the target repo, preserving existing files.
2. Confirm `.agents/skills/` exists directly under repository root.
3. Validate each `SKILL.md` with `scripts/validate_skill_pack.py`.
4. Reload/restart the agent context if required by the IDE.
5. Check the agent's skills/customizations view.
6. Read each skill as needed; do not assume the agent has loaded all long skill bodies automatically.

## Important limitation

Attaching a ZIP is not the same as installing workspace skills. The agent must extract/copy the files into the expected folder and verify discovery. This kit includes a bootstrap prompt to perform that step. Do not claim automatic activation until verified.

## Official references

- Antigravity Agent Skills: https://antigravity.google/docs/skills/
- Antigravity IDE skills: https://antigravity.google/docs/ide/skills/
- Antigravity skill locations and invocation: https://antigravity.google/docs/skills/
- Claude Code Agent Skills overview: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview
- Agent Skills specification reference: https://github.com/microsoft/skills/blob/main/.github/docs/skills.md
