# Building Effective Agents — Patterns and Current Implementation Choices

**Reviewed:** 2026-10-05. **Foundational publication:** Anthropic, Erik Schluntz and Barry Zhang, December 19, 2024.

## What the source establishes

Anthropic distinguishes workflows, whose control paths are predefined in code, from agents, whose models select actions dynamically. Its five composable workflow patterns are chaining, routing, parallelization, orchestrator-workers, and evaluator-optimizer. Retrieval, tools, and memory augment the model. The article recommends beginning with the simplest solution that meets the task, including a single model call when sufficient. It emphasizes clear tool interfaces and feedback from the environment. The article now explicitly warns that its tooling discussion is historical and points to Managed Agents. These architectural patterns remain useful; its examples are not a current SDK reference. [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents).

## Pattern selection — editorial application

| Pattern | Choose when | Example | Failure to design for |
|---|---|---|---|
| Prompt chaining | Stages and dependencies are known | Extract fields, validate them, draft a report | An early plausible error passes every later stage |
| Routing | Requests have distinguishable classes | Dispatch a support request to a domain handler | Misclassification and missing fallback |
| Parallel sectioning | Subtasks are independent | Review separate documents | Duplicate effort and partial failure |
| Parallel voting | Independent attempts may catch different errors | Compare proposed solutions | Correlated errors and false consensus |
| Orchestrator-workers | Decomposition depends on the input | Investigate an unfamiliar repository | Poor task boundaries and runaway fan-out |
| Evaluator-optimizer | Feedback is actionable and measurable | Revise against a rubric | Judge bias and oscillation |
| Autonomous tool loop | Next actions depend on observations | Diagnose a failing build | Unbounded retries and false completion |

These are design options, not a ranking. Orchestrator-workers is not universally the most powerful pattern. A workflow can contain an autonomous agent; a model-driven route can sit inside a deterministic business process. Choose the control boundary for each step.

## Current runtime choices

Claude Managed Agents separates agent configuration, execution environment, and session. The managed service owns operational parts of the harness; the application still defines tools, permissions, and acceptance criteria. Compare it with owning your loop or embedding the Claude Agent SDK according to control, deployment, and operational requirements. Do not equate a managed session with unrestricted authority or guaranteed completion. [Managed Agents overview](https://platform.claude.com/docs/en/managed-agents/overview), [Managed Agents architecture](https://www.anthropic.com/engineering/managed-agents).

An SDK supplies programmable components. A harness implements the running loop and associated environment, context, and lifecycle behavior. A skill supplies reusable task instructions and resources. These layers can coexist. See [the engineering playbook](51-agent-engineering-playbook.md).

## Build a bounded loop

Architectural pseudocode, not a provider API:

```text
load task contract, current authorization, durable progress
while budget remains and task is not terminal:
    construct relevant context
    request next action or candidate answer
    validate schema and authorization outside the model
    if approval is required: persist pending action and suspend
    if action is allowed: execute with timeout and replay protection
    record observed result, including ambiguous outcomes
    check task-specific success criteria
finish as succeeded, failed, cancelled, or awaiting input
```

Application recommendations:

- Give tools explicit inputs, useful error types, and compact results. Prefer an object identifier over an ambiguous display name when mutating data.
- Set a total deadline and budget as well as per-call limits. Bound evaluator retries and worker concurrency separately.
- Treat results as observations. A successful HTTP request or fluent final answer does not establish the requested business outcome.
- Validate before side effects. A screening model running concurrently with an executor cannot reliably prevent an action that has already happened.
- For workers, specify ownership, permitted actions, required evidence, and how results return. Context separation supplies neither transaction isolation nor access control.
- Reuse existing authorization within its scope; request new approval when scope exceeds it. Persist approvals outside summaries and enforce them in the executor.

## Evaluate the architecture

Compare alternatives on the same representative tasks, tool fixtures, and budget. Record task success, forbidden-action attempts and actual violations, latency, cost per successful task, intervention, and recovery after interruption. Include ambiguous input, tool failure, contradictory documents, and false completion claims.

A gate guarantees only the property it checks. Schema validity does not establish factual accuracy; majority agreement does not establish truth. Require the richer architecture to demonstrate a meaningful benefit over the simpler baseline.

Use the 2024 article for composition patterns, current product documentation for API names and lifecycle, [context engineering](21-anthropic-context-engineering.md) for continuation, and [multi-agent architecture](../patterns/37-langchain-multi-agent-architecture.md) for delegation contracts.

This review removes unsupported universal rankings, claims that gates guarantee quality, and product examples presented as if they belonged to the original 2024 publication.
