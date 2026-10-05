# Chi Wang: AutoGen's multi-agent research and its present status

**Reviewed:** 2026-10-05. Chi Wang was a leading voice in Microsoft's AutoGen research and described agents as entities that act on human intent through messages, responses, actions, and interaction with other agents. His distinction between an **agent interface** and a **multi-agent architecture** is still useful: several named roles do not automatically create a better system. [Agents in AutoGen](https://microsoft.github.io/autogen/0.2/blog/2024/05/24/Agent/), [AutoGen update by Chi Wang](https://microsoft.github.io/autogen/0.2/blog/2024/03/03/AutoGen-Update/).

## Enduring design lessons

- Communication is a design primitive: specify who sends what, when a recipient acts, and what ends the exchange.
- A team needs explicit termination and escalation rules. Without them, agents can bounce work indefinitely or repeat tool use.
- Code execution and external tools require bounded privileges, observation, and human control for consequential actions.
- Compare a multi-agent design with a capable single agent plus tools. Specialization should improve measurable accuracy, context isolation, or operational ownership.

## Historical API boundary

Much of Chi Wang's early writing and many AutoGen examples describe **AutoGen 0.2**, including `ConversableAgent`, `UserProxyAgent`, and `GroupChat`. The later 0.4 architecture split into Core, AgentChat, and Extensions packages. As of this review, the official AutoGen repository states it is in **maintenance mode** and recommends **Microsoft Agent Framework** for new projects. The migration guide maps the concepts and highlights changes in agent state and tool-loop defaults. [AutoGen repository](https://github.com/microsoft/autogen), [Microsoft migration guide](https://learn.microsoft.com/en-us/agent-framework/migration-guide/from-autogen/).

Treat AutoGen as an important conceptual source and existing-system technology, not the unqualified default for a new build. See [the AutoGen framework note](../frameworks/30-autogen.md) for current maintenance guidance.

## Primary sources

- [Chi Wang, Agents in AutoGen](https://microsoft.github.io/autogen/0.2/blog/2024/05/24/Agent/)
- [Chi Wang, AutoGen update](https://microsoft.github.io/autogen/0.2/blog/2024/03/03/AutoGen-Update/)
- [AutoGen official repository](https://github.com/microsoft/autogen)
- [AutoGen migration guide](https://learn.microsoft.com/en-us/agent-framework/migration-guide/from-autogen/)
