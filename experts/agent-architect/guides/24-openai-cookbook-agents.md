# OpenAI Cookbook: agents, examples, and their limits

**Reviewed:** 2026-10-05. Cookbooks illustrate a particular design and publication date; they are not versionless API contracts. Check a recipe's archived banner, imports, model identifiers, and linked current documentation before adopting code. [Agents Cookbook topic](https://developers.openai.com/cookbook/topic/agents), [Agents SDK docs](https://developers.openai.com/api/docs/guides/agents/sdk).

## Recipes worth using

| Recipe | Durable lesson | Caveat |
| --- | --- | --- |
| [Orchestrating Agents: Routines and Handoffs](https://developers.openai.com/cookbook/examples/orchestrating_agents) (2024) | A routine is a sequence of instructions and tools; a handoff transfers conversation ownership. | The page is explicitly archived and leads to Swarm, an illustrative proof of concept. Do not copy its runner as the current Agents SDK. |
| [Multi-Agent Portfolio Collaboration](https://developers.openai.com/cookbook/examples/agents_sdk/multi-agent-portfolio-collaboration/multi_agent_portfolio_collaboration) | A manager can use specialists as tools and synthesize their outputs while retaining control. | Financial-analysis content is a demonstration; verify real-world data and permissions separately. |
| [Building Reliable Agents with Memory and Compaction](https://developers.openai.com/cookbook/examples/agents_sdk/building_reliable_agents_memory_compaction) | Compaction preserves working context during a long run; memory carries reusable workflow lessons to later runs; reviewed artifacts hold facts. | The notebook uses synthetic evidence and an opt-in live run. Do not treat generated memory as a source of truth. |
| [Build an Agent Improvement Loop with Traces, Evals, and Codex](https://developers.openai.com/cookbook/examples/agents_sdk/agent_improvement_loop) | Use traces, human feedback, generated eval cases, and an eval gate to decide which harness changes to make. | A passing local eval set is evidence for that set, not a universal quality guarantee. |

## Apply a cookbook safely

1. Record the recipe date and whether it is marked archived.
2. Map its runtime to today's **Agents SDK**, **Agents API**, or **Responses API**; their sessions and tools differ. [Runtime comparison](https://developers.openai.com/api/docs/guides/agents).
3. Replace demo data, tools, and model settings with current supported dependencies. Keep concrete API code aligned with current docs.
4. Add task-specific evaluation cases and inspect trajectories, not only final prose.
5. Preserve a human-reviewed artifact for consequential outputs. Do not let compaction or agent memory silently become authoritative.

The **Deep research** API and its Cookbook examples are a separate specialized workflow. Use the current [Deep research guide](https://developers.openai.com/api/docs/guides/deep-research) for its requirements and citations rather than assuming the general SDK's handoff patterns define deep research behavior.
