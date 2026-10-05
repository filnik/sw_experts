# Agent Skills: Portable Format and Host Boundaries

**Reviewed:** 2026-10-05. This guide describes the open [Agent Skills specification](https://agentskills.io/specification), not an installation path or permission model shared by every agent product.

## The portable package

A skill is a directory with a required `SKILL.md`. It may include `scripts/` (helpers), `references/` (material read on demand), and `assets/` (templates or data). `SKILL.md` starts with YAML frontmatter and continues with Markdown instructions. The specification requires `name` and `description`. The name must match its parent directory, use lowercase letters, digits, and single hyphens, and be at most 64 characters. The description must be nonempty, at most 1024 characters, and explain both capability and when to use it. Optional portable fields are `license`, `compatibility`, `metadata` (string-to-string map), and experimental `allowed-tools`. [Specification](https://agentskills.io/specification)

```text
csv-summary/
└── SKILL.md
```

```markdown
---
name: csv-summary
description: Summarize a CSV dataset and explain its key metrics. Use when the user asks for a concise analysis of a CSV file.
---

# CSV summary

Read the user's question and inspect the CSV columns before calculating metrics.
Check missing values and state which rows were excluded. Return the requested
summary with the numbers and a short explanation of the calculation.
```

This is a complete portable package. Add `references/`, `scripts/`, or `assets/` only when the workflow needs them, then link the resource from `SKILL.md` at the point of use. Prefer relative links from the skill root and short, focused references. [Specification: file references](https://agentskills.io/specification#file-references)

## Discovery is a host responsibility

The format defines what is inside a skill directory; it does **not** mandate where a host installs skills. The [client implementation guide](https://agentskills.io/client-implementation/adding-skills-support) suggests project and user scopes, including `.agents/skills/`, but calls the latter a convention. A client chooses its search paths, collision precedence, trust gate, activation mechanism, and execution environment. Test the target host rather than treating a path in one product as universal.

MCP now has a separate, official [Skills extension](https://modelcontextprotocol.io/extensions/skills/overview) (`io.modelcontextprotocol/skills`; SEP-2640 is Final). It uses the Agent Skills **content format** and defines discovery and retrieval from an MCP server through `skills/list`, `skills/get`, and Resources. Host support is still being implemented, so a valid local `SKILL.md` does not imply a given MCP client can load it remotely. The extension's host approval and integrity requirements apply to MCP-served skills. [Skills Over MCP working group](https://modelcontextprotocol.io/community/working-groups/skills-over-mcp)

The intended loading sequence is: disclose names and descriptions, activate one relevant `SKILL.md`, then read its referenced files or run bundled scripts as needed. This is progressive disclosure, not a guarantee that a model will pick the right skill. Clear descriptions and behavioral tests matter. [Agent Skills overview](https://agentskills.io/home) · [Client implementation guide](https://agentskills.io/client-implementation/adding-skills-support)

## Extensions and permissions

| Scope | Example | Meaning |
|---|---|---|
| Portable spec | `name`, `description`, `license`, `compatibility`, `metadata` | Standard frontmatter; host support for optional data varies. |
| Experimental spec | `allowed-tools` | A request for pre-approved tools; implementations may interpret or ignore it. |
| Claude Code | `disable-model-invocation`, `context: fork`, `agent`, `paths` | Claude Code-specific invocation and context behavior. |
| Codex | `agents/openai.yaml` beside `SKILL.md` | Optional Codex UI metadata and invocation policy, outside the portable `SKILL.md` contract. |

For Codex filesystem discovery and custom agents, see [Codex skills and agents](52-codex-skills-and-agents.md). For Claude's extensions, see [Claude Code skills and subagents](50-claude-code-agents-and-skills.md).

Claude Code accepts additional frontmatter, but Anthropic states that claude.ai uploads and its Skills API accept only the six specification fields. Thus a Claude Code skill using `context: fork` is not directly portable as an upload. [Claude Code frontmatter reference](https://code.claude.com/docs/en/skills#frontmatter-reference)

`allowed-tools` is particularly easy to misread. The specification labels it experimental and says support varies. In Claude Code it **pre-approves** listed tools for the invoking turn; it does not restrict the remaining tool set. Permission rules and sandbox policy still need independent enforcement. Review untrusted skill instructions and scripts before loading or running them; a repository skill can introduce prompt injection and executable code. [Specification](https://agentskills.io/specification#allowed-tools-field) · [Claude Code tool permissions](https://code.claude.com/docs/en/skills#pre-approve-tools-for-a-skill) · [Client trust guidance](https://agentskills.io/client-implementation/adding-skills-support#trust-considerations)

For strict format validation, the specification points to `skills-ref validate ./csv-summary`. That checks the package shape; it does not show whether the agent selects or follows the skill well. [Specification: validation](https://agentskills.io/specification#validation)
