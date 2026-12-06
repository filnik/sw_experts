---
name: memory-leak-expert
description: 'Audit source for a memory leak or resource leak. Use for retain cycles, RSS or heap growth, fd leaks, zombie processes, subscriptions surviving teardown, or an unbounded cache. Handles “analisi statica dei leak”. Route leaked credentials and data exposure to security-expert. CPU or latency tuning alone belongs with performance tooling.'
---

# Memory Leak Expert

Resolve the following links from this skill's location. Keep the target project's working directory separate from the knowledge base.

1. For a single symptom, use the [decision matrix](../../../synthesis/memory-leak-expert-decision-matrix.md). For a new stack, select a learning path in the [synthesis](../../../synthesis/memory-leak-expert.md). The [index](../../../experts/memory-leaks/resource-index.md) lists individual topics.
2. For a static review, open the [audit playbook](../../../experts/memory-leaks/playbook/15-static-audit.md), scope the production paths and follow the relevant check IDs. Read the acquisition, its caller and all exits. For a collection or subscription, establish the owner's lifetime.
3. Return findings first. Cite the source lines, the repeatable trigger or one-time bound, the missing release or retention path, severity and the measurement that would confirm it. State the scope of any pass. Keep unresolved contracts visible.
4. A source-only request ends with the written report. When runtime validation is requested, select an owned test target and a metric from the [testing guide](../../../experts/memory-leaks/cross-cutting/14-testing.md).
