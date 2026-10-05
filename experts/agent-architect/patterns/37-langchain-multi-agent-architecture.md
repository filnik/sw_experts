# Choosing a Multi-Agent Architecture with LangChain and LangGraph

**Reviewed:** 2026-10-05. Pattern semantics are separate from framework release APIs.

## Current taxonomy

LangChain's documentation lists **subagents, handoffs, skills, router, and custom workflow**. It emphasizes context management, distributed development, and parallel work, while noting that one agent with well-chosen tools can be sufficient. It points to Deep Agents as a higher-level harness with built-in facilities. Skills can keep one agent in control while loading specialized context; their presence in this taxonomy does not mean every skill creates an agent. [Multi-agent documentation](https://docs.langchain.com/oss/python/langchain/multi-agent).

The older network/supervisor/hierarchy taxonomy remains useful for drawing topology, but is not the current documentation's complete pattern list. A network can implement handoffs, and a hierarchy can compose subagents. Neither implies a particular SDK.

## Selection matrix — editorial recommendation

| Requirement | First candidate | Trade-off |
|---|---|---|
| Domain knowledge exceeds a practical prompt | Skills/progressive disclosure | Discovery and retrieval can fail |
| Independent tasks need isolated working context | Subagents as tools | Coordinator overhead and lossy returns |
| A specialist should own the conversation | Handoff | Transition correctness and context continuity |
| Initial classification identifies independent handlers | Router | Misrouting and partial aggregation |
| Business stages and conditions require explicit control | Custom workflow | More application state logic |
| Separately owned teams must compose | Hierarchical composition | Additional latency and operations |

No fixed number of tools, agents, or context tokens determines the architecture. Benchmark the task's actual difficulty. A third domain does not by itself require another supervisor.

## Delegation contract

Recommended worker request:

```text
task_id + objective + acceptance criteria
authorized context references + relevant constraints
allowed tools + resource/write ownership
deadline + budget + cancellation signal
required result schema + evidence expectations
```

Recommended result:

```text
status: succeeded | partial | failed | awaiting_input
findings + evidence references + uncertainty
artifacts changed + verification performed
unresolved issues + outcome of any side effects
```

These are application-level schemas, not LangChain API objects. Restrict child permissions in the runtime. A prompt saying “read-only” does not constrain a write-capable credential.

## Handoffs must change control

A tool that returns the string “transfer to billing” does not perform a handoff. Current LangChain examples use state changes and routing/configuration to change the active behavior. Distinguish a handoff from a subagent call that returns to its caller. Check the documented context/message requirements for your implementation. [Handoffs](https://docs.langchain.com/oss/python/langchain/multi-agent/handoffs).

Do not assume every handoff transfers the entire transcript. Decide which user constraints, prior results, and pending actions the next component needs. Preserve tool-call/result pairing when constructing message histories.

## Persistence and interrupts

A LangGraph checkpointer stores thread state; a store holds application data across threads. In-memory storage is useful for demonstrations but does not survive process restart. Use a suitable persistent backend for the required lifecycle. Reusing a thread identifier provides continuity; it is not by itself a universal “resume pending work” command. [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence).

Interrupts require persisted execution state and a resume value. The interrupted node restarts from its beginning when resumed, so work before the interruption may run again. Side effects before an interrupt must be idempotent or moved to a separately controlled step. Keep interrupt ordering stable and use the documented resume API rather than inferring approval from elapsed time. [Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts).

Approval is application data: bind it to the proposed action and arguments, actor, scope, and expiry. A changed target or payload may invalidate it. Check current authorization again when executing after a delay.

## Concurrency and failure

Reducers define how concurrent graph updates combine; list concatenation does not solve business-level conflicts or duplicates. Assign one writer per artifact or implement explicit version/conflict handling.

Specify whether aggregation waits for all workers, returns partial results, or fails the task. Cancel abandoned children and release resources. A hierarchy or separate context window does not inherently isolate filesystem, credential, network, or database effects.

Evaluate both component behavior and the full path. A worker can succeed while the coordinator omits its evidence or misstates the conclusion. Include handoff loops, conflicting results, child timeout, duplicate tool calls, and interrupt/restart scenarios.

## Runtime integration and example policy

LangChain documents MCP integration; the old statement that the ecosystem has no MCP support is stale. However, a connector's existence does not establish support for every MCP version or optional extension. [LangChain MCP integration](https://docs.langchain.com/oss/python/langchain/mcp).

Previous “complete” examples returned fabricated success strings instead of creating events or sending mail; they also mixed version-sensitive supervisor and interrupt interfaces. They are removed. Follow the current versioned quickstarts, exercise tools against test fixtures, and verify actual state changes before labeling an example production-ready.

Avoid broad maturity scores comparing LangGraph, CrewAI, and AutoGen without pinned versions and evidence. Use the individual framework guides, and [the engineering playbook](../guides/51-agent-engineering-playbook.md) for a shared evaluation contract.
