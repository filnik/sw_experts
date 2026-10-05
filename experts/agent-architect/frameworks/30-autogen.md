# AutoGen: historical multi-agent framework and migration path

**Reviewed:** 2026-10-05. **Status:** AutoGen is in maintenance mode. Microsoft says it will receive fixes, security patches, and documentation updates, but no new features. For a new Microsoft-framework project, start with **Microsoft Agent Framework**. Use this page to understand an existing AutoGen system or plan migration, not as a default new-project recommendation. [AutoGen repository](https://github.com/microsoft/autogen), [Microsoft migration guide](https://learn.microsoft.com/en-us/agent-framework/migration-guide/from-autogen/).

## Architecture worth understanding

AutoGen's current documented architecture has three layers: **Core** for asynchronous, event-driven message passing; **AgentChat** for higher-level conversational teams; and **Extensions** for model clients, tools, MCP integration, code execution, and other integrations. AutoGen Studio is a separate prototyping UI. This differs from AutoGen **0.2**, whose `ConversableAgent`, `UserProxyAgent`, and `GroupChat` examples are historical APIs. Do not paste 0.2 examples into an AgentChat 0.4+ project. [AutoGen repository](https://github.com/microsoft/autogen), [AutoGen 0.2 migration notice](https://microsoft.github.io/autogen/0.2/).

An AgentChat application creates agents, gives them a model client and tools, then either runs an agent or composes agents into a team. The Core layer is useful when the application needs explicit messages and event routing. A team is not automatically better than a single agent: extra handoffs add cost, latency, and failure paths. Assign specialists only when roles, tools, or context really differ.

## Existing-system guidance

1. Identify whether the code uses 0.2 (`autogen`/`pyautogen`, `ConversableAgent`, `GroupChat`) or newer `autogen_agentchat`, `autogen_core`, and `autogen_ext` packages. Their imports and behavior are not interchangeable.
2. Inventory model clients, tool signatures, code executors, team termination conditions, conversation state, and human approval points before migrating.
3. Keep tool and execution boundaries explicit. Generated code execution requires a sandbox and resource controls. Inspect what a human or another agent can trigger through tools.
4. Test representative multi-turn scenarios, tool failures, and termination loops against the migrated system. A successful import rewrite does not establish behavioral equivalence.

Microsoft's migration guide maps `AssistantAgent` to Agent Framework's `Agent`, and AutoGen teams to typed graph-based workflows. It also points out a material default difference: Agent Framework can continue invoking tools until a final answer, while AutoGen `AssistantAgent` defaults to one tool iteration unless configured otherwise. Agent Framework agents are stateless between invocations unless conversation state is supplied; do not assume AutoGen state carries over unchanged. [Migration guide](https://learn.microsoft.com/en-us/agent-framework/migration-guide/from-autogen/).

## Decision rule

| Situation | Recommendation |
| --- | --- |
| Maintaining an existing AutoGen application | Keep compatible packages pinned; fix defects and plan migration with behavior tests. |
| Starting a Microsoft-stack agent or workflow | Evaluate Microsoft Agent Framework first. |
| Reading a 2023–2024 `ConversableAgent` tutorial | Treat it as AutoGen 0.2 history; verify against current migration docs before implementation. |

## Primary sources

- [AutoGen official repository and maintenance notice](https://github.com/microsoft/autogen)
- [AutoGen to Microsoft Agent Framework migration](https://learn.microsoft.com/en-us/agent-framework/migration-guide/from-autogen/)
- [AutoGen 0.2 documentation and migration notice](https://microsoft.github.io/autogen/0.2/)
- [AutoGen Core guide](https://microsoft.github.io/autogen/stable/user-guide/core-user-guide/index.html)
