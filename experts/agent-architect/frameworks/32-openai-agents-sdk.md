# OpenAI Agents SDK: application-owned agent runtime

**Reviewed:** 2026-10-05. The OpenAI **Agents SDK** runs in the application's runtime and supplies an agent loop, tools, handoffs, guardrails, sessions, and tracing. It is a production successor to the experimental **Swarm** project; Swarm's routines and API are historical, not current SDK imports. The SDK uses the Responses API by default for OpenAI models. [SDK overview](https://developers.openai.com/api/docs/guides/agents/sdk), [OpenAI agent runtime comparison](https://developers.openai.com/api/docs/guides/agents).

## Choose the runtime deliberately

| Need | Starting point |
| --- | --- |
| Own the model loop and state directly | Responses API |
| Own deployment, storage, tools, and approvals while using a managed agent loop | Agents SDK |
| Use an OpenAI-managed Codex harness with persistent sessions and optional sandbox | Agents API |

An Agents SDK `Agent` has a name, instructions, tools, optional handoffs and guardrails, and optional structured `output_type`. `Runner.run`, `Runner.run_sync`, and streaming runners execute the loop. Tool results and handoffs may require multiple turns before a final output. `Runner.run_sync` is for synchronous entry points; use async calls in async applications. [Agent definitions](https://developers.openai.com/api/docs/guides/agents/define-agents), [Running agents](https://developers.openai.com/api/docs/guides/agents/running-agents).

```python
from agents import Agent, Runner, function_tool

@function_tool
def lookup_policy(topic: str) -> str:
    """Return the approved policy text for a topic."""
    return policy_store.lookup(topic)  # application-provided dependency

agent = Agent(
    name="Policy assistant",
    instructions="Use the policy tool for policy questions. Cite the returned text.",
    tools=[lookup_policy],
)
result = Runner.run_sync(agent, "What is the refund policy?")
print(result.final_output)
```

Configure credentials and a supported model for the deployment; the example intentionally does not assert a live model name. Validate tool inputs and outputs in application code. [Quickstart](https://developers.openai.com/api/docs/guides/agents/quickstart), [Agent definitions](https://developers.openai.com/api/docs/guides/agents/define-agents).

## Two delegation patterns

- **Handoff:** offer another agent through `handoffs=[specialist]` or `handoff(specialist, ...)`. It appears as a tool and transfers control to that specialist for the remainder of the current run. The receiving agent normally sees conversation history; use an input filter or handoff history controls when it should see less. Handoff metadata is not a replacement for application context or authorization. [Orchestration](https://developers.openai.com/api/docs/guides/agents/orchestration).
- **Agent as tool:** expose `specialist.as_tool(...)` to a manager. The manager remains responsible for the final answer and can combine bounded specialist results. Use ordinary Python, including `asyncio.gather`, for deterministic or parallel orchestration when code should choose the flow. [Orchestration](https://developers.openai.com/api/docs/guides/agents/orchestration).

## State, controls, and evidence

Sessions provide an application-selected persistent memory layer; `result.to_input_list()` is another way to pass history into a later run. These are distinct from OpenAI-managed Responses conversation IDs. Choose one strategy deliberately and store only the history needed. [Results and state](https://developers.openai.com/api/docs/guides/agents/results), [Running agents](https://developers.openai.com/api/docs/guides/agents/running-agents).

Input guardrails apply to the first agent in a handoff chain, while output guardrails apply to the final producing agent. For checks around each custom function-tool call, use tool guardrails and server-side authorization. A handoff is not itself covered by function-tool input guardrails. Tracing records generations, tool calls, handoffs, and guardrails; protect sensitive data in traces and set an explicit retention policy. [Guardrails and human review](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals), [Orchestration](https://developers.openai.com/api/docs/guides/agents/orchestration), [Integrations and observability](https://developers.openai.com/api/docs/guides/agents/integrations-observability).

For a production agent, test the final result, the sequence of tool/handoff decisions, refusal/error paths, and approval boundaries. Use a small single-agent baseline before adding more agents.

## Primary sources

- [OpenAI Agents SDK](https://developers.openai.com/api/docs/guides/agents/sdk)
- [Agents and Runner](https://developers.openai.com/api/docs/guides/agents/define-agents)
- [Orchestration](https://developers.openai.com/api/docs/guides/agents/orchestration)
- [Guardrails](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals)
- [OpenAI agent runtime options](https://developers.openai.com/api/docs/guides/agents)
