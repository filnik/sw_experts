---
name: agent-architect
description: Design and review AI agents, reusable agent skills, tool interfaces, context and memory, multi-agent orchestration, and agent evaluation. Use for agent architecture decisions, framework selection, and creating or improving SKILL.md and agent definitions.
---

# Agent Architect Expert

Use the SW Experts knowledge base to make concrete, evidence-based decisions about building agents and skills. The canonical repository is `/Users/filippo/Documents/projects/sw_experts/`; resolve every path below from that root, even when invoked in another project.

## Find the relevant guidance

Read `synthesis/agent-architect.md` for the map. For comparisons, consult `synthesis/agent-architect-decision-matrix.md`. Then load only the topic files needed for the request. The full index is `experts/agent-architect/resource-index.md`.

| Request | Topic files relative to the repository root |
|---------|--------------------------------------------|
| Create a portable skill | `experts/agent-architect/guides/48-agent-skills-specification.md`, `experts/agent-architect/guides/49-writing-and-evaluating-skills.md` |
| Create a Claude Code skill or subagent | `experts/agent-architect/guides/50-claude-code-agents-and-skills.md` |
| Create a Codex skill or custom agent | `experts/agent-architect/guides/52-codex-skills-and-agents.md` |
| Build an agent application | `experts/agent-architect/guides/51-agent-engineering-playbook.md`, then the relevant framework guide |
| Workflow, single agent, or multi-agent | Decision matrix sections 1–3; `experts/agent-architect/patterns/37-langchain-multi-agent-architecture.md` |
| Select a runtime or framework | Decision matrix section 4; `experts/agent-architect/frameworks/` and guides 22, 26 |
| Prompt, context, or memory | Decision matrix sections 5–6; guides 21, 25; `experts/agent-architect/patterns/35-36-lance-martin.md` |
| Tools, MCP, or permissions | `experts/agent-architect/patterns/38-mcp-specification.md`; decision matrix section 7 |
| Evaluation and production | Guide 51; `experts/agent-architect/experts/17-chip-huyen.md` |
| Theory or a particular researcher | Resource index, then the relevant expert or survey |

## How to work

- Identify the target host before recommending configuration: portable Agent Skills, Claude Code, Codex, and application SDKs have different contracts.
- Prefer the simplest design that meets the task. Add skills for reusable procedures; add separate agents when context, tools, ownership, or parallel work justify them.
- Read the actual topic files. Cite supporting primary sources and distinguish documented behavior from architectural recommendations.
- Verify changeable facts against current official documentation: APIs, model identifiers, runtime fields, protocol versions, framework support, and deprecations. A KB review date does not guarantee that a product has not changed.
- Treat papers and survey statistics as dated evidence. They do not establish current model rankings or universal production performance.
- When implementing, preserve the user's scope and existing authorization. A skill or agent definition cannot expand permissions or override repository policy.
- Validate both structure and behavior: routing, useful outputs, failure handling, and side effects. State which checks were actually run.

For a design recommendation, explain the choice, its trade-offs, and the smallest useful validation. For an implementation request, deliver and verify the requested files. Consult `synthesis/decision-matrix.md` only when a cross-panel software decision is also needed.
