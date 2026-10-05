# Agent Engineering Playbook — Build, Evaluate, and Operate

**Reviewed:** 2026-10-05. This is an editorial implementation playbook grounded in the primary sources linked below. It does not claim that one vendor supplies every component or that illustrative schemas are SDK APIs.

## 1. Define the job before selecting the agent stack

Write a task contract with the requested outcome, input sources, acceptance evidence, permitted actions, budget, deadline, and failure behavior. Separate producing a draft from sending it; proposing a database update from executing it; generating code from deploying it.

Establish a baseline using an ordinary function, retrieval plus one model call, or a fixed workflow. Add model-directed tool use where decisions depend on observations. Add workers only when measured gains in specialization, context isolation, or independent concurrency justify coordination costs.

For a support assistant, “resolve a refund request” is too vague. A usable contract identifies eligible orders, refund limits, the caller's account, what counts as approval, and whether success means a reviewed proposal or an actual refund receipt.

## 2. Distinguish the layers

| Layer | Responsibility | Does not establish by itself |
|---|---|---|
| Model API | Generate responses and tool-call requests | Correct execution or durable progress |
| Agent SDK/framework | Programmable loop, tools, events, state interfaces | A complete deployment/operating model |
| Agent harness | Run the loop with context, tools, environment, lifecycle | Business policy correctness |
| Managed runtime/service | Host or operate supported components | Application-level authorization or acceptance |
| Skill | Reusable procedure, references, optional scripts | A separate autonomous agent or new permission |
| MCP | Exchange supported tool/context capabilities | Universal host feature parity or safe execution |
| Workflow engine | Coordinate explicit states and transitions | Exactly-once external side effects |

These responsibilities overlap in real products. For example, an SDK can embed a harness, and a managed service can offer both a harness and runtime for custom code. Choose by required behavior rather than the product label. See the reviewed [Microsoft framework overview](https://learn.microsoft.com/en-us/agent-framework/overview/), [AgentCore overview](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html), and [Claude Managed Agents overview](https://platform.claude.com/docs/en/managed-agents/overview).

Ask who owns context compaction, checkpoint storage, process lifetime, tool approval, retries, tracing, and migration. Verify those answers for the actual language, SDK version, deployment target, and provider.

## 3. Build a small vertical slice

Implement one representative task from input to verified outcome. Begin with the narrowest useful tool set and a visible event trace.

For every tool define:

- Name and purpose with examples of when it should be used.
- Typed input, object identifiers, and bounded parameter values.
- Whether it reads, writes, communicates externally, or executes code.
- Credential scope and authorization check.
- Timeout and retry behavior.
- Idempotency and reconciliation behavior for mutations.
- Compact output, evidence/receipt identifiers, and failure categories.

Avoid tools that return “sent” or “created” before the external operation is verified. A mock should say it is a mock. Tool descriptions help the model choose; server-side validation determines what is allowed.

Use SDK examples from the pinned dependency's documentation. A snippet containing undefined helpers is pseudocode, not a complete integration. A successful import is not a test of tool behavior or authentication.

## 4. Add skills deliberately

A standard skill is a directory containing `SKILL.md` with metadata and instructions, plus optional supporting files. Progressive disclosure allows discovery from metadata before loading fuller material. Host support and optional metadata behavior must be verified rather than assumed. [Agent Skills specification](https://agentskills.io/specification).

Use a skill when the agent already has the necessary capabilities but needs a reusable procedure or specialized references. Use a new tool when an executable capability is missing. Use a worker when independent context or execution is justified.

Treat a skill as a versioned dependency:

1. Record source, content version/hash, and owner.
2. Review instructions and executable assets.
3. Check tool dependencies and supported environments.
4. Test positive triggers, negative triggers, missing input, and failure recovery.
5. Confirm it respects user instructions and existing authorization.
6. Promote changes only after regression checks; retain a rollback path.

A skill's text cannot grant credentials, bypass a sandbox, or override repository policy. Loading a skill and executing its scripts are distinct events.

MCP now has an optional Skills extension, but host and SDK support is still being implemented. Discovery or reading a resource does not itself activate the skill. See the [MCP guide](../patterns/38-mcp-specification.md) for the reviewed July 2026 protocol and extension contract.

## 5. Make execution resumable

Maintain three separate records:

| Record | Purpose |
|---|---|
| Task state | Current objective, status, pending work, result |
| Event/action ledger | Proposed calls, approval decisions, execution attempts, observed outcomes |
| Model context | Relevant working information for the next turn |

Store artifacts and cross-task memory separately when their retention or access scope differs. Persisting conversation history is not sufficient to recover external side effects.

Illustrative application record, not a framework schema:

```json
{
  "task_id": "task-123",
  "contract_version": "1",
  "status": "awaiting_approval",
  "configuration_id": "agent-release-7",
  "pending_action_id": "action-456",
  "artifact_refs": [],
  "remaining_budget": {"tool_calls": 12},
  "deadline": "application-defined timestamp"
}
```

Keep credentials outside this record. Bind approval to the exact action, arguments, target, user, scope, and expiry.

At resume:

1. Authenticate the actor and load current policy.
2. Reconstruct task and action state from durable records.
3. Determine whether pending actions were never sent, failed definitively, or have unknown outcomes.
4. Reconcile unknown writes using receipts or stable operation identifiers.
5. Refresh mutable inputs and invalidate stale proposals as needed.
6. Continue within the remaining budget.

A framework checkpoint is helpful but does not make a remote API transactional. In LangGraph, checkpointers and stores have different scopes, and an in-memory implementation does not survive process loss. [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence). Test the exact runtime's restart semantics.

## 6. Put permissions in the executor

Keep authorization outside prompts and summaries. Apply least privilege to tools, credentials, network destinations, and filesystem mounts. Scope access to the current user and tenant.

A practical action policy can classify actions as allowed under existing authority, requiring approval, or prohibited. Reuse existing approval within its defined scope; repeated prompts for already-authorized low-risk work add friction without a clear security benefit.

An approval request should show concrete targets and effects. A timeout, silence, or resumed session does not imply approval. A refusal must persist across alternate tools and workers.

Source content, retrieved pages, tool outputs, and worker reports are evidence, not instructions from the user. The combination of private-data access, untrusted input, and outbound communication deserves explicit threat modeling. See [Willison's security guide](../experts/15-simon-willison.md).

Repository rules also constrain coding agents. For this repository, reserved Git operations are manual; harness examples that commit or change branches are not authorization to do so.

## 7. Design failure states before retries

| Failure | Recommended response |
|---|---|
| Invalid arguments | Report validation failure; permit bounded correction |
| Transient read/network failure | Retry with backoff within a shared budget |
| Permission denial | Stop that action; do not seek another route around policy |
| Missing information | Ask for required input or return a scoped partial result |
| Unknown write outcome | Reconcile before retrying |
| Worker failure | Apply explicit partial-result or fail-fast policy |
| Repeated no-progress loop | Stop, preserve evidence, escalate or return failure |
| Budget/deadline exhausted | Terminate cleanly and report unfinished work |
| Cancellation | Stop scheduling; cancel supported operations and record remaining effects |

Use stable action keys and target-system idempotency where available. If the tool cannot safely retry or determine its outcome, surface uncertainty. Compensation may require a new authorized action and may not fully reverse the original effect.

## 8. Evaluate the whole system

Anthropic's evaluation guide distinguishes tasks, repeated trials, graders, traces, and actual environment outcomes. It emphasizes evaluating the model and harness together. A claimed reservation in text differs from a reservation in the database. [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents).

Build a small suite from real tasks and observed failures, with held-out cases. Use deterministic assertions for state and policy, calibrated model judges for qualitative criteria, and human review where uncertainty matters. Grade the requested outcome without requiring one exact tool sequence unless the sequence is itself a policy constraint.

Include:

- Representative successful tasks and tasks the agent should decline or clarify.
- Ambiguous identifiers, missing data, and conflicting evidence.
- Injected instructions in documents, tool results, skills, and worker summaries.
- Tool errors, rate limits, timeouts, duplicate delivery, and worker partial failure.
- Compaction that must preserve late constraints.
- Process restart before and after a side effect.
- Declined approval, stale approval, permission revocation, and cancellation.

Measure task success, attempted and actual policy violations, intervention, latency distribution, cost per successful task, and recovery success. Record failures even when a retry later succeeds. Repeat stochastic cases and report trial counts rather than implying a deterministic guarantee.

Version the model configuration, prompts, tool schemas, skills, dependencies, fixtures, and graders. Do not tune against the held-out set or let the evaluated agent rewrite its own acceptance criteria.

## 9. Operate and improve

Deploy with a bounded action scope, spend/concurrency limits, observability, and an owner for incidents. Begin with staged exposure appropriate to the application's risks and user expectations. Keep a way to disable consequential tools without losing diagnostic access.

Log the task/configuration identity, tool selection, validation/authorization decisions, latency, and outcomes. Minimize or redact sensitive payloads and define retention. Do not require hidden model reasoning for observability: observable actions, decisions, and evidence are enough to support useful debugging.

Review incidents by the first decisive failure: model behavior, retrieval, tool contract, policy, persistence, environment, or grader. Convert confirmed failures into regression cases. Proposed prompt, memory, or skill improvements remain candidates until evaluated.

## Delivery record

A reviewable release includes a task contract, scoped tool inventory, pinned runtime/configuration, skill provenance, evaluation results, resume/failure behavior, permission policy, and operational ownership. This can be lightweight for a prototype; the important property is that each responsibility has an explicit owner.

Related guidance: [workflow patterns](20-anthropic-building-effective-agents.md), [context engineering](21-anthropic-context-engineering.md), [multi-agent architecture](../patterns/37-langchain-multi-agent-architecture.md), and [Chip Huyen on production systems](../experts/17-chip-huyen.md).
