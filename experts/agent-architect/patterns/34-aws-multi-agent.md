# AWS Agent Orchestration — AgentCore and Bedrock Agents Classic

**Reviewed:** 2026-10-05. Current platform choices are separate from historical Bedrock Agents examples.

## Material lifecycle change

AWS states that **Amazon Bedrock Agents is now Bedrock Agents Classic**, in maintenance mode and closed to new customers from **July 30, 2026**. Existing customers can continue using it. This does not retire Bedrock models, Knowledge Bases, or Guardrails. AWS recommends AgentCore and distinguishes a managed harness from code-defined agents for custom orchestration. [Agents Classic maintenance mode](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-classic-maintenance-mode.html).

Do not recommend new Classic deployments without checking eligibility. Migration is an application project: evaluate behavior and permissions rather than assuming an imported configuration establishes parity.

## Choose the layer

AgentCore's reviewed overview lists a managed **Harness** for the loop and **Runtime** for hosting code-defined agents. Modular services include Memory, Gateway, Identity, Browser, Code Interpreter, Observability, and Evaluations. Runtime supports multiple frameworks and providers. These capabilities do not prove an application has configured policy or durable business state correctly. [AgentCore overview](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html).

| Choice | Good fit | Application responsibility |
|---|---|---|
| AgentCore Harness | Managed loop with supported configuration | Task contract, permissions, evaluation |
| Runtime with an SDK | Custom loop or orchestration | Loop semantics, checkpoints, policy |
| Existing Agents Classic | Eligible existing workloads | Lifecycle planning and regression tests |
| Explicit workflow around agents | Known stages and approvals | Transitions, retries, compensation |

This is an architectural recommendation, not a compatibility matrix. Confirm region, quotas, pricing, and exact interfaces at implementation time.

## Historical Classic collaboration

Classic uses a supervisor and specialized collaborators. The supervisor delegates based on collaborator instructions; collaborators can have action groups and knowledge-base access. This remains useful for existing customers and migration analysis. [Classic collaboration](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-multi-agent-collaboration.html).

The previous assertion of native recursive supervisor trees with a three-level soft limit was not established by the reviewed official source and is removed. A tree implemented in application code is not evidence of a managed-service feature.

## Durable coordination

Step Functions coordinates explicit state machines and offers an optimized Bedrock integration for documented operations. Do not assume any agent API is an optimized integration merely because model invocation is supported; check the operation or supply a tested adapter. [Step Functions Bedrock integration](https://docs.aws.amazon.com/step-functions/latest/dg/connect-bedrock.html).

Application recommendations:

- Bound concurrent workers for independent reads. Serialize mutations to the same object unless the target supports safe concurrency.
- Record intent and a stable idempotency key before execution. After timeout, reconcile target state before retrying.
- Persist task and approval identifiers independently of conversational sessions. Keep credentials out of summaries.
- Model deadlines, retries, cancellation, partial results, and escalation explicitly.
- Workflow retry is not a transaction. Compensation is another operation that can fail or require authorization.

SQS FIFO deduplication and ordering do not make arbitrary consumer effects exactly once. A message can become visible again after failure or visibility-timeout expiry before deletion. Consumers still need idempotent business operations. [SQS FIFO delivery logic](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/FIFO-queues-understanding-logic.html).

## Multi-agent contracts

Define each collaborator's input, evidence requirements, tool scope, output, ownership, and failure result. A fluent answer is insufficient when a state change is required: record a receipt and check the resulting state.

A2A or MCP makes communication possible; it does not supply authorization, recovery, or a correct delegation policy. Test the deployed clients and versions instead of assuming protocol parity.

## Migration and release checks

1. Inventory instructions, action groups, schemas, knowledge, session behavior, and authorization.
2. Recreate one representative task on the selected AgentCore path.
3. Compare implementations using fixed evaluations, including ambiguous requests and declined actions.
4. Test timeouts, duplicate delivery, worker failures, and restart after mutations.
5. Stage rollout with resource caps, rollback, and trace correlation.

Compare end-to-end success and cost per successful task. See [the engineering playbook](../guides/51-agent-engineering-playbook.md).
