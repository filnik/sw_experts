# Agent Architect: Knowledge Base Synthesis

## Overview

**Operational review: 2026-10-05.** The KB covers **52 numbered resources in 48 topic files** across six directories, plus a resource index and a review record. Some original resource numbers share one file. It combines historical research with current, source-linked guidance for building skills and agents.

Start with the task below, then read only the relevant files. See the [decision matrix](agent-architect-decision-matrix.md), [resource index](../experts/agent-architect/resource-index.md), and [review scope and limitations](../experts/agent-architect/review-2026-10-05.md).

---

## Building Skills and Agents

| Need | Start here |
|------|------------|
| Understand what a portable skill contains | [48 — Agent Skills specification](../experts/agent-architect/guides/48-agent-skills-specification.md) |
| Write or improve a skill and test its behavior | [49 — Authoring and evaluation](../experts/agent-architect/guides/49-writing-and-evaluating-skills.md) |
| Create a Claude Code skill or subagent | [50 — Claude Code](../experts/agent-architect/guides/50-claude-code-agents-and-skills.md) |
| Design and build an agent application | [51 — Engineering playbook](../experts/agent-architect/guides/51-agent-engineering-playbook.md) |
| Create a Codex skill or custom agent | [52 — Codex](../experts/agent-architect/guides/52-codex-skills-and-agents.md) |

A **skill** packages reusable instructions and resources; a **subagent** provides a separate delegated execution context; an **application runtime** manages execution and state; **MCP** defines interoperability with negotiated capabilities and extensions. These can work together. Their configuration and permissions are host-specific.

**Current implementation corrections:** AutoGen is in maintenance and differs from AG2 and Microsoft Agent Framework; OpenAI's managed Agents API differs from its application-run Agents SDK and direct Responses API; MCP guidance must specify the protocol and extensions in use. Consult the detailed guides rather than copying historical examples.

A dated source review is not a promise that every deployment has the documented feature. Check versions, availability, permissions, and current official documentation when implementing.

---

## Competency Map

### 1. Theoretical Foundations

| # | Topic | File | Key Concept |
|---|-------|------|-----------------|
| 1 | ReAct (Shunyu Yao) | [experts/01-shunyu-yao.md](../experts/agent-architect/experts/01-shunyu-yao.md) | Reasoning+acting paradigm, Thought-Action-Observation loop |
| 2 | CoALA (Karthik Narasimhan) | [experts/02-karthik-narasimhan.md](../experts/agent-architect/experts/02-karthik-narasimhan.md) | Cognitive Architectures for Language Agents, SWE-bench |
| 3 | Reflexion (Noah Shinn) | [experts/03-noah-shinn.md](../experts/agent-architect/experts/03-noah-shinn.md) | Verbal reinforcement learning, self-correction |
| 4 | Chain-of-Thought (Jason Wei) | [experts/04-jason-wei.md](../experts/agent-architect/experts/04-jason-wei.md) | CoT prompting, emergent reasoning, scaling laws |
| 5 | Generative Agents (Joon Sung Park) | [experts/05-joon-sung-park.md](../experts/agent-architect/experts/05-joon-sung-park.md) | Social simulation, memory stream, tripartite retrieval |
| 8 | Agent Formula (Lilian Weng) | [experts/08-lilian-weng.md](../experts/agent-architect/experts/08-lilian-weng.md) | Historical planning/memory/tool-use model |

### 2. Agentic Patterns and Design

| # | Topic | File | Key Concept |
|---|-------|------|-----------------|
| 6 | 4 Agentic Patterns (Andrew Ng) | [experts/06-andrew-ng.md](../experts/agent-architect/experts/06-andrew-ng.md) | Reflection, Tool Use, Planning, Multi-Agent |
| 11 | 5 Composable Patterns (Schluntz & Zhang) | [experts/11-schluntz-zhang.md](../experts/agent-architect/experts/11-schluntz-zhang.md) | Prompt Chaining, Routing, Parallelization, Orchestrator-Workers, Evaluator-Optimizer |
| 20 | Building Effective Agents | [guides/20-anthropic-building-effective-agents.md](../experts/agent-architect/guides/20-anthropic-building-effective-agents.md) | Workflows vs Agents, decision framework |
| 35-36 | Agent Design Patterns (Lance Martin) | [patterns/35-36-lance-martin.md](../experts/agent-architect/patterns/35-36-lance-martin.md) | 7 context patterns, Write/Select/Compress/Isolate |
| 37 | Multi-Agent Architecture | [patterns/37-langchain-multi-agent-architecture.md](../experts/agent-architect/patterns/37-langchain-multi-agent-architecture.md) | Subagents, handoffs, skills, router, custom workflows |
| 39 | Agentic Engineering Patterns (Willison) | [patterns/39-willison-agentic-patterns.md](../experts/agent-architect/patterns/39-willison-agentic-patterns.md) | Testing, code understanding, reviewable coding-agent work |
| 40-43 | GitHub Pattern Repos | [repos/40-43-github-pattern-repos.md](../experts/agent-architect/repos/40-43-github-pattern-repos.md) | Community examples, evidence and adoption criteria |

### 3. Context Engineering and Prompting

| # | Topic | File | Key Concept |
|---|-------|------|-----------------|
| 9 | Software 3.0 (Karpathy) | [experts/09-andrej-karpathy.md](../experts/agent-architect/experts/09-andrej-karpathy.md) | LLM as CPU, context engineering |
| 10 | System Prompt Design (Amanda Askell) | [experts/10-amanda-askell.md](../experts/agent-architect/experts/10-amanda-askell.md) | Agent character, Constitutional AI |
| 16 | Prompt Engineering Guide (Elvis Saravia) | [experts/16-elvis-saravia.md](../experts/agent-architect/experts/16-elvis-saravia.md) | 18 techniques, 6-block template, anti-patterns |
| 21 | Context Engineering (Anthropic) | [guides/21-anthropic-context-engineering.md](../experts/agent-architect/guides/21-anthropic-context-engineering.md) | Just-in-time loading, budget allocation, compaction |
| 25 | Prompting Guides (OpenAI) | [guides/25-openai-prompting-guides.md](../experts/agent-architect/guides/25-openai-prompting-guides.md) | Reminder types, agentic prompting, instruction hierarchy |

### 4. Frameworks and Implementation

| # | Topic | File | Key Concept |
|---|-------|------|-----------------|
| 7 | LangChain/LangGraph (Harrison Chase) | [experts/07-harrison-chase.md](../experts/agent-architect/experts/07-harrison-chase.md) | Graph-based agents, deep agents |
| 12 | AutoGen (Chi Wang) | [experts/12-chi-wang.md](../experts/agent-architect/experts/12-chi-wang.md) | Conversational multi-agent |
| 13 | CrewAI (Joao Moura) | [experts/13-joao-moura.md](../experts/agent-architect/experts/13-joao-moura.md) | Role-based orchestration, Crews + Flows |
| 14 | Agentic RAG (Jerry Liu) | [experts/14-jerry-liu.md](../experts/agent-architect/experts/14-jerry-liu.md) | Document agents, meta-agent |
| 28 | LangGraph | [frameworks/28-langgraph.md](../experts/agent-architect/frameworks/28-langgraph.md) | Nodes, edges, state, checkpointing |
| 29 | CrewAI | [frameworks/29-crewai.md](../experts/agent-architect/frameworks/29-crewai.md) | Agent, Task, Crew, Flows, Memory |
| 30 | AutoGen | [frameworks/30-autogen.md](../experts/agent-architect/frameworks/30-autogen.md) | Maintenance status; historical vs current APIs |
| 31 | LlamaIndex | [frameworks/31-llamaindex-agents.md](../experts/agent-architect/frameworks/31-llamaindex-agents.md) | AgentWorkflow, event-driven |
| 32 | OpenAI Agents SDK | [frameworks/32-openai-agents-sdk.md](../experts/agent-architect/frameworks/32-openai-agents-sdk.md) | Runtime boundaries, handoffs, guardrails, tracing |

### 5. Official Guides and Cookbooks

| # | Topic | File | Key Concept |
|---|-------|------|-----------------|
| 22 | Claude Cookbooks | [guides/22-claude-cookbooks.md](../experts/agent-architect/guides/22-claude-cookbooks.md) | Tool use, agent skills, compaction |
| 23 | OpenAI Agents SDK Guide | [guides/23-openai-agents-sdk.md](../experts/agent-architect/guides/23-openai-agents-sdk.md) | Handoffs, guardrails, MCP |
| 24 | OpenAI Cookbook Agents | [guides/24-openai-cookbook-agents.md](../experts/agent-architect/guides/24-openai-cookbook-agents.md) | Current examples; historical routines/handoffs clearly separated |
| 26 | Google ADK | [guides/26-google-adk.md](../experts/agent-architect/guides/26-google-adk.md) | ADK 2.0 workflows, agents, sessions and artifacts |
| 27 | Google Multi-Agent Patterns | [guides/27-google-multi-agent-patterns.md](../experts/agent-architect/guides/27-google-multi-agent-patterns.md) | Sequential, Parallel, Hierarchical, Dynamic |

### 6. Cloud and Enterprise

| # | Topic | File | Key Concept |
|---|-------|------|-----------------|
| 33 | Azure Agent Patterns | [patterns/33-azure-agent-patterns.md](../experts/agent-architect/patterns/33-azure-agent-patterns.md) | Current runtime choices and orchestration patterns |
| 34 | AWS Multi-Agent | [patterns/34-aws-multi-agent.md](../experts/agent-architect/patterns/34-aws-multi-agent.md) | Agents Classic maintenance, AgentCore, Step Functions |
| 38 | MCP Specification | [patterns/38-mcp-specification.md](../experts/agent-architect/patterns/38-mcp-specification.md) | Versioned protocol and negotiated extensions |

### 7. Agents in Production

| # | Topic | File | Key Concept |
|---|-------|------|-----------------|
| 15 | Security (Simon Willison) | [experts/15-simon-willison.md](../experts/agent-architect/experts/15-simon-willison.md) | Prompt injection, tool scope, trust boundaries |
| 17 | AI Engineering (Chip Huyen) | [experts/17-chip-huyen.md](../experts/agent-architect/experts/17-chip-huyen.md) | Production patterns, failure modes, MLOps |
| 47 | State of Agent Engineering | [surveys/47-state-of-agent-engineering.md](../experts/agent-architect/surveys/47-state-of-agent-engineering.md) | Vendor survey: 2025 collection dates, sample limits, operational lessons |

### 8. Vision and Community

| # | Topic | File | Key Concept |
|---|-------|------|-----------------|
| 18 | BabyAGI (Yohei Nakajima) | [experts/18-yohei-nakajima.md](../experts/agent-architect/experts/18-yohei-nakajima.md) | Task planning loop, historical autonomous-agent prototype |
| 19 | Latent Space (Swyx) | [experts/19-swyx.md](../experts/agent-architect/experts/19-swyx.md) | AI Engineer, IMPACT framework |

### 9. Academic Surveys

| # | Topic | File | Key Concept |
|---|-------|------|-----------------|
| 44 | Rise of LLM-Based Agents | [surveys/44-rise-potential-llm-agents.md](../experts/agent-architect/surveys/44-rise-potential-llm-agents.md) | Brain/Perception/Action, 400+ papers |
| 45 | Emerging Agent Architectures | [surveys/45-emerging-agent-architectures.md](../experts/agent-architect/surveys/45-emerging-agent-architectures.md) | Single/multi-agent families; no maturity ladder |
| 46 | LLM Agent Methodology | [surveys/46-llm-agent-methodology-survey.md](../experts/agent-architect/surveys/46-llm-agent-methodology-survey.md) | Three-dimensional framework, 329 papers |

---

## Learning Paths

### Practical: "How do I create a reusable skill?"
1. Read guides 48 and 49 for the portable contract and behavioral evaluation.
2. Read guide 50 for Claude Code or guide 52 for Codex; do not mix their extension fields.
3. Implement the smallest useful skill, validate references and metadata, and test both activation and non-activation cases.

### Practical: "How do I ship an agent?"
1. Read guide 51 and define an observable success criterion.
2. Compare a simple baseline with the required runtime or framework.
3. Verify tool permissions, interrupted execution, final state, and repeated-run reliability before expanding autonomy.


### Beginner: "What is an agent?"
1. [experts/08-lilian-weng.md](../experts/agent-architect/experts/08-lilian-weng.md) - The fundamental formula
2. [experts/06-andrew-ng.md](../experts/agent-architect/experts/06-andrew-ng.md) - The 4 patterns
3. [guides/20-anthropic-building-effective-agents.md](../experts/agent-architect/guides/20-anthropic-building-effective-agents.md) - Workflow vs Agent

### Intermediate: "How do I build an agent?"
1. [experts/11-schluntz-zhang.md](../experts/agent-architect/experts/11-schluntz-zhang.md) - The 5 building blocks
2. [guides/21-anthropic-context-engineering.md](../experts/agent-architect/guides/21-anthropic-context-engineering.md) - Context engineering
3. A framework of choice: [frameworks/28-langgraph.md](../experts/agent-architect/frameworks/28-langgraph.md) or [frameworks/29-crewai.md](../experts/agent-architect/frameworks/29-crewai.md)

### Advanced: "How do I orchestrate multi-agent systems?"
1. [patterns/37-langchain-multi-agent-architecture.md](../experts/agent-architect/patterns/37-langchain-multi-agent-architecture.md) - Architectures
2. [patterns/38-mcp-specification.md](../experts/agent-architect/patterns/38-mcp-specification.md) - MCP for standardized tools
3. [experts/17-chip-huyen.md](../experts/agent-architect/experts/17-chip-huyen.md) - Production and failure modes
4. [surveys/47-state-of-agent-engineering.md](../experts/agent-architect/surveys/47-state-of-agent-engineering.md) - Real data from the field

### Specialist: "How do I optimize prompts and context?"
1. [experts/16-elvis-saravia.md](../experts/agent-architect/experts/16-elvis-saravia.md) - Prompting techniques
2. [experts/10-amanda-askell.md](../experts/agent-architect/experts/10-amanda-askell.md) - System prompt design
3. [guides/25-openai-prompting-guides.md](../experts/agent-architect/guides/25-openai-prompting-guides.md) - Agentic prompting
4. [patterns/35-36-lance-martin.md](../experts/agent-architect/patterns/35-36-lance-martin.md) - Advanced context engineering
