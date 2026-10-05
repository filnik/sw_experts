# State of Agent Engineering — Reading the Evidence

> **Source checked: 2026-10-05.** [LangChain's report](https://www.langchain.com/state-of-agent-engineering). The live page displays **12 June 2026**, while its methodology specifies data collection **18 November–2 December 2025**. Do not describe the observations as an October 2026 industry census.

## Verified findings and limits

The public survey received **1,340 responses**; **63%** were from technology and **49%** from organizations smaller than 100 people. This is a self-selected vendor survey, not a representative sample of every organization building software.

| Measure | Reported observation |
|---------|----------------------|
| Agents in production | 57.3% of respondents |
| Active development with deployment plans | 30.4% |
| Some form of observability | Approximately 89% |
| Offline evaluations | 52.4% |
| Online evaluations | 37.3% |
| Primary use cases | Customer service 26.5%; research and data analysis 24.4% |
| Production barriers | Quality leads; latency is also prominent |

The report discusses multiple model providers and mixed evaluation methods. It does **not** establish that graph architectures dominate all production agents, that CrewAI ships in two weeks while LangGraph takes two months, or that one framework is universally best. Those unsupported conclusions from the previous KB entry have been removed.

## Architectural interpretation — KB recommendations

These recommendations are design judgments, not survey findings:

- Define success on your own workload before selecting a framework. Include authorization failures and unintended state changes as failures even when the final response sounds plausible.
- Instrument the first usable baseline. Record tool attempts, inputs and outcomes, latency, cost, model configuration, and relevant state changes, with sensitive values redacted.
- Build a small held-out evaluation set from realistic tasks. Repeat nondeterministic tasks and measure the distribution, rather than reporting a single successful demo.
- Add online monitoring for new failure modes after deployment; do not replace offline regression checks with a dashboard.
- Compare model and orchestration alternatives under the same acceptance criteria and budget. Vendor adoption is a weak proxy for fitness to your constraints.

## Where current implementation guidance lives

Use [the engineering playbook](../guides/51-agent-engineering-playbook.md), [framework selection](../../../synthesis/agent-architect-decision-matrix.md#4-choosing-the-runtime-or-framework), and the relevant current framework guide. AutoGen, AG2, and Microsoft Agent Framework are distinct projects; the report is not a migration guide for them.

For a citation, include the collection dates, the sample, and the source. Do not quietly relabel old measurements as current statistics when a webpage's display date changes.
