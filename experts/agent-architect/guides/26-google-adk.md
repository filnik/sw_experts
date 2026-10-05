# Google Agent Development Kit (ADK)

**Reviewed:** 2026-10-05. ADK is Google's open-source toolkit for agents and workflows. Its 2.0 release introduced a graph-based Workflow Runtime in Python, TypeScript, and Go, alongside dynamic and collaborative workflows. Existing `SequentialAgent`, `ParallelAgent`, and `LoopAgent` template workflows remain documented, but for Python and Go ADK 2.0 describes graph and dynamic workflows as the more flexible direction. Review the 1.x-to-2.0 compatibility notes before upgrading an existing app. [ADK 2.0](https://adk.dev/2.0/), [Workflow overview](https://adk.dev/workflows/), [Template workflows](https://adk.dev/agents/workflow-agents/).

## Choose the control plane

| Need | ADK approach |
| --- | --- |
| One agent with tools and conversation | `Agent` / `LlmAgent` with instructions and tools |
| Fixed sequential, parallel, or repeated steps | Template workflow agent |
| Explicit branches, mixed code and model nodes, typed data flow | ADK 2.0 graph-based `Workflow` |
| Complex loops or conditional logic best expressed in code | Dynamic workflow |
| Coordinator delegates substantial specialist tasks | Collaborative workflow with subagents and modes |

The 2.0 graph passes data along edges and can include function, tool, agent, and human-input nodes. This provides a deterministic place for authorization and validation instead of encoding every process step in prose. [Graph-based workflows](https://adk.dev/graphs/), [Data handling](https://adk.dev/graphs/data-handling/).

## Context and operations

ADK distinguishes a **Session** (conversation events), **State** (small session-scoped working data), **Memory** (information recalled across sessions), and **Artifacts** (large or binary data). Choose a persistent service for production where needed; an in-memory service is appropriate for development. Keep access scopes and retention explicit. [Sessions, state, memory](https://adk.dev/sessions/), [Artifacts](https://adk.dev/artifacts/).

ADK supports multiple model providers through integrations, but model and feature coverage vary. Verify the selected model's tool, streaming, and structured-output support. Local CLI/web testing, evaluation, and deployment paths are separate concerns; a local demo does not establish production readiness. [ADK overview](https://adk.dev/), [ADK 2.0](https://adk.dev/2.0/).

## Primary sources

- [ADK 2.0](https://adk.dev/2.0/)
- [Workflow types](https://adk.dev/workflows/)
- [Graph workflows](https://adk.dev/graphs/)
- [Collaborative workflows](https://adk.dev/workflows/collaboration/)
- [Sessions and memory](https://adk.dev/sessions/)
