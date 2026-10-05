# OpenAI Agents SDK: implementation guide

**Reviewed:** 2026-10-05. The Agents SDK provides an application-run agent loop. This is distinct from the OpenAI-managed **Agents API** (Codex harness and saved sessions) and direct **Responses API** integration. Choose by runtime ownership before copying an example. [OpenAI runtime comparison](https://developers.openai.com/api/docs/guides/agents), [Agents SDK overview](https://developers.openai.com/api/docs/guides/agents/sdk).

## Build one agent first

Define an `Agent` with narrow instructions and function tools. Use `Runner.run` in async code or `Runner.run_sync` in synchronous code. The runner handles model turns and tool dispatch until the run finishes. Use `output_type` for downstream structured data; validate domain constraints in code. Keep side-effecting tools behind authorization and, when needed, human approval. [Agent definitions](https://developers.openai.com/api/docs/guides/agents/define-agents), [Running agents](https://developers.openai.com/api/docs/guides/agents/running-agents).

## Add specialists only for distinct responsibilities

| Pattern | Ownership | Typical use |
| --- | --- | --- |
| Agent as tool | Manager retains the user-facing answer | Bounded research, extraction, or review subtask |
| Handoff | Specialist takes over the current conversation branch | Triage, routing to a specialist |
| Code orchestration | Application chooses sequence or parallelism | Fixed business rules, fan-out, approvals |

For a handoff, register a target agent in `handoffs`; a model-visible transfer tool is created. By default the specialist receives prior conversation history, so filter or redact history when access should be narrower. `handoff()` customization and model-supplied handoff metadata are not an authorization system. Agents exposed as tools return a result to the caller and do not take over the conversation. [Orchestration and handoffs](https://developers.openai.com/api/docs/guides/agents/orchestration).

## Guardrails and state

Input guardrails check the beginning of a chain; output guardrails check the final agent's answer. Add tool-level validation and application authorization for every sensitive function tool. Human review must occur before the irreversible action, not merely after the final answer. Sessions and result input lists support later turns; decide what to persist and redact. Trace tool calls, handoffs, failures, and guardrail outcomes for debugging, with appropriate privacy controls. [Guardrails and human review](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals), [Results and state](https://developers.openai.com/api/docs/guides/agents/results), [Integrations and observability](https://developers.openai.com/api/docs/guides/agents/integrations-observability).

## Validation sequence

1. Establish a single-agent baseline on representative tasks.
2. Add only tools that improve measurable success; test malformed results, timeouts, and denied actions.
3. If adding agents, test routing/handoff choices and duplicate or missing work.
4. Evaluate the final answer and trajectory. Inspect traces, then turn real failures into regression cases.

The SDK builds on Swarm concepts, but the 2024 Swarm notebook is archived and its sample API should not be treated as current SDK code. [Archived routines and handoffs cookbook](https://developers.openai.com/cookbook/examples/orchestrating_agents).

## Primary sources

- [OpenAI runtime comparison](https://developers.openai.com/api/docs/guides/agents)
- [Agents SDK overview](https://developers.openai.com/api/docs/guides/agents/sdk)
- [Agent definitions](https://developers.openai.com/api/docs/guides/agents/define-agents)
- [Orchestration](https://developers.openai.com/api/docs/guides/agents/orchestration)
- [Guardrails and review](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals)
