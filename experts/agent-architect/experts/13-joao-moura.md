# João Moura: role-based collaboration with CrewAI

**Reviewed:** 2026-10-05. João (Joe) Moura is CrewAI's founder and CEO. CrewAI's core design separates autonomous **Crews** of role-defined agents from **Flows** whose methods and state define an explicit process. This division is useful when some work benefits from model flexibility while the surrounding business process needs predictable control. [CrewAI founder statement](https://blog.crewai.com/crewai-on-2025-ia-enablers-list-with-openai-and-anthropic/), [CrewAI introduction](https://docs.crewai.com/en/introduction).

## Architectural contribution

A Crew joins agents and tasks under a process. Agents have roles, goals, instructions, and tools; tasks have descriptions and expected outputs. A sequential process hands prior outputs forward; hierarchical management adds coordination. A Flow uses `@start`, `@listen`, and `@router` for explicit control, and can call a Crew within a wider procedure. [Agents](https://docs.crewai.com/en/concepts/agents), [Tasks](https://docs.crewai.com/en/concepts/tasks), [Crews](https://docs.crewai.com/en/concepts/crews), [Flows](https://docs.crewai.com/en/concepts/flows).

The practical pattern is to place a small Crew in a Flow step when specialist interpretation helps, then make validation, branching, approval, persistence, and final side effects explicit in the Flow or application code. A role name alone does not ensure an agent uses the right evidence or respects a boundary; evaluate task outputs and tool traces.

## Current memory boundary

CrewAI's present documentation uses a **unified `Memory` class**, available as a standalone object or through Crews, Agents, and Flows. `memory=True` enables default Crew memory; a configured `Memory` provides more control and scoped views. Older material describing separate short-term, long-term, entity, and external memory objects belongs to earlier versions. Memory is retrieval-assisted context, not authoritative business state. [CrewAI memory](https://docs.crewai.com/en/concepts/memory).

See [the CrewAI framework note](../frameworks/29-crewai.md) for implementation choices and checks.

## Primary sources

- [CrewAI founder statement](https://blog.crewai.com/crewai-on-2025-ia-enablers-list-with-openai-and-anthropic/)
- [CrewAI introduction](https://docs.crewai.com/en/introduction)
- [Flows](https://docs.crewai.com/en/concepts/flows)
- [Unified memory](https://docs.crewai.com/en/concepts/memory)
