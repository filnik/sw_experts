# LlamaIndex agents and agentic retrieval

**Reviewed:** 2026-10-05. LlamaIndex's Python framework centers agents on tools, retrieval, and asynchronous event-driven Workflows. `FunctionAgent` uses an LLM's native function calling; `ReActAgent` is the alternative for models without that interface. `AgentWorkflow` composes agents and handoffs. A simple retriever or query engine is often enough; add agent decisions only when query routing, tool choice, or iteration is genuinely needed. [Building an agent](https://developers.llamaindex.ai/python/framework/understanding/agent/), [Multi-agent patterns](https://developers.llamaindex.ai/python/framework/understanding/agent/multi_agent/).

## Architecture

- **Data path:** readers load documents, transformations create nodes, indexes organize them, retrievers return candidate evidence, and query engines synthesize answers.
- **Agent path:** tools wrap retrieval or other actions; an agent selects and calls tools and uses their results. Give tools descriptions that distinguish their scope and expected use.
- **Workflow path:** event-driven `@step` functions and `Context` support explicit orchestration. `AgentWorkflow` provides a prebuilt agent loop and controlled handoffs via `can_handoff_to`.
- **State:** `AgentWorkflow` is stateless between runs by default. Pass/reuse a `Context` when state must survive; avoid assuming previous conversations are automatically remembered. [Maintaining state](https://developers.llamaindex.ai/python/framework/understanding/agent/state/).

The documented multi-agent shape:

```python
from llama_index.core.agent.workflow import AgentWorkflow, FunctionAgent

researcher = FunctionAgent(
    name="Researcher",
    description="Finds evidence in the indexed documents",
    system_prompt="Use the available search tools and report source evidence.",
    tools=[search_tool],  # application-defined LlamaIndex tool
    llm=llm,               # configured function-calling LLM
    can_handoff_to=["Writer"],
)
writer = FunctionAgent(
    name="Writer",
    description="Synthesizes a sourced answer",
    system_prompt="Write from evidence and identify gaps.",
    tools=[],
    llm=llm,
)
workflow = AgentWorkflow(agents=[researcher, writer], root_agent="Researcher")
response = await workflow.run(user_msg="Answer the question from the documents")
```

The snippet shows the current structure; `search_tool` and `llm` must be configured by the application. [Official multi-agent example](https://developers.llamaindex.ai/python/examples/agent/agent_workflow_multi/).

## Useful patterns

| Need | Start with |
| --- | --- |
| A factual question over one corpus | Retriever + query engine, with citations. |
| Summary versus pinpoint lookup | Router between summary and vector query engines. |
| Question spanning multiple sources | Source-specific tools, query decomposition, then synthesis. |
| Open-ended research | An agent with bounded tool use and evidence checks. |
| Several specialized roles | `AgentWorkflow` with explicit handoff names and a clear root. |

An agent can improve flexibility but can also choose the wrong tool, repeat retrieval, or synthesize unsupported claims. Measure retrieval recall and answer attribution separately. Do not infer that “agentic RAG” is automatically more accurate than a well-designed retrieval pipeline. [Agent use cases](https://developers.llamaindex.ai/python/framework/use_cases/agents/).

## Production checks

Use source IDs and metadata in retrieved evidence. Cap tool iterations and context size. Distinguish “no evidence found” from “answer is false.” Trace tool calls and handoffs. Compare against a fixed RAG baseline on representative questions before adding an agent.

## Primary sources

- [Building an agent](https://developers.llamaindex.ai/python/framework/understanding/agent/)
- [Multi-agent patterns](https://developers.llamaindex.ai/python/framework/understanding/agent/multi_agent/)
- [Maintaining state](https://developers.llamaindex.ai/python/framework/understanding/agent/state/)
- [Multi-agent AgentWorkflow example](https://developers.llamaindex.ai/python/examples/agent/agent_workflow_multi/)
