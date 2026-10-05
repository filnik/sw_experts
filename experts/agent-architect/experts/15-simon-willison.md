# Simon Willison — Prompt Injection, Trust Boundaries, and Engineering Practice

**Reviewed:** 2026-10-05. This profile focuses on source-backed technical contributions rather than changing employment, board, or popularity claims.

## Prompt injection as a trust-boundary problem

Willison's September 12, 2022 article introduced the term prompt injection in the GPT-3 application context. Its enduring architectural issue is that attacker-controlled text can influence a model that is also processing an application's instructions. Historical demonstrations are not measurements of every current model. [Prompt injection attacks against GPT-3](https://simonwillison.net/2022/Sep/12/prompt-injection/).

Modern systems can represent roles and provenance and train models to prioritize instructions. That reduces some risks but does not make source handling a deterministic security boundary. Avoid the earlier absolute claim that origin is literally invisible or that models can never distinguish instruction priority.

For an application, ask which decisions untrusted data can affect and which consequential capabilities those decisions reach. Prompt injection and jailbreaking overlap in techniques but need different threat models: an attacker redirecting an authorized assistant through a document is not merely asking a model to violate its content policy.

## The lethal trifecta

Willison identifies three interacting capabilities: access to private data, exposure to untrusted content, and a channel that can send information outside the trusted environment. Examples include an assistant that reads hostile email while holding private-data access and outbound messaging tools. He argues against relying on probabilistic filters as the sole protection. [The lethal trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/).

Treat this as a practical threat-modeling heuristic. It is not a mathematical impossibility theorem for all secured systems, nor a guarantee of compromise on every run.

## Dual LLM pattern: useful boundary, limited claim

Willison's 2023 proposal separates a privileged model from a quarantined model that reads untrusted material. Opaque references allow useful processing without exposing raw attacker-controlled text to the privileged path. The proposal is exploratory architecture, not a universally proven defense or turnkey library. [Dual LLM pattern](https://simonwillison.net/2023/Apr/25/dual-llm-pattern/).

The boundary fails if an arbitrary natural-language summary from the quarantined model is fed back as trusted instruction. A syntactically valid string or JSON object can still carry malicious intent. Typed outputs only help when downstream semantics and permitted effects are constrained.

## Implementation recommendations

These are the knowledge base's design recommendations:

| Boundary | Enforce outside the model | Test |
|---|---|---|
| Private-data reads | Identity and tenant/object scope | Cross-tenant request is denied |
| Network egress | Destination and payload policy | Sensitive values cannot reach an attacker endpoint |
| Filesystem | Restricted mounts, path validation, process isolation | Traversal and unauthorized writes fail |
| Business actions | Authorization and bounded parameters | Untrusted text cannot broaden authority |
| Approval | Action/payload binding and expiry | Changed payload does not reuse stale approval |
| Memory and skills | Source provenance and review before promotion | Retrieved instructions do not become trusted policy |

Read-only access alone does not prevent exfiltration if the agent can transmit what it reads elsewhere. Hiding tools from a prompt is not equivalent to revoking their credentials. A separate context is not a sandbox.

Use model-based detection as another signal, not the only enforcement mechanism. Audit both attempted and executed actions: a blocked attempt reveals a behavior failure even when the boundary worked.

## Skills and tool ecosystems

A skill can contain instructions, scripts, or references. Evaluate where it came from and what it can execute before trusting it. Installing or reading one must not silently expand authorization. Tool descriptions and outputs are data from a provider; signing or authenticating the provider does not establish that every returned document is trusted.

MCP provides interoperability, not a universal containment mechanism. See [the MCP guide](../patterns/38-mcp-specification.md) for protocol-version and optional-extension boundaries.

## Engineering practice

Willison's current guide connects agent use with tests, manual verification, code review, walkthroughs, and interactive explanations. These help retain human understanding of generated systems. They are complementary to runtime security, not substitutes. [Agentic Engineering Patterns](https://simonwillison.net/guides/agentic-engineering-patterns/).

See [the practical patterns guide](../patterns/39-willison-agentic-patterns.md). Match verification effort to the change; avoid turning every task into an unnecessary approval or testing ritual. Local Git and deployment policies remain authoritative.

## What to measure

Track unauthorized-action attempts, blocked and executed violations, leakage across trust boundaries, false-positive approval requests, and task success under restrictions. Include malicious documents, tool descriptions, worker summaries, and memory entries in testing. Re-run these cases after changes to model, prompt, tool inventory, skill, or harness.

Removed from this review: unstable biography and star counts, universal claims about product permissions, unpinned CLI/model examples, and assertions that a dual-model design or generic container automatically guarantees security.
