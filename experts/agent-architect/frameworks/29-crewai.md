# CrewAI: Crews, Flows, and current memory

**Reviewed:** 2026-10-05. CrewAI separates **Crews** (agents collaborating on assigned tasks) from **Flows** (code-defined event-driven control, state, routing, and composition). Choose a Crew when specialized roles can collaborate with a clear task contract; choose a Flow when order, branching, persistence, or external integrations must be explicit. They can be combined. [Introduction](https://docs.crewai.com/en/introduction), [Flows](https://docs.crewai.com/en/concepts/flows).

## Crews

`Agent` defines role, goal, backstory, tools, and execution options. `Task` defines the assignment and expected output. `Crew` joins agents and tasks under a process such as sequential or hierarchical. In a sequential process, later tasks can use prior task outputs. A hierarchical process adds manager coordination; it does not guarantee higher quality. Tool permissions and task output contracts still need application-level design. [Agents](https://docs.crewai.com/en/concepts/agents), [Tasks](https://docs.crewai.com/en/concepts/tasks), [Crews](https://docs.crewai.com/en/concepts/crews).

Illustrative documented API shape, with model configuration and live tools intentionally omitted:

```python
from crewai import Agent, Crew, Process, Task

researcher = Agent(role="Researcher", goal="Find relevant evidence",
                   backstory="Checks sources carefully")
task = Task(description="Summarize the supplied material",
            expected_output="A short summary with source references",
            agent=researcher)
crew = Crew(agents=[researcher], tasks=[task], process=Process.sequential)
result = crew.kickoff()
```

Set the appropriate LLM and credentials for the actual deployment before running. [Crews guide](https://docs.crewai.com/en/concepts/crews).

## Flows

A `Flow` uses decorators such as `@start`, `@listen`, and `@router` to connect methods. It can hold unstructured or Pydantic-typed state, call a Crew, route on a result, and persist state. `and_` and `or_` compose trigger conditions. The code, rather than an LLM, controls the Flow's declared branches. A Flow is useful for intake → validation → specialist work → review → publish. [Flows guide](https://docs.crewai.com/en/concepts/flows).

## Memory: current semantics

The current CrewAI documentation describes a **unified `Memory` class**. It replaces the earlier presentation of separate short-term, long-term, entity, and external memory classes. A Crew can set `memory=True` for default memory or pass a configured `Memory` instance. Agents can use shared crew memory or a scoped view. The system analyzes content when saving and uses semantic similarity, recency, and importance for recall. Memory adds extraction, embedding, storage, and retrieval cost; it is not a substitute for the deterministic Flow state or an authoritative database. Specify storage, access scope, retention, and tests for retrieval quality. [Current memory guide](https://docs.crewai.com/en/concepts/memory).

Older examples using `ShortTermMemory`, `LongTermMemory`, `EntityMemory`, or `ExternalMemory` should be treated as version-specific historical material. Do not mix them into a current unified-memory example.

## Production checks

- Make agent tools narrow and side effects reviewable.
- Bound iterations, runtime, and delegation; handle failed tasks in the surrounding Flow.
- Use structured expected outputs where downstream code depends on fields.
- Evaluate the result and the trace: did each task get the evidence it needed, and did any agent make unauthorized assumptions?

## Primary sources

- [CrewAI introduction](https://docs.crewai.com/en/introduction)
- [Agents](https://docs.crewai.com/en/concepts/agents)
- [Tasks](https://docs.crewai.com/en/concepts/tasks)
- [Crews](https://docs.crewai.com/en/concepts/crews)
- [Flows](https://docs.crewai.com/en/concepts/flows)
- [Unified memory](https://docs.crewai.com/en/concepts/memory)
