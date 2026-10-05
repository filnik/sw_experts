# Google ADK multi-agent patterns

**Reviewed:** 2026-10-05. Google's pattern catalog remains useful, but its template-agent examples are only one ADK implementation style. ADK 2.0 also supports graph-based, dynamic, and collaborative workflows. Pick the control mechanism that matches the task, and check language/version support before copying code. [Multi-agent workflow patterns](https://adk.dev/workflows/patterns/), [Workflow overview](https://adk.dev/workflows/).

| Pattern | Control and data flow | Good fit | Watch for |
| --- | --- | --- | --- |
| Sequential pipeline | Fixed stages; output feeds later stages | Parse → extract → validate | Missing or malformed upstream output |
| Parallel fan-out and join | Independent tasks run concurrently, then combine | Separate evidence sources or reviews | Conflicting results, shared-state writes |
| Loop / evaluator | Repeat until a checked condition or bound | Draft → critique → revise | Unbounded cost, oscillation |
| Coordinator / dispatcher | Model routes to a suitable specialist | Distinct user intents and tool sets | Wrong routing, unclear ownership |
| Agent as tool | Manager calls specialist and retains final answer | Bounded expert analysis | Tool output accepted without validation |
| Collaborative team | Coordinator delegates tasks to subagents | Substantial independent subtasks | Duplicate work, permission spread |
| Human review | Pause before a consequential tool/action | Approval, publication, transactions | Approval after side effect |

Template agents `SequentialAgent`, `ParallelAgent`, and `LoopAgent` encode fixed structures. In ADK 2.0 a graph can combine model and deterministic nodes with explicit edges; a dynamic workflow uses code for complex control flow. Use these where branching and typed data contracts matter. [Template workflows](https://adk.dev/agents/workflow-agents/), [Graph workflows](https://adk.dev/graphs/), [Dynamic workflows](https://adk.dev/workflows/).

For collaborative ADK 2.0 agents, subagent modes affect ownership: `chat` allows user interaction and manual return, `task` may seek clarification and returns on completion, and `single_turn` returns automatically and can run in parallel. These modes are for subagents, not the root. The docs note a specific limitation: task mode in graph workflows is disabled in ADK Python 2.0.0. [Collaborative workflows](https://adk.dev/workflows/collaboration/).

Descriptions and instructions help an LLM route, but application code should enforce tool permissions and validate outputs. Use session state for small working values and artifacts for large outputs. Evaluate each path with cases that test routing, missing evidence, partial failures, and review boundaries. [Workflow patterns](https://adk.dev/workflows/patterns/), [Sessions](https://adk.dev/sessions/), [Artifacts](https://adk.dev/artifacts/).

## Primary sources

- [ADK pattern catalog](https://adk.dev/workflows/patterns/)
- [Workflow overview](https://adk.dev/workflows/)
- [Collaborative workflows](https://adk.dev/workflows/collaboration/)
- [Graph workflows](https://adk.dev/graphs/)
