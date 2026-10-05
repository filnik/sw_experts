# Codex skills, instructions, and subagents

**Reviewed:** 2026-10-05. This page describes **Codex/ChatGPT desktop, CLI, and IDE configuration**, not an application built with the OpenAI Agents SDK. The managed Agents API and the lower-level Responses API have their own runtime and multi-agent settings. Choose the surface first. [Codex AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md), [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents), [OpenAI agent runtime comparison](https://developers.openai.com/api/docs/guides/agents).

## Four distinct building blocks

| Building block | Purpose | Where it lives |
| --- | --- | --- |
| `AGENTS.md` | Persistent working instructions for Codex in a directory tree | Global `~/.codex/AGENTS.md`; repository and nested directories |
| Skill | Reusable task workflow, loaded when named or matched by description | `SKILL.md` with YAML `name` and `description`, optional resources |
| Custom agent | A spawned Codex agent role with instructions and configuration | Standalone TOML in `~/.codex/agents/` or `.codex/agents/` |
| Subagent workflow | Coordinator delegates a bounded task and combines results | Triggered by a direct request or applicable instructions; uses built-in or custom agents |

These files do different jobs. A skill does not itself create a parallel agent, and an `AGENTS.md` file does not implement an application agent runtime. [Build skills](https://learn.chatgpt.com/docs/build-skills), [Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents).

## AGENTS.md discovery

Codex reads instructions before work, combining global guidance with files from the repository root down to the current directory. At each directory it prefers `AGENTS.override.md`, then `AGENTS.md`, then configured fallback names, including at most one file per directory. Files nearer the working directory appear later and can override earlier guidance. The default combined size limit is 32 KiB, configurable with `project_doc_max_bytes`. The global file lives under `CODEX_HOME` (normally `~/.codex`); a global `AGENTS.override.md` takes precedence over its `AGENTS.md`. [AGENTS.md guide](https://learn.chatgpt.com/docs/agent-configuration/agents-md).

Put stable project conventions, verification commands, and permission boundaries here. Keep instructions concise and check that nested guidance is scoped to the work it actually governs. Project files are read as instructions, so review them before granting agents broad tool access.

## Skills

A skill directory has a `SKILL.md` with front matter:

```markdown
---
name: review-api-change
description: Review an API change against compatibility and security requirements.
---
Check the changed endpoint, callers, tests, and migration notes. Report concrete findings.
```

It may include `references/`, `scripts/`, and `assets/`. Codex initially sees the name and description and loads the full file when it selects the skill. Descriptions should state when it applies. Local repository skills are discovered in `.agents/skills` from the working directory up to the repository root; personal skills live in `~/.agents/skills`. Plugins are the distribution mechanism when a workflow should be shared more broadly or bundled with MCP tools. Codex can invoke a skill explicitly with `$skill-name` in CLI/IDE or select it when the task matches. [Build skills](https://learn.chatgpt.com/docs/build-skills).

## Custom Codex agents

Each custom agent is one TOML file in `.codex/agents/` or `~/.codex/agents/`. Required keys are `name`, `description`, and `developer_instructions`. Other supported configuration keys can include `model`, `model_reasoning_effort`, `sandbox_mode`, `mcp_servers`, and `skills.config`. For example:

```toml
name = "api_reviewer"
description = "Reviews API changes for compatibility and missing tests."
sandbox_mode = "read-only"
developer_instructions = """
Trace the changed endpoint and callers. Report reproducible issues with file references.
"""
```

This is a spawned role, not a file that runs by itself. Built-ins include `default`, `worker`, and `explorer`; a matching custom name takes precedence. Model and effort values may inherit from the parent, be set by `[agents]` defaults or an explicit spawn, or be overridden by the custom agent file. Verify actual model availability before setting a name. [Subagent configuration](https://learn.chatgpt.com/docs/agent-configuration/subagents).

Documented global configuration keys in `~/.codex/config.toml` or project config include:

```toml
[agents]
enabled = true
max_concurrent_threads_per_session = 3
# default_subagent_model = "a model available to this account"
# default_subagent_reasoning_effort = "medium"
```

`agents.enabled` defaults to true. If the concurrency value is omitted, Codex chooses the default; `agents.max_threads` is a legacy alias. These settings cap spawned threads, not a promise that every task will delegate. [Subagent configuration](https://learn.chatgpt.com/docs/agent-configuration/subagents).

## When to delegate

Ask directly for subagents when independent work can run in parallel, or put an explicit delegation requirement in applicable `AGENTS.md` or skill instructions. Current local Codex releases do not simply spawn agents for every complex task. Good starting work is read-heavy exploration, independent review, or separate test analysis. Give each subagent a bounded question, output format, and non-overlapping file ownership if it may write. The coordinator waits for results and integrates them. Subagents inherit the parent sandbox and permission mode, with documented per-agent configuration overrides; they do not gain authority to bypass project rules. [Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents).

## Keep the API distinction clear

- **Codex local custom agents:** TOML files and Codex subagent threads described above.
- **Agents SDK:** application code defines `Agent` and uses `Runner`; specialists are tools or handoff targets. [SDK overview](https://developers.openai.com/api/docs/guides/agents/sdk).
- **Agents API:** OpenAI-managed Codex harness; `agent.multi_agent.enabled` is a session creation setting, with separate concurrency configuration and shared environment for subagents. It does not read local Codex custom-agent TOML as its configuration format. [Agents API multi-agent](https://developers.openai.com/api/docs/guides/agents-api/multi-agent).
- **Responses API multi-agent:** a separate hosted orchestration feature with its own request settings. Do not copy its defaults or limitations into Codex local or Agents SDK configuration. [Responses multi-agent](https://developers.openai.com/api/docs/guides/responses-multi-agent).

## Primary sources

- [Codex AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
- [Build skills](https://learn.chatgpt.com/docs/build-skills)
- [Codex subagents and custom agents](https://learn.chatgpt.com/docs/agent-configuration/subagents)
- [OpenAI agent runtime comparison](https://developers.openai.com/api/docs/guides/agents)
- [Agents API multi-agent](https://developers.openai.com/api/docs/guides/agents-api/multi-agent)
