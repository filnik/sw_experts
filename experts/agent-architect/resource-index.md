# Resource Index: AI Agent Design, Skills, and Orchestration

> **Reviewed: 2026-10-05.** 52 resource identifiers map to 48 topic files. A file can cover multiple resources. Historical research, official product documentation, and community examples are different kinds of evidence. See the [review record](review-2026-10-05.md) and [synthesis](../../synthesis/agent-architect.md).

## Start with Skills and Agent Construction

| # | Guide | Main question |
|---|-------|---------------|
| 48 | [Agent Skills specification](guides/48-agent-skills-specification.md) | What is the portable package contract? |
| 49 | [Writing and evaluating skills](guides/49-writing-and-evaluating-skills.md) | How do I write useful instructions and test routing and outcomes? |
| 50 | [Claude Code agents and skills](guides/50-claude-code-agents-and-skills.md) | How do host skills, subagents, and the Agent SDK differ? |
| 51 | [Agent engineering playbook](guides/51-agent-engineering-playbook.md) | How do I build, evaluate, and operate an agent? |
| 52 | [Codex skills and agents](guides/52-codex-skills-and-agents.md) | How do Codex skills, repository instructions, and agents fit together? |

Use the [Agent Skills standard](https://agentskills.io/specification) for portability, [Claude Code docs](https://code.claude.com/docs/en/skills) and [Codex docs](https://developers.openai.com/codex/skills) for host behavior. Guide 51 links the current runtime sources. Check the chosen runtime's version and permissions before using an example.

## PART 1: Experts and Thought Leaders (19 resources)

Affiliations and citation totals are omitted: these entries identify historical contributions, not a live directory of employment or popularity.

### Foundational Academic Researchers

| # | Expert | Key Contribution | Primary Resource |
|---|---------|-------------------|---------------------|
| [1](experts/01-shunyu-yao.md) | **Shunyu Yao** | **ReAct** paper (ICLR 2023) - reasoning+acting paradigm | [Paper](https://arxiv.org/abs/2210.03629), [PhD Dissertation](https://ysymyth.github.io/papers/Dissertation-finalized.pdf) |
| [2](experts/02-karthik-narasimhan.md) | **Karthik Narasimhan** | Co-author of ReAct, **SWE-bench**, **SWE-agent**, **CoALA** (Cognitive Architectures for Language Agents) | [Google Scholar](https://scholar.google.com/citations?user=euc0GX4AAAAJ) |
| [3](experts/03-noah-shinn.md) | **Noah Shinn** | **Reflexion** (NeurIPS 2023) - verbal reinforcement learning for agents | [Paper](https://arxiv.org/abs/2303.11366), [GitHub](https://github.com/noahshinn/reflexion) |
| [4](experts/04-jason-wei.md) | **Jason Wei** | **Chain-of-Thought prompting** - foundational technique for agent reasoning  | [Paper](https://arxiv.org/abs/2201.11903) |
| [5](experts/05-joon-sung-park.md) | **Joon Sung Park** | **Generative Agents** (UIST 2023, Best Paper) - 25 agents in social simulation with memory, reflection, planning | [Paper](https://arxiv.org/abs/2304.03442), [GitHub](https://github.com/joonspk-research/generative_agents) |

### Industry Leaders and Framework Builders

| # | Expert | Key Contribution | Primary Resource |
|---|---------|-------------------|---------------------|
| [6](experts/06-andrew-ng.md) | **Andrew Ng** | Defined the **4 agentic patterns** (Reflection, Tool Use, Planning, Multi-Agent) | [Course](https://www.deeplearning.ai/courses/agentic-ai/), [Blog](https://landing.ai/blog/andrew-ng-a-look-at-ai-agentic-workflows-and-their-potential-for-driving-ai-progress/) |
| [7](experts/07-harrison-chase.md) | **Harrison Chase** | Creator of **LangChain** and **LangGraph**, concepts of "context engineering" and "deep agents" | [Sequoia Podcast](https://sequoiacap.com/podcast/context-engineering-our-way-to-long-horizon-agents-langchains-harrison-chase/) |
| [8](experts/08-lilian-weng.md) | **Lilian Weng** | Seminal post **"LLM Powered Autonomous Agents"** - formula Agent = LLM + Memory + Planning + Tool Use | [Blog Post](https://lilianweng.github.io/posts/2023-06-23-agent/) |
| [9](experts/09-andrej-karpathy.md) | **Andrej Karpathy** | **"Software 3.0"** vision, concepts of "agentic engineering" and "context engineering" | [Blog](https://karpathy.bearblog.dev/year-in-review-2025/) |
| [10](experts/10-amanda-askell.md) | **Amanda Askell** | Work on model character and Claude's Constitution - "agent character engineering" | [Constitution](https://www.anthropic.com/constitution) |
| [11](experts/11-schluntz-zhang.md) | **Erik Schluntz & Barry Zhang** | **"Building Effective Agents"** guide - taxonomy of composable patterns (prompt chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer) | [Guide](https://www.anthropic.com/engineering/building-effective-agents) |
| [12](experts/12-chi-wang.md) | **Chi Wang** | Creator of **AutoGen** - first framework for multi-agent conversations | [Paper](https://arxiv.org/abs/2308.08155) |
| [13](experts/13-joao-moura.md) | **Joao Moura** | Creator of **CrewAI** - role-based multi-agent orchestration (Crews + Flows) | [CrewAI](https://crewai.com/), [GitHub](https://github.com/crewaiinc/crewai) |
| [14](experts/14-jerry-liu.md) | **Jerry Liu** | Concept of **Agentic RAG** - document-level agents orchestrated by a meta-agent | [DeepLearning.AI Course](https://www.deeplearning.ai/short-courses/building-agentic-rag-with-llamaindex/) |

### Educators and Community Builders

| # | Expert | Key Contribution | Primary Resource |
|---|---------|-------------------|---------------------|
| [15](experts/15-simon-willison.md) | **Simon Willison** | Coined "prompt injection", **"Agentic Engineering Patterns"** guide (2026) | [Guide](https://simonwillison.net/guides/agentic-engineering-patterns/), [Blog](https://simonwillison.net/) |
| [16](experts/16-elvis-saravia.md) | **Elvis Saravia** | **Prompt Engineering Guide** - an open-source resource for prompting techniques | [Guide](https://www.promptingguide.ai/), [GitHub](https://github.com/dair-ai/Prompt-Engineering-Guide) |
| [17](experts/17-chip-huyen.md) | **Chip Huyen** | **"AI Engineering"** book (O'Reilly 2025) - patterns for agents in production | [Book](https://www.oreilly.com/library/view/ai-engineering/9781098166298/) |
| [18](experts/18-yohei-nakajima.md) | **Yohei Nakajima** | Creator of **BabyAGI** - first viral autonomous agent with task planning | [Blog](https://yoheinakajima.com/birth-of-babyagi/), [GitHub](https://github.com/yoheinakajima/babyagi) |
| [19](experts/19-swyx.md) | **Swyx (Shawn Wang)** | Founder of the **Latent Space** podcast/newsletter, AI Engineer conference | [Latent Space](https://www.latent.space/) |

---

## PART 2: Original Official Guides (8 resources; implementation additions 48–52 above)

| # | Resource | Organization | What It Covers |
|---|---------|---------------|------------|
| [20](guides/20-anthropic-building-effective-agents.md) | [Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents) | Anthropic | Workflow vs agents taxonomy, 5 composable patterns, "simple over complex" philosophy |
| [21](guides/21-anthropic-context-engineering.md) | [Effective Context Engineering for AI Agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) | Anthropic | Context management across the agent lifecycle, "just in time" context loading |
| [22](guides/22-claude-cookbooks.md) | [Claude Cookbooks](https://github.com/anthropics/claude-cookbooks) | Anthropic | Practical recipes: tool use, agent skills, automatic compaction, multi-step workflows |
| [23](guides/23-openai-agents-sdk.md) | [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) | OpenAI | Python and TypeScript agent SDK; distinct from the managed Agents API: handoffs, guardrails, MCP, tracing |
| [24](guides/24-openai-cookbook-agents.md) | [OpenAI Cookbook - Agents](https://cookbook.openai.com/topic/agents) | OpenAI | Practical notebooks: orchestration, routines/handoffs, Deep Research, context engineering |
| [25](guides/25-openai-prompting-guides.md) | [OpenAI prompting guidance](https://developers.openai.com/api/docs/guides/prompt-engineering) | OpenAI | Current reasoning-model guidance; historical examples scoped by model |
| [26](guides/26-google-adk.md) | [Google Agent Development Kit (ADK)](https://adk.dev/) | Google | ADK 2.0 graph, dynamic and collaborative workflows; model support varies |
| [27](guides/27-google-multi-agent-patterns.md) | [Multi-Agent Patterns in ADK](https://developers.googleblog.com/developers-guide-to-multi-agent-patterns-in-adk/) | Google | Specific patterns: sequential, parallel, hierarchical, dynamic routing |

---

## PART 3: Open-Source Frameworks (5 resources)

| # | Framework | Approach | GitHub | Docs |
|---|-----------|-----------|--------|------|
| [28](frameworks/28-langgraph.md) | **LangGraph** | Graph-based, stateful | [GitHub](https://github.com/langchain-ai/langgraph) | [Docs](https://docs.langchain.com/oss/python/langgraph/workflows-agents) |
| [29](frameworks/29-crewai.md) | **CrewAI** | Role-based, Crews + Flows | [GitHub](https://github.com/crewAIInc/crewAI) | [Docs](https://docs.crewai.com) |
| [30](frameworks/30-autogen.md) | **AutoGen** | Maintenance; see Microsoft Agent Framework for new development | [GitHub](https://github.com/microsoft/autogen) | [Docs](https://microsoft.github.io/autogen/stable/) |
| [31](frameworks/31-llamaindex-agents.md) | **LlamaIndex AgentWorkflow** | RAG-focused, document-centric | [GitHub](https://github.com/run-llama/llama_index) | [Docs](https://developers.llamaindex.ai/python/framework/use_cases/agents/) |
| [32](frameworks/32-openai-agents-sdk.md) | **OpenAI Agents SDK** | Application-run agents; Python and TypeScript | [GitHub](https://github.com/openai/openai-agents-python) | [Docs](https://openai.github.io/openai-agents-python/) |

---

## PART 4: Architecture and Design Patterns (7 resources)

| # | Resource | Author | URL |
|---|---------|--------|-----|
| [33](patterns/33-azure-agent-patterns.md) | Azure AI Agent Design Patterns | Microsoft | [Link](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) |
| [34](patterns/34-aws-multi-agent.md) | AWS agent runtime choices | AWS | [AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html), [Agents Classic lifecycle](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-classic-maintenance-mode.html) |
| [35](patterns/35-36-lance-martin.md) | Agent Design Patterns (blog) | Lance Martin (LangChain) | [Link](https://rlancemartin.github.io/2026/01/09/agent_design/) |
| [36](patterns/35-36-lance-martin.md) | Context Engineering for Agents (blog) | Lance Martin | [Link](https://rlancemartin.github.io/2025/06/23/context_engineering/) |
| [37](patterns/37-langchain-multi-agent-architecture.md) | Choosing the Right Multi-Agent Architecture | LangChain Blog | [Link](https://blog.langchain.com/choosing-the-right-multi-agent-architecture/) |
| [38](patterns/38-mcp-specification.md) | Model Context Protocol (MCP) Spec | Anthropic / Linux Foundation | [Spec](https://modelcontextprotocol.io/specification/2026-07-28) |
| [39](patterns/39-willison-agentic-patterns.md) | Agentic Engineering Patterns | Simon Willison | [Link](https://simonwillison.net/guides/agentic-engineering-patterns/) |

---

## PART 5: GitHub Repositories with Patterns and Examples (4 resources)

| # | Repo | Description |
|---|------|-------------|
| [40](repos/40-43-github-pattern-repos.md) | [promptadvisers/agentic-design-patterns-docs](https://github.com/promptadvisers/agentic-design-patterns-docs) | 21 agentic patterns with diagrams and use cases |
| [41](repos/40-43-github-pattern-repos.md) | [nibzard/awesome-agentic-patterns](https://github.com/nibzard/awesome-agentic-patterns) | Curated catalog of agentic patterns |
| [42](repos/40-43-github-pattern-repos.md) | [arunpshankar/Agentic-Workflow-Patterns](https://github.com/arunpshankar/Agentic-Workflow-Patterns) | Community Python workflow examples; verify dependencies and behavior |
| [43](repos/40-43-github-pattern-repos.md) | [muratcankoylan/Agent-Skills-for-Context-Engineering](https://github.com/muratcankoylan/Agent-Skills-for-Context-Engineering) | Agent Skills for context engineering and multi-agent |

---

## PART 6: Academic Surveys and Reports (4 resources)

| # | Resource | Description |
|---|---------|-------------|
| [44](surveys/44-rise-potential-llm-agents.md) | [The Rise and Potential of LLM-Based Agents (Survey, 86 pp.)](https://arxiv.org/abs/2309.07864) | Comprehensive survey + [paper list GitHub](https://github.com/WooooDyy/LLM-Agent-Paper-List) |
| [45](surveys/45-emerging-agent-architectures.md) | [Emerging AI Agent Architectures Survey](https://arxiv.org/html/2404.11584v1) | Covers ReAct, Reflexion, and other architectural patterns |
| [46](surveys/46-llm-agent-methodology-survey.md) | [LLM Agent: A Survey on Methodology, Applications and Challenges](https://arxiv.org/abs/2503.21460) | 2025 survey with methodology-centered taxonomy |
| [47](surveys/47-state-of-agent-engineering.md) | [State of Agent Engineering (2025 survey)](https://www.langchain.com/state-of-agent-engineering) | 1,340 responses collected Nov–Dec 2025; source page displays June 2026; sample limits apply |

---

## Quick Reference: Where to Start

**If you want to understand the theory:**
1. Lilian Weng - "LLM Powered Autonomous Agents" (#8)
2. Andrew Ng - 4 agentic patterns (#6)
3. Survey "Rise and Potential of LLM-Based Agents" (#44)

**If you want to build right away:**
1. Agent engineering playbook (#51)
2. Skills authoring (#48–49) and the selected host (#50 or #52), if building inside a coding host
3. The runtime-specific guide selected from the decision matrix, if building an application

**If you want to optimize prompts:**
1. Elvis Saravia - Prompt Engineering Guide (#16)
2. OpenAI model-specific prompting guidance (#25)
3. Anthropic - Context Engineering (#21)

**If you want multi-agent:**
1. CrewAI (#29) for role-based approach
2. LangGraph (#28) for graph-based approach
3. Inspect the lifecycle and migration notes in AutoGen / Microsoft Agent Framework (#30) before adopting a conversational framework
