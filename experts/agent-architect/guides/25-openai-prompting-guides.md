# OpenAI prompting guidance for agents

**Reviewed:** 2026-10-05. Prompting is model- and runtime-sensitive. Start with OpenAI's current [prompting overview](https://developers.openai.com/api/docs/guides/prompting), [prompt engineering guide](https://developers.openai.com/api/docs/guides/prompt-engineering), and [reasoning best practices](https://developers.openai.com/api/docs/guides/reasoning-best-practices); then test the exact model and workflow you deploy.

## Write a useful agent contract

Give the agent a concrete objective, available tools, evidence rules, constraints, stopping conditions, and output contract. Put durable application behavior in developer-level instructions; put per-request facts and examples in user input. Delimit retrieved or tool-provided text clearly so it remains data, not a new instruction. Give tools precise names, descriptions, parameter schemas, and failure behavior. Use structured output when downstream software needs fields, and validate those fields outside the model. [Prompt engineering](https://developers.openai.com/api/docs/guides/prompt-engineering), [Function calling](https://developers.openai.com/api/docs/guides/function-calling).

For a long-running agent, specify what counts as completion and which actions need review. Let it check whether a tool result answers the question, and ask for missing information when needed. Avoid giant generic checklists that crowd out task evidence; add a rule when a failure case justifies it, then evaluate the change. [Prompting overview](https://developers.openai.com/api/docs/guides/prompting), [Prompt engineering](https://developers.openai.com/api/docs/guides/prompt-engineering).

## Reasoning-model distinction

OpenAI's reasoning guidance recommends simple, direct prompts and says requests to “think step by step” or reveal chain of thought are unnecessary and can hinder results. Ask for a useful final rationale, sources, calculations, or a verifiable plan when those are needed; do not make hidden reasoning text part of the application contract. Try zero-shot first, then add closely matched examples if evaluations show a gap. Preserve relevant response state across turns according to the chosen API. [Reasoning best practices](https://developers.openai.com/api/docs/guides/reasoning-best-practices).

## Practical template

```text
Objective: <the specific user outcome>
Inputs: <what the agent may trust as task data>
Tools: <when to use each tool and how to handle errors>
Constraints: <permissions, scope, and required checks>
Evidence: <which claims need citations or verification>
Done when: <observable completion criteria>
Output: <format needed by the reader or application>
```

Treat this as a starting structure, not a mandatory prompt to paste everywhere. Test representative normal, adversarial, and ambiguous cases. Compare prompts on task success, tool use, refusals, latency, and cost. [Prompting overview](https://developers.openai.com/api/docs/guides/prompting), [Prompt engineering](https://developers.openai.com/api/docs/guides/prompt-engineering).
