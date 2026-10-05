# Simon Willison — Agentic Engineering Patterns in Practice

**Reviewed:** 2026-10-05. The source is an evolving practitioner guide, not a fixed protocol specification.

## Scope

Willison's guide concerns getting useful, reviewable software from coding agents. Its chapters cover engineering habits, agent operation, testing, understanding code, and annotated prompts. Keep these practices distinct from his separate prompt-injection research. [Agentic Engineering Patterns](https://simonwillison.net/guides/agentic-engineering-patterns/).

## An evidence-oriented coding loop

1. **Establish the baseline.** Run relevant existing tests to learn the project's workflow and identify pre-existing failures. This is more informative than assuming a later failure was introduced by the change. [First run the tests](https://simonwillison.net/guides/agentic-engineering-patterns/first-run-the-tests/).
2. **Use red/green tests where they add value.** For a regression or behavioral requirement, make the test fail for the intended reason before implementing the fix. Passing an unrelated or ineffective test is not evidence of correction. [Red/green TDD](https://simonwillison.net/guides/agentic-engineering-patterns/red-green-tdd/).
3. **Exercise real behavior.** Browser interaction, a running API, or a library usage example can expose integration failures that unit tests miss. Preserve reproducible commands and observed results. [Agentic manual testing](https://simonwillison.net/guides/agentic-engineering-patterns/agentic-manual-testing/).
4. **Understand the result.** A source-grounded walkthrough or interactive explanation can make unfamiliar generated code inspectable. Interactive explanations include visual demonstrations, not merely conversational questions. [Linear walkthroughs](https://simonwillison.net/guides/agentic-engineering-patterns/linear-walkthroughs/), [Interactive explanations](https://simonwillison.net/guides/agentic-engineering-patterns/interactive-explanations/).
5. **Review before handing off.** Do not pass unreviewed generated code to collaborators as if generating it completed the engineering work. [Anti-patterns](https://simonwillison.net/guides/agentic-engineering-patterns/anti-patterns/).

These recommendations do not require elaborate new tests for every reversible documentation change. Match verification to the behavior and risk. A test generated from an implementation can reproduce the same misunderstanding; derive assertions from the requirement and observable result.

## Make the work reviewable — editorial checklist

A useful completion record says:

- What behavior changed and why.
- What files or artifacts changed.
- Which checks ran and what they established.
- What could not be checked.
- Which actions remain pending and who is responsible.

Separate “the tool returned success” from “the user outcome was verified.” Screenshots and execution notes are evidence of particular observations, not proof of all possible behavior. Avoid presenting a worker's claimed test result as your own verified result without inspecting it.

## Git, delegation, and permissions

Version-control practices can improve review and recovery, but examples in an external guide are not authorization. Follow the active repository policy. Here, reserved Git operations are for Filippo to perform manually; inspect status/diffs and provide appropriate commands instead of executing those operations.

Subagents are useful for separable research or review. Give them narrow ownership and evidence requirements; account for shared files and credentials. A subagent does not inherently have a smaller model, fewer privileges, or lower cost. Delegate only when authorized by the task or applicable rules.

Do not claim that a coding product asks before every action by default. Permission modes vary by product, configuration, tool, and action. Confirm the actual runtime policy.

## Security connection

Willison's lethal-trifecta analysis highlights the combination of private data, untrusted content, and an external communication path. That is a threat model, not a claim that every possible combination is inevitably exploited. [The lethal trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/).

The practical consequence is to design tool authority independently of model compliance. Scope credentials, constrain egress and filesystem access, and require approval where the application's action policy demands it. A smaller context or an extra reviewer model does not provide that boundary. See [Willison's security profile](../experts/15-simon-willison.md) and [the engineering playbook](../guides/51-agent-engineering-playbook.md).

## Corrections to earlier guidance

Code generation is cheaper in many workflows, not literally cost-free. Review, operation, testing, and maintenance still cost time and money. A sandbox is only as strong as its configuration and isolation mechanism. A successful autonomous loop does not justify removing action controls. Omitted from this revision are unsupported productivity multipliers, model-specific role assignments, blanket “mandatory tests” rhetoric, and unverifiable claims about permission defaults.
