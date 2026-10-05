# Claude Code Skills and Subagents

**Reviewed:** 2026-10-05. Product-specific behavior here comes from the official [Claude Code skills](https://code.claude.com/docs/en/skills), [subagents](https://code.claude.com/docs/en/sub-agents), and [Agent SDK skills](https://code.claude.com/docs/en/agent-sdk/skills) documentation. These settings are not the portable Agent Skills specification.

For the shared `SKILL.md` content contract, see [Agent Skills format](48-agent-skills-specification.md). For the corresponding Codex filesystem and agent settings, see [Codex skills and agents](52-codex-skills-and-agents.md).

## Choose the unit that fits the work

Use a **skill** to provide reusable knowledge or a repeatable task procedure. Claude Code discovers project skills under `.claude/skills/<name>/SKILL.md` and personal skills under `~/.claude/skills/<name>/SKILL.md`. The description helps Claude decide when to use it; users can normally invoke it with `/<name>`. Claude Code supports extra frontmatter such as `disable-model-invocation`, `user-invocable`, `context: fork`, `agent`, `paths`, and `allowed-tools`. These fields are host extensions: Anthropic's claude.ai upload and Skills API accept only the portable specification fields. [Skills locations and frontmatter](https://code.claude.com/docs/en/skills#frontmatter-reference)

Use a **subagent** when a focused task benefits from its own context and tool set, such as repository review or research that returns a bounded result to the main conversation. Claude Code loads project definitions from `.claude/agents/<name>.md` and personal ones from `~/.claude/agents/<name>.md`. The definition's Markdown body is the subagent's system prompt. `name` and `description` are required; optional `tools`, `disallowedTools`, `model`, `maxTurns`, and `skills` configure its behavior. The parent supplies the particular task in its delegation message. [Subagent files](https://code.claude.com/docs/en/sub-agents#write-subagent-files)

Minimal project subagent:

```markdown
---
name: code-reviewer
description: Review a proposed code change for correctness, regression risk, and missing tests when the user asks for a review.
tools: Read, Glob, Grep
---

Review the files named in the delegation request. Inspect relevant callers and tests.
Return only actionable findings with file locations, severity, and the evidence for each.
If there are no findings, say so and describe the review's limits.
```

This agent can read and search, but its tool list provides no editing tool. The parent should delegate the exact files and purpose; an agent definition alone is not a complete task. Check host permissions independently because tool availability, permissions, and policy are separate from prompt text. [Subagent tool configuration](https://code.claude.com/docs/en/sub-agents#available-tools)

## Combining the two

`skills:` in a subagent definition **preloads full skill content** into that subagent at startup. Unlisted skills may still be discoverable through the Skill tool; `skills:` is not an exclusive allowlist. Use it only for reference material the agent routinely needs, because preloading loses the normal context savings. [Preload skills into subagents](https://code.claude.com/docs/en/sub-agents#preload-skills-into-subagents)

A skill with `context: fork` runs its own instructions as a task in a forked subagent; `agent: Explore` selects an agent type. This suits an explicit research procedure, not passive rules like “use these API conventions” that provide no actionable task to the fork. The reverse pattern is a subagent with `skills:` for domain knowledge plus a fresh delegation request. [Run skills in a subagent](https://code.claude.com/docs/en/skills#run-skills-in-a-subagent)

Use `disable-model-invocation: true` when the workflow or user calls for explicit invocation; it prevents automatic skill activation in Claude Code. Do not infer explicit-only routing merely because a skill may lead to a side effect. Authorization is checked when the action is proposed and remains separate from skill routing and tool permissions. `allowed-tools` pre-approves listed tools for the invoking turn; it does not deny other tools. Do not use it as a containment or security policy. [Invocation control](https://code.claude.com/docs/en/skills#control-who-invokes-a-skill) · [Tool permissions](https://code.claude.com/docs/en/skills#pre-approve-tools-for-a-skill)

## Agent SDK and Claude API are different surfaces

The **Claude Agent SDK** exposes the Claude Code agent harness programmatically in Python and TypeScript, including filesystem skills and subagents. The SDK discovers skills from configured user/project setting sources; its `skills` option controls which discovered skills Claude can invoke (`"all"`, exact names, or `[]`). If an explicit `tools` list is supplied, include `Skill` for model invocation. A list of names is not a filesystem sandbox: Read or Bash can still reach files unless separately restricted. Check the SDK's `init` event and `skills` array to verify loading. [Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview) · [Agent SDK skills](https://code.claude.com/docs/en/agent-sdk/skills)

The **Claude Messages API** is a separate client API where an application drives the tool loop (or uses a client tool runner). API-hosted Agent Skills are supplied through a container with code execution and can be uploaded or referenced by skill ID. That is not the same setup path as dropping a skill in `.claude/skills/`, and a Claude Code subagent Markdown file is not an API Agent configuration. [Agent SDK overview: choices](https://code.claude.com/docs/en/agent-sdk/overview) · [API Agent Skills overview](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)

Test a new skill and subagent with requests that should trigger, should not trigger, and would require restraint. Confirm the tool trace, files read, result quality, and whether the delegated agent stayed within its intended task. See [writing and evaluating skills](49-writing-and-evaluating-skills.md).
