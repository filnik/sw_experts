# Jerry Liu: agentic retrieval and document workflows

**Reviewed:** 2026-10-05. Jerry Liu's LlamaIndex work connects retrieval over private data with agents and event-driven workflows. The most useful architectural insight is to choose retrieval behavior based on the question: direct search for a narrow fact, summary-oriented retrieval for a broad synthesis, or multi-step routing and decomposition when several sources or tasks are involved. [Jerry Liu on query pipelines](https://www.llamaindex.ai/blog/introducing-query-pipelines-025dc2bb0537), [LlamaIndex agents](https://developers.llamaindex.ai/python/framework/understanding/agent/).

## From RAG to document work

Early LlamaIndex emphasized loading, indexing, retrieval, and synthesis. Those remain the foundation. Agentic retrieval lets a model choose tools, reroute, or iterate when a fixed retriever cannot handle the task. `AgentWorkflow` builds on event-driven Workflows and supports specialized agents and handoffs. For an enterprise document process, parsing, extraction, retrieval, validation, and output creation can be separate steps with explicit constraints. [AgentWorkflow introduction](https://www.llamaindex.ai/blog/introducing-agentworkflow-a-powerful-system-for-building-ai-agent-systems), [Liu on agentic document workflows](https://www.llamaindex.ai/blog/beyond-chatbots-adopting-agentic-document-workflows-for-enterprises).

Do not equate more agent steps with greater accuracy. A simple retriever can be faster, cheaper, and easier to evaluate. Compare it with the agentic design on a representative question set. Measure whether the right document was found, whether the cited span supports the answer, and whether the workflow handles missing or conflicting evidence. Complex files such as tables, figures, and spreadsheets may need specialized parsing or extraction before retrieval. [LlamaParse announcement](https://www.llamaindex.ai/blog/introducing-llamacloud-and-llamaparse-af8cedf9006b), [LlamaIndex agent use cases](https://developers.llamaindex.ai/python/framework/use_cases/agents/).

## Current implementation boundary

For LlamaIndex Python, `FunctionAgent` uses native function calling, `ReActAgent` supports a ReAct-style tool loop, and `AgentWorkflow` composes handoffs. It is stateless between runs by default; reuse a `Context` when continuity is needed. Older `AgentRunner` and multi-document V1 tutorials are version-specific references, not a current default. [Building an agent](https://developers.llamaindex.ai/python/framework/understanding/agent/), [Maintaining state](https://developers.llamaindex.ai/python/framework/understanding/agent/state/).

See [the LlamaIndex framework note](../frameworks/31-llamaindex-agents.md) for current patterns.

## Primary sources

- [Jerry Liu, Query Pipelines](https://www.llamaindex.ai/blog/introducing-query-pipelines-025dc2bb0537)
- [Jerry Liu, Agentic Document Workflows](https://www.llamaindex.ai/blog/beyond-chatbots-adopting-agentic-document-workflows-for-enterprises)
- [LlamaIndex AgentWorkflow](https://developers.llamaindex.ai/python/framework/understanding/agent/multi_agent/)
- [LlamaIndex state](https://developers.llamaindex.ai/python/framework/understanding/agent/state/)
