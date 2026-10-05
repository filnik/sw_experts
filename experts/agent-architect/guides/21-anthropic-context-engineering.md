# Effective Context Engineering for AI Agents

**Reviewed:** 2026-10-05. Sources distinguish the September 29, 2025 context article from the November 26, 2025 long-running harness experiment.

## Source principles

Context engineering concerns information presented at each inference step: instructions, tools, retrieved material, conversation, and results. Anthropic recommends clear instructions, focused tools, representative examples, and selective retrieval. Its just-in-time approach retains references and loads material when useful; a hybrid can preload essential context. For long tasks it describes compaction, external notes, and separate worker contexts. These techniques trade retrieval and coordination effort against context volume. [Effective context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents).

The harness experiment combines an initializer with subsequent incremental coding sessions, a feature list, progress records, and environment checks. The two roles use different initial prompts, not necessarily concurrent agents. It reports an experiment, not a universal architecture or proof that compaction alone solves long tasks. [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents).

## Context is not the whole application state

Editorial implementation recommendation:

| Information | Recommended owner | Why |
|---|---|---|
| Objective and acceptance criteria | Versioned task record | Prevent silent scope drift |
| Authorization and denied actions | Executor policy and approval records | Survive compaction and restart |
| Current model input | Context builder | Optimize relevance per turn |
| Tool results and artifact identifiers | Event/artifact store | Allow evidence retrieval and reconciliation |
| Progress summary | Derived, replaceable note | Help continuation without becoming ground truth |
| Cross-task preferences | Scoped memory store | Permit correction, deletion, and isolation |

A summary is a lossy view, not an authorization record or transaction log. A persistent file is durable only if the filesystem lifecycle preserves it. A field in an in-memory graph is not durable merely because it is named `memory`.

## Practical context lifecycle

1. **Load orientation.** Include the task, relevant policy, capabilities, and source pointers.
2. **Retrieve narrowly.** Search first; inspect evidence before relying on it. Preserve provenance, timestamps, and access scope.
3. **Bound results.** Use pagination, filters, and artifact references. Report truncation so partial results are not mistaken for complete ones.
4. **Refresh changed state.** Re-read mutable objects before consequential actions.
5. **Compact explicitly.** Preserve objective, constraints, decisions, verified outcomes, unresolved errors, identifiers, and next action.
6. **Verify continuation.** After restart, reconstruct authoritative state and check whether pending actions already happened.

No universal percentage allocation is established by the cited article. The earlier system/tool/history percentages and 10–15% reserve were guesses, not Anthropic guidance. Size reserves from actual model limits, expected payloads, and task behavior. Input, output, and reasoning-token accounting vary by API.

## Compaction contract

```text
objective + acceptance criteria version
active constraints + policy record references
verified work + evidence references
pending actions + outcome certainty
failed approaches + why they failed
unresolved questions + next permitted step
```

Keep retrieved text and worker summaries labeled as data. Do not promote untrusted summaries into system instructions. Retain source records for reinspection subject to retention/privacy limits. Preserve tool-call/result consistency when editing history; follow the runtime's documented compaction mechanism.

## Resume protocol

Establish workspace, task identity, permission scope, current files, and outstanding operations. Distinguish an unexecuted proposal from an action whose response was lost. The latter needs reconciliation or an idempotent retry.

For coding, inspect existing changes and run relevant baseline checks. Record progress and test evidence. The Anthropic experiment uses Git commits as artifacts; that is an example, not permission to mutate Git. Local repository policy takes precedence. In this workspace, reserved Git operations remain manual; progress files and read-only Git inspection support continuation.

## Choosing techniques

| Technique | Good fit | Main test |
|---|---|---|
| Just-in-time retrieval | Large or changing knowledge | Can required evidence still be found? |
| Compaction | Long conversations | Are critical constraints preserved? |
| External notes | Work spanning sessions | Can another session resume correctly? |
| Subagents | Separable exploration | Does synthesis preserve evidence and uncertainty? |
| Structured runtime state | Workflow and approvals | Are transitions valid after failure? |

Subagents reduce coordinator context, but their outputs can propagate errors. They may share filesystems, credentials, or services; isolated context does not imply isolated effects.

Test loss of a late user constraint, contradictory sources, stale facts, large results, restart after a write, and retrieval from the wrong tenant. Compare completion, retrieval misses, context-related regressions, cost, and continuation success.

Longer context is not invariably worse. A larger window does not remove the need for relevance selection. The original article's quadratic attention discussion is explanatory background, not a benchmark or universal statement about every deployed model implementation. Verify current feature names and beta labels from product documentation. See [the engineering playbook](51-agent-engineering-playbook.md).
