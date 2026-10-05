# Community Repositories for Agent Patterns (Resources 40–43)

> **Reviewed: 2026-10-05.** These repositories are primary sources for their own contents, not normative specifications or independent evidence that a pattern improves production outcomes. Counts and contents change; inspect the actual file and revision before adopting an example.

## 40. Agentic Design Patterns Documentation

[promptadvisers/agentic-design-patterns-docs](https://github.com/promptadvisers/agentic-design-patterns-docs) describes a collection of 21 patterns, combining textual explanations with visual material. It is useful for discovering vocabulary and alternative decompositions.

**Use it for:** identifying candidate patterns to compare, explaining a workflow, or finding an example to investigate.

**Verify before adoption:** that the example has a real implementation, supported dependencies, observable error handling, and a measurable benefit for the task. A pattern diagram does not specify retry safety, authorization, or persistence semantics.

## 41. Awesome Agentic Patterns

[nibzard/awesome-agentic-patterns](https://github.com/nibzard/awesome-agentic-patterns) is a community catalogue that asks entries to be repeatable, agent-focused, and traceable to public sources. It provides a broad discovery surface for orchestration, context, tools, evaluation, and operational techniques.

The previous KB froze category counts and treated inclusion as proof of production validation. Those assumptions are not reliable. Follow an entry's original evidence, distinguish an author's experience from a controlled comparison, and inspect whether the problem matches yours.

## 42. Agentic Workflow Patterns

[arunpshankar/Agentic-Workflow-Patterns](https://github.com/arunpshankar/Agentic-Workflow-Patterns) demonstrates Python workflow designs and documents reflection and other composition patterns. It is a community implementation repository, not Google's ADK specification or an official Google recommendation.

Inspect the source and dependency declarations before running it. Translate a useful control-flow idea into the selected runtime rather than copying an old API call without verification. See [ADK](../guides/26-google-adk.md) for Google-specific implementation guidance.

## 43. Agent Skills for Context Engineering

[muratcankoylan/Agent-Skills-for-Context-Engineering](https://github.com/muratcankoylan/Agent-Skills-for-Context-Engineering) packages context-management and agent-design guidance as skills. The inspected catalogue covers foundational context topics, architectures, operational evaluation, and additional experimental approaches.

It is a useful example of reusable procedural knowledge. Its contents are not the Agent Skills standard, and being cited in another work does not certify its procedures as correct or production-ready. Avoid preserving a fixed skill count or a claim of peer review without inspecting the cited publication and its status.

For the actual format and host behavior, use [the portable specification guide](../guides/48-agent-skills-specification.md), [authoring and evaluation](../guides/49-writing-and-evaluating-skills.md), [Claude Code](../guides/50-claude-code-agents-and-skills.md), or [Codex](../guides/52-codex-skills-and-agents.md).

## Comparing patterns — KB synthesis

| Design question | Candidate technique | Evidence needed |
|-----------------|---------------------|-----------------|
| Does the task contain independent subtasks? | Parallel workers | Better latency or coverage after accounting for synthesis and coordination |
| Does additional feedback improve results? | Evaluator and revision loop | Held-out outcome improvement, bounded iteration cost, independent checks |
| Is needed context being lost? | Retrieval, compaction, scoped contexts | Fewer omitted constraints and retrieval errors on representative tasks |
| Is the same procedure repeated? | Skill and optional deterministic helper | Correct activation, useful execution, and fewer repeated mistakes |
| Do partial failures repeat external actions? | Durable state and idempotency | Interruption/retry tests showing intended final state |
| Are tool permissions too broad? | Scoped tools and runtime authorization | Attempts outside the authorized scope are rejected |

These are alternatives to evaluate, not a consensus maturity ladder. A single deterministic step or one well-equipped agent may be sufficient. Multi-agent execution and reflection are optional design choices.

## Adoption workflow

Read the repository file, its license, and the relevant dependencies. Select the smallest part that solves an observed problem. Define an acceptance test against the current baseline before integrating it. Record the source revision in the consuming project when reproducibility matters.

Treat imported instructions, scripts, and sample tool outputs as untrusted material during review. A community skill cannot expand filesystem, network, credential, or publication permissions. Keep reusable knowledge separate from execution policy.
