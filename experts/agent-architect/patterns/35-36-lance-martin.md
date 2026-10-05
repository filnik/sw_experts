# Lance Martin — Context Engineering and Agent Design Patterns

**Reviewed:** 2026-10-05. Historical source dates: June 23, 2025 and January 9, 2026. Recommendations below are this knowledge base's application of the ideas, not verified SDK examples.

## Two complementary taxonomies

Martin's 2025 article groups context operations into **write, select, compress, and isolate**. Writing stores information outside the current context; selecting brings relevant information back; compression reduces what is carried forward; isolation separates contexts or keeps large objects in the execution environment. The article also discusses poisoning, distraction, confusion, and conflicting context. These are diagnostic categories, not a proof that context management is the only limit on agent performance. [Context Engineering for Agents](https://rlancemartin.github.io/2025/06/23/context_engineering/).

His January 2026 article identifies seven patterns: give agents a computer, organize a multi-layer action space, disclose capabilities progressively, offload context, cache context, isolate context, and evolve context. Examples are observations about systems at publication time. Tool counts, economic figures, cache benefits, and task-horizon estimates should not be treated as current measurements or universal targets. [Agent design patterns](https://rlancemartin.github.io/2026/01/09/agent_design/).

## Practical design matrix

| Operation | Example implementation | What to verify |
|---|---|---|
| Write | Save progress and evidence references | Storage survives the intended restart |
| Select | Retrieve a relevant source or skill | Permission scope, freshness, recall |
| Compress | Summarize resolved work | Constraints and unresolved failures survive |
| Isolate | Delegate a bounded research task | Result preserves provenance and uncertainty |
| Computer access | Sandboxed shell and filesystem | Network, mount, and credential boundaries |
| Layered actions | Small tools calling vetted utilities | Generic execution cannot bypass policy |
| Progressive disclosure | Discover metadata before loading details | Relevant capabilities remain discoverable |
| Offload | Store large results as artifacts | Artifact references remain authorized and valid |
| Cache | Reuse stable prefixes where supported | Real latency/cost improvement |
| Evolve | Propose revised instructions from failures | Held-out quality improves before promotion |

The table is an editorial implementation aid. Small tool inventories are not inherently safer: one unrestricted shell can expose a larger action space than many narrow APIs. Use shell/code execution for composability only where the environment is appropriately constrained.

## Skills, tools, and memory

A skill packages reusable procedure and supporting material. It is useful when specialized knowledge can be loaded into an existing agent without creating another decision-making loop. A tool executes a capability; it needs an input/output contract and enforcement. A memory record is a claim about prior work or preference; record source, scope, and expiry rather than silently treating every saved note as instruction.

For the standard content layout, consult the [Agent Skills specification](https://agentskills.io/specification). Runtime loading, activation, permissions, and execution remain host concerns. The [MCP guide](38-mcp-specification.md) covers the current optional Skills extension.

## From examples to reliable code

The earlier code snippets were incomplete sketches, not runnable LangGraph recipes. Specific problems included a routing function returning a string where a graph node should return a state update, missing entry edges, mutable message handling, and in-memory storage described as long-term durability. They are replaced here with explicit design requirements.

LangGraph distinguishes a **checkpointer** for a thread's graph state from a **store** for cross-thread application data. In-memory implementations lose data when their process ends. [Persistence documentation](https://docs.langchain.com/oss/python/langgraph/persistence).

Before implementing a context strategy:

1. Specify what must persist and for how long.
2. Decide what the model sees versus what stays in runtime state.
3. Use a typed boundary for worker inputs and outputs.
4. Keep authoritative policy separate from generated summaries.
5. Define replay behavior for tools with side effects.
6. Validate representative traces before expanding the strategy.

## Long-running loops and self-improvement

A loop that rereads a plan is not sufficient recovery machinery. Completion requires external evidence, and the loop needs a deadline, spend limit, stall detector, and cancellation path. Git history or progress notes can support orientation, but local Git permissions still apply.

Treat proposed memory and skill changes as versioned candidates. Re-run regression and held-out tasks; check negative triggers and permission behavior. A successful one-off trace may encode a lucky workaround or attacker-supplied instruction. Do not automatically promote it into reusable authority.

## Claims to avoid

- “Context is the bottleneck, not the model.” Both can matter; measure them.
- “Fewer tools always perform better.” Ambiguity and task coverage matter more than count.
- “Cache hit rate is the most important metric.” Optimize successful outcomes within latency and cost targets.
- “Subagents cost 15 times more.” A workload-specific observation is not a universal multiplier.
- “Auto-compaction happens at 95%.” Thresholds are runtime/version dependent.

Use [the playbook](../guides/51-agent-engineering-playbook.md) for evaluation, durable execution, and operation.
