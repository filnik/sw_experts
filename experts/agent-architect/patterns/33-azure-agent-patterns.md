# Azure Agent Orchestration Patterns

**Reviewed:** 2026-10-05. Architectural taxonomy and product API guidance are separate below.

## Microsoft's architectural taxonomy

The Azure Architecture Center describes sequential, concurrent, group-chat, handoff, and magentic orchestration. Sequential execution fits dependent stages; concurrent execution fits independent work; group chat supports managed discussion; handoff transfers responsibility; magentic orchestration uses a manager and evolving task ledger. Patterns can be combined. Avoid multi-agent complexity when one agent is sufficient. [AI agent orchestration patterns](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns).

## Current implementation boundary

Microsoft describes **Agent Framework** as the successor to AutoGen and Semantic Kernel. Its documentation distinguishes agents, an opinionated Harness Agent, workflows, and integrations. It supplies session state, context providers, middleware, and model clients. Availability differs by language and component: the reviewed overview labels Go as public preview. Do not retain the blanket “public preview; GA expected Q1 2026” prediction. [Agent Framework overview](https://learn.microsoft.com/en-us/agent-framework/overview/).

Agent Framework is a code framework; Microsoft Foundry is a service/platform choice. Selecting one does not establish the other's feature availability. Check package, provider, region, identity flow, and component lifecycle.

The earlier `ChatCompletionAgent`, `Kernel`, and `SequentialOrchestration` example was Semantic Kernel-style code mislabeled as Agent Framework. It is removed rather than offered as executable current API guidance. Start from the current framework quickstart and pin the application's package versions.

## Pattern selection — implementation recommendations

| Pattern | Useful task | Required control | Main cost |
|---|---|---|---|
| Sequential | Extract, validate, enrich | Checks at boundaries | Dependent-stage latency |
| Concurrent | Independent evidence gathering | Bounded fan-out and merge policy | Peak demand and synthesis |
| Group chat | Critique with multiple perspectives | Turn limit and decision owner | Repetition and false consensus |
| Handoff | Specialist takes over a conversation | Valid transition, context, loop limit | Lost context and repeated triage |
| Magentic | Plan emerges during investigation | Ledger, progress checks, stop rules | Variable planning/execution cost |

Reflection, tool use, and planning are behaviors within these structures. A checker verifies selected properties, not overall correctness. A task ledger records a plan and progress; it should not independently authorize actions.

## State, identity, and tools

Recommended enterprise workflow:

1. Authenticate the caller and bind the run to a tenant and task.
2. Retrieve through the caller's authorized scope. Filter permissions before material enters context.
3. Give workers only the tools, inputs, and credentials needed for their responsibility.
4. Persist progress, pending approvals, and action outcomes outside transient model context.
5. Revalidate permission and object version at execution, especially after an approval delay.
6. Correlate traces without logging credentials or unrestricted documents.

Shared state needs ownership or merge rules. Separate prompts or graph nodes do not provide security isolation. Hierarchy alone does not prevent cascading failures.

Storage selection depends on consistency, transactions, retention, and access control. Cosmos DB is one possible store, not universally optimal. Functions, queues, and workflow services can implement execution or coordination when their contracts fit.

## Concrete design example

For an incident assistant, use deterministic intake and authorization, parallel read-only diagnostics, and a coordinator proposing remediation. Store proposed commands with target environment, expected changes, expiry, and evidence. Apply organizational policy before execution. Observe actual service state afterward.

This is an editorial example, not a claim that a Microsoft SDK supplies the entire workflow automatically. A timeout after an infrastructure operation is an ambiguous outcome: inspect status before repeating it.

## Verification

Compare against one agent with the same tools. Measure outcome success, routing errors, handoff loops, worker failures, latency, and cost per successful run. Exercise restart during approval and after a side effect. Verify denied actions remain denied after handoffs and resume.

Removed: unsupported connector/model counts, promotional savings, fixed agent-count thresholds, and the incorrect Semantic Kernel repository link labeled Agent Framework. See [the engineering playbook](../guides/51-agent-engineering-playbook.md) for production acceptance criteria.
