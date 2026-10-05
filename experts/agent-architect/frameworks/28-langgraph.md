# LangGraph: explicit stateful orchestration

**Reviewed:** 2026-10-05. LangGraph is LangChain's low-level graph runtime for long-running, stateful agents and workflows. It can be used without LangChain. Start with LangChain's `create_agent` when its model/tool loop suffices; choose LangGraph when the application needs explicit state transitions, conditional branches, durable execution, or human intervention. Deep Agents adds a higher-level harness with planning, subagents, filesystem tools, and context management. [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview), [LangChain overview](https://docs.langchain.com/oss/python/langchain/overview).

## Core model

- **State** is a schema for the current workflow snapshot. A node returns partial updates; reducers determine how updates combine. Without a reducer, a key is overwritten. `MessagesState` provides message accumulation with `add_messages`.
- **Nodes** perform work: deterministic code, model calls, tool calls, or subgraphs.
- **Edges** determine next steps. Fixed edges are predictable; conditional edges route from state. `Send` supports dynamic fan-out; `Command` can combine a state update with routing.
- **Compilation** validates the graph and attaches runtime behavior such as a checkpointer. Compile before invoking.
- **Pregel-style super-steps** explain parallel execution. Concurrent writes to one state key need a compatible reducer. [Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api).

An official minimal shape:

```python
from langgraph.graph import StateGraph, MessagesState, START, END

def greet(state: MessagesState):
    return {"messages": [{"role": "ai", "content": "Hello."}]}

builder = StateGraph(MessagesState)
builder.add_node("greet", greet)
builder.add_edge(START, "greet")
builder.add_edge("greet", END)
graph = builder.compile()
result = graph.invoke({"messages": [{"role": "user", "content": "Hi"}]})
```

This demonstrates graph mechanics, not a live model integration. [Official quick example](https://docs.langchain.com/oss/python/langgraph/overview).

## Persistence and intervention

Compile with a checkpointer and pass a stable `thread_id` in the run configuration to persist state for a conversation/workflow. A checkpoint is a snapshot at a graph step; it supports resumption, state inspection, and replay. An in-memory saver is for development; use a durable backend for production. A Store is separate from thread checkpoints and is used for information shared across threads. [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence).

Use `interrupt()` inside a node for a human decision. The call pauses and saves state; resume with `Command(resume=...)` using the same thread. Code before the interrupt can execute again on resume, so isolate or make side effects idempotent. Approval is an application decision: validate the resumed value before executing the action. [Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts).

## Design checks

1. Start with a small state schema and explicit input/output types; avoid making the whole conversation or every tool result permanent state.
2. Put deterministic validation, authorization, and side-effect execution in code nodes. Let the model choose only where flexibility helps.
3. Specify a reducer for parallel branches that update the same key, and test branch joins.
4. Bound loops and expensive calls; trace node transitions and tool outcomes.
5. Treat replay as re-execution: model calls and external actions after a checkpoint may run again.

## Primary sources

- [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
