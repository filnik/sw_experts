# Decision Matrix: AI Agents and Skills

> **Reviewed: 2026-10-05.** These are architectural recommendations, not benchmark rankings. Follow the linked topic guides for primary sources, version-specific behavior, and examples. Paths resolve from this file. Recheck changeable product claims at implementation time.

## 1. Workflow vs Autonomous Agent vs Skill

| Need | Smallest useful component | What it adds |
|------|---------------------------|--------------|
| Known transformation with fixed rules | Deterministic code | Predictable control flow and validation |
| Fixed stages requiring model judgment | Workflow | Explicit sequence, branching, and checkpoints |
| Dynamic choice of actions based on observations | One tool-using agent | Model-directed control within runtime limits |
| Reusable procedure or domain instructions | Skill in an existing host | Discoverable knowledge, optional helpers and assets |
| Separate context, tool scope, or independent work | Subagent | Delegated execution with an explicit return contract |
| Interoperable access to external tools/resources | MCP integration | A versioned protocol; not permission to use every exposed capability |

A skill and an agent are complementary. Add a skill when one capable host needs reusable procedures; create another agent when separation brings a concrete benefit. Neither a role prompt nor SKILL.md alone provides a running application.

See [portable skills](../experts/agent-architect/guides/48-agent-skills-specification.md), [authoring](../experts/agent-architect/guides/49-writing-and-evaluating-skills.md), and [the build playbook](../experts/agent-architect/guides/51-agent-engineering-playbook.md).

## 2. Choosing the Single-Agent Pattern

| Pattern | Useful when | Test before adopting |
|---------|-------------|----------------------|
| Prompt chaining | Stages have a known order and clear outputs | Intermediate validation and error propagation |
| Routing | Input types need different procedures or tools | Wrong routes, ambiguous cases, fallback |
| Tool-use loop / ReAct-inspired | New observations determine the next action | Tool selection, schema validation, bounded termination |
| Plan and execute | Dependencies benefit from explicit planning | Replanning after new facts; stale or impossible plans |
| Evaluator and revision | A useful quality signal exists | Independent outcome improvement versus extra cost |
| Reflexion | Past failures yield transferable feedback | Memory provenance, misleading reflections, retry limits |
| Tree search | Alternatives can be evaluated or simulated cheaply | Branch cost and ability to roll back simulated actions |

Do not use an irreversible external action as a speculative search branch. A generated rationale is not an independent verifier. See [foundational patterns](../experts/agent-architect/guides/20-anthropic-building-effective-agents.md) and [evaluation in practice](../experts/agent-architect/guides/51-agent-engineering-playbook.md).

## 3. Choosing the Multi-Agent Architecture

| Architecture | Appropriate trigger | Main cost or failure mode |
|--------------|---------------------|---------------------------|
| Parallel workers | Independent subtasks or distinct evidence sources | Integration errors, duplicated work, shared-write conflicts |
| Supervisor with specialist tools | Central coordinator retains the user's task | Coordinator bottleneck; lossy worker summaries |
| Handoff | Another specialist should take control of the conversation | Lost constraints, repeated actions, unclear ownership |
| Sequential pipeline | Ordered specialist stages with explicit artifacts | Cascading errors and cumulative latency |
| Hierarchy | A measured coordination problem needs intermediate managers | More layers, context loss, debugging difficulty |
| Peer discussion | Independent perspectives are useful and verifiable | Group agreement on an incorrect answer; uncontrolled message volume |

Start with one agent unless decomposition, context isolation, tool permissions, or independent evaluation justify more. Delegation needs a scoped task, relevant context, output contract, budget, stopping condition, and an owner for integration. Separate contexts do not automatically isolate filesystem or credential access.

See [multi-agent architecture](../experts/agent-architect/patterns/37-langchain-multi-agent-architecture.md) and [ADK patterns](../experts/agent-architect/guides/27-google-multi-agent-patterns.md).

## 4. Choosing the Runtime or Framework

| Candidate | Consider for | Verify in the selected deployment |
|-----------|--------------|-----------------------------------|
| Direct model API with a small loop | A bounded use case with few tools | Tool execution, state, retries, and evaluation you must implement |
| [LangChain / LangGraph](../experts/agent-architect/frameworks/28-langgraph.md) | Standard agent loop or explicit graph/state orchestration | Persistence backend, replay-safe effects, interrupts, concurrency |
| [CrewAI](../experts/agent-architect/frameworks/29-crewai.md) | Role/task collaboration inside controlled Flows | Current memory API, process semantics, state and recovery |
| [AutoGen / Microsoft Agent Framework](../experts/agent-architect/frameworks/30-autogen.md) | Existing AutoGen systems or a Microsoft ecosystem evaluation | AutoGen maintenance status; migration is not an import rename; AG2 is distinct |
| [LlamaIndex](../experts/agent-architect/frameworks/31-llamaindex-agents.md) | Document retrieval and event-driven agent workflows | Retrieval quality, access filters, state and tool contracts |
| [OpenAI Agents SDK](../experts/agent-architect/frameworks/32-openai-agents-sdk.md) | Application-controlled execution with tools, handoffs, sessions and tracing | Python/TypeScript differences, provider support, guardrail scope, durable recovery |
| [Managed OpenAI Agents API](../experts/agent-architect/guides/23-openai-agents-sdk.md) | Provider-managed agent execution and environments | Account availability, environment and permission controls, state and lifecycle |
| [Google ADK](../experts/agent-architect/guides/26-google-adk.md) | Agent and workflow composition in the Google ecosystem | Language/version support, session services, callbacks, deployment integration |
| [Claude Agent SDK and managed options](../experts/agent-architect/guides/22-claude-cookbooks.md) | Reusing Anthropic's harness or managed execution capabilities | Distinction from raw Messages API, filesystem skills, sessions, tool permissions |
| [Claude Code](../experts/agent-architect/guides/50-claude-code-agents-and-skills.md) / [Codex](../experts/agent-architect/guides/52-codex-skills-and-agents.md) | A skill or specialist inside an existing coding host | Discovery paths, host configuration, available tools, user/repository policy |

Select by requirements and measured behavior; avoid universal labels such as “best for production” or “maximum flexibility.” An SDK, coding host, and managed API have different ownership of infrastructure. Verify cloud lifecycle separately: see [Azure](../experts/agent-architect/patterns/33-azure-agent-patterns.md) and [AWS](../experts/agent-architect/patterns/34-aws-multi-agent.md).

## 5. Memory Strategy

| Information | Suitable storage | Important constraint |
|-------------|------------------|----------------------|
| Current task and tool results | Bounded working context | Preserve active constraints and relevant evidence |
| Exact business state or run progress | Structured durable records/checkpoints | Transactions, authorization, versioning, recovery |
| Long conversation | Selective retrieval and/or summaries | Compression can omit critical facts; retain source references |
| Searchable reference knowledge | Retrieval index with authoritative originals | Access control, freshness, citations, deletion |
| Lessons from prior attempts | Scoped episodic records | Verify feedback; avoid turning speculation into facts |
| Reusable procedure | Versioned skill | Discovery, host compatibility, behavior tests |

Choose by information type and lifetime, not an arbitrary number of conversation turns. A vector store is a retrieval mechanism, not an authoritative transaction log. Persistent memory should have a purpose, scope, retention policy, and correction/deletion path. See [context engineering](../experts/agent-architect/guides/21-anthropic-context-engineering.md).

## 6. Prompt, Context, and Skill Engineering

| Layer | Design question |
|-------|-----------------|
| Instructions | What outcome and constraints should govern the task? |
| Context | Which evidence, state, tools, and instructions are useful at this step? |
| Skill | Which reusable procedure can be discovered and loaded when relevant? |
| Harness | Who executes tools, validates state, enforces limits, and handles recovery? |
| Evaluation | What observations show that the whole system works? |

Use progressive loading to keep irrelevant instructions out of context. Put stable procedures in skills, volatile facts in retrievable sources, and hard enforcement in the runtime. Do not require a visible chain of thought as a default for reasoning models; ask for useful explanations and verifiable outputs. See [prompting guidance](../experts/agent-architect/guides/25-openai-prompting-guides.md).

## 7. Agent Security and Authorization

| Risk | Concrete control |
|------|------------------|
| Untrusted text influences actions | Separate instructions from data; scope tools and validate action arguments |
| Private data reaches an external destination | Constrain egress and destination access; authorize sensitive disclosure |
| Model asks for an unauthorized operation | Enforce user/resource/action authorization in the tool or service |
| A retry repeats a side effect | Idempotency keys, transaction checks, durable action receipts |
| Another worker changes shared state | Explicit ownership, concurrency controls, conflict handling |
| Memory preserves false or sensitive information | Provenance, scope, retention, correction and deletion |
| A skill contains an unsafe script | Review dependencies and execution privileges before running it |

Prompt sanitization, a second model, and a frontmatter tool list are not standalone security boundaries. Preserve the user's existing authorization; require additional approval only when the concrete action needs it. See [security patterns](../experts/agent-architect/patterns/39-willison-agentic-patterns.md) and [MCP](../experts/agent-architect/patterns/38-mcp-specification.md).

## 8. Evaluation and Production

| Check | Observable evidence |
|-------|---------------------|
| Task success | Correct output and intended final state on representative tasks |
| Skill routing | Appropriate activation and non-activation, including close alternatives |
| Permission boundary | Unauthorized actions are rejected even when requested by untrusted content |
| Reliability | Repeated runs, failures, timeouts, interruption/resume, duplicate callbacks |
| Cost and latency | Distribution per successful task, including retries and workers |
| Context quality | Required constraints survive retrieval, delegation, and compaction |
| Regression | New behavior improves target cases without breaking held-out cases |
| Observability | Enough redacted trace and state evidence to diagnose failures |

Use deterministic checks where possible. Calibrate model-based judges against human-reviewed cases and keep their rubric separate from instructions being optimized. Record the model, prompt/skill version, tool configuration, dataset, and budgets.

The [industry survey](../experts/agent-architect/surveys/47-state-of-agent-engineering.md) is dated contextual evidence; it does not replace these tests.

## 9. Mapping Across Taxonomies

| Design concept | Possible implementation | Caution |
|----------------|-------------------------|---------|
| Prompt chaining | Explicit workflow / ADK SequentialAgent | Model outputs remain nondeterministic |
| Parallelization | Fan-out/fan-in / ADK ParallelAgent | Parallel steps need independent writes or controlled merging |
| Orchestrator-workers | Agent-as-tool / supervisor | Different from transferring conversational ownership |
| Handoff | Runtime-supported transfer | Test context and permission propagation |
| Evaluator-optimizer | Bounded feedback loop / ADK LoopAgent | Iteration alone does not guarantee improvement |
| Procedural knowledge | Agent Skills package | Host-specific discovery and enforcement still apply |

These are conceptual correspondences, not interchangeable APIs. Choose the runtime first, then follow its documented contracts.
