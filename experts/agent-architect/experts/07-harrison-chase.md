# Harrison Chase: LangChain, LangGraph, and agent harnesses

**Reviewed:** 2026-10-05. Harrison Chase started LangChain as an open-source project in 2022 and co-founded LangChain, the company, with Ankush Gola in 2023. His work offers a useful progression from components and agent loops to stateful orchestration, then to longer-running harnesses. [LangChain company history](https://www.langchain.com/about), [Harrison's framework history](https://www.langchain.com/blog/three-years-langchain).

## Current architecture lens

| Layer | Current role |
| --- | --- |
| LangChain `create_agent` | Configurable model/tool loop with middleware |
| LangGraph | Low-level runtime for explicit state, branching, persistence, streaming, and human intervention |
| Deep Agents | Higher-level harness with planning, subagents, filesystem tools, and context management |
| LangSmith | Tracing, evaluation, debugging, and deployment platform |

This is the current distinction used in LangChain documentation. LangGraph can run without LangChain components. A project should pick the smallest layer that gives it the required control. [LangChain overview](https://docs.langchain.com/oss/python/langchain/overview), [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview).

## Ideas to carry forward

1. **Mix deterministic and model decisions.** Use code for policy, validation, and known process steps; use models where interpretation or flexible tool choice helps.
2. **Make agent state explicit.** LangGraph checkpoints and thread IDs let long-running work resume and be inspected. Treat external actions as retryable or idempotent because resumption and replay can rerun them. [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence).
3. **Design for asynchronous work and selective attention.** Chase's “ambient agents” framing describes agents responding to signals and seeking human input when needed, instead of requiring continuous chat. This is a product pattern, not a reason to skip approval or observability. [Introducing ambient agents](https://www.langchain.com/blog/introducing-ambient-agents).
4. **Use traces and evaluations to improve the harness.** An agent's final response alone can hide a bad route or tool call. [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview).

## Practical decision

Start with one `create_agent` when a tool loop fits. Move to LangGraph for explicit branches, human pauses, persistence, or long-running state. Use Deep Agents when its packaged planning and context tools match the task. Avoid carrying forward older LangChain `AgentExecutor` tutorials as the current default without checking the migration guide. [LangChain overview](https://docs.langchain.com/oss/python/langchain/overview).

## Primary sources

- [LangChain company history](https://www.langchain.com/about)
- [LangChain overview](https://docs.langchain.com/oss/python/langchain/overview)
- [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Introducing ambient agents](https://www.langchain.com/blog/introducing-ambient-agents)
