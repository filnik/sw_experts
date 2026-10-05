# Model Context Protocol — Current Contract and Migration Boundaries

**Reviewed:** 2026-10-05. The official `latest` specification resolved to **2026-07-28** during this review. SDK and host support must be checked independently.

## Scope and architecture

MCP standardizes how hosts and their clients access server tools, resources, and prompts. It uses JSON-RPC messages. The current core uses self-contained requests and per-request capability information; it is not an agent scheduler, permission engine, or durable task database. Optional extensions add capabilities that both sides must support. [2026-07-28 specification](https://modelcontextprotocol.io/specification/2026-07-28).

The integration benefit is reuse of a protocol boundary, not literal elimination of all N×M integration work. Hosts still differ in supported versions, extensions, identity, user interfaces, and execution environments.

## Important change from 2025-11-25

| Area | Legacy 2025-11-25 and earlier | Reviewed 2026-07-28 |
|---|---|---|
| Setup | `initialize` and initialized notification | Version/capabilities carried per request |
| Discovery | Initialization response | `server/discover` |
| HTTP session | Optional protocol session header | No protocol-level sessions |
| Additional input | Server-initiated JSON-RPC requests | `input_required` results and client retry |
| Result discriminator | Not required | `resultType` |
| Change subscriptions | GET stream/resource subscriptions | `subscriptions/listen` |
| Broken response stream | Optional event replay | New request; no SSE replay |
| Long-running tasks | Experimental core utility | Optional Tasks extension |

The table summarizes the protocol migration, not automatic behavior of installed clients. [Key changes](https://modelcontextprotocol.io/specification/2026-07-28/changelog).

Every modern request declares its version and client capabilities in `_meta`; HTTP also carries required transport headers. Unsupported versions yield a structured error listing supported versions. Servers implement `server/discover`; clients may use it upfront. Supporting both eras requires explicit compatibility behavior. A legacy-only client cannot simply speak to a modern-only server. [Versioning and compatibility](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning).

The old initialize/roots/sampling examples remain relevant only under their legacy contract. Do not relabel legacy SDK snippets as current by changing a version string.

## Transport semantics matter

The two standard bindings remain **stdio** and **Streamable HTTP**. Stdio carries newline-delimited messages over subprocess streams. HTTP carries requests by POST and replies as JSON or request-scoped SSE. In the reviewed core, servers do not initiate JSON-RPC requests. Metadata in message bodies is authoritative; bindings define any mirrored headers. Cancellation is transport-specific: stdio uses a cancellation notification; HTTP closes the response stream. [Transport overview](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports).

A cancelled connection does not prove a business mutation was rolled back. Application recommendation: reconcile operations using an action identifier before retrying a write. Protocol request IDs are not business idempotency keys. Use explicit server-issued handles when an application needs cross-call state.

For stdio, reserve stdout for protocol messages and route diagnostics elsewhere. For HTTP, implement the exact current binding's authentication, Origin, metadata, and error requirements rather than copying legacy SSE configuration.

## Tools and trust

Tools are discovered with `tools/list` and called with `tools/call`. The current specification permits authorization-dependent tool lists but not connection-state-dependent lists. Schemas describe inputs and optional structured output. Execution errors and protocol errors are distinct. Tool annotations are untrusted unless supplied by a trusted server; a `readOnlyHint` is not a security boundary. [Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools).

The tools section recommends user oversight but does not mandate one particular UI. The specification's consent principles still apply. Hosts must implement meaningful consent and policy; the wire protocol cannot enforce organizational authorization.

Application safeguards:

- Validate tool arguments and object-level permission on the server.
- Treat descriptions, results, resources, and embedded links as potentially untrusted data.
- Scope credentials, filesystem access, and network egress independently of model instructions.
- Recheck discovery changes and tool identity; avoid trusting an unchanged display name.
- Preserve cancellation, timeout, and ambiguous-outcome states in the application.

Legacy roots convey intended workspace scope; they do not create an OS sandbox. A process with broad filesystem permissions can exceed that declaration unless separately constrained. [Legacy roots requirements](https://modelcontextprotocol.io/specification/2025-11-25/client/roots).

## Authorization

The current HTTP authorization specification treats an MCP server as an OAuth resource server. It defines protected-resource discovery, client registration mechanisms, resource indicators, and token audience validation. Dynamic client registration is retained for compatibility but deprecated in favor of newer mechanisms where supported. Tokens must be intended for the server; arbitrary token passthrough is prohibited. Stdio follows a separate credential model. [Authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization).

OAuth consent to connect a server is not permission for every possible business action. Enforce tenant/object authorization and action policy in addition to transport authentication. Keep credentials and sensitive payloads out of routine traces.

## Skills over MCP

An official optional **Skills extension**, `io.modelcontextprotocol/skills`, is published; SEP-2640 is Final. The reviewed page explicitly says SDK and host implementation is still in progress. It defines `skills/list` and `skills/get`, with skill files retrieved through Resources. Optional directory reading is separate. Reading a `SKILL.md` resource alone does not activate it: the host's loading path validates content and applies any required approval. [Skills extension](https://modelcontextprotocol.io/extensions/skills/overview).

The extension transports and discovers content following the Agent Skills format; it does not make scripts safe, grant permissions, or mandate automatic selection. Test actual host coverage rather than assuming every MCP connection supports skills.

## Implementation checklist

1. Pin SDK dependencies and record supported protocol revisions.
2. Test current/current, intended legacy compatibility, and unsupported-version errors.
3. Exercise schema validation, pagination, authorization changes, and discovery refresh.
4. Test `input_required`, declined input, and optional-extension fallback.
5. Simulate broken streams before and after a side effect.
6. Verify cross-tenant isolation and prevention of credential passthrough.
7. Maintain application-level approval, idempotency, and durable task records.

This replaces unpinned Python/TypeScript samples, unsupported adoption counts, and claims that MCP automatically provides isolation or universal interoperability. See [the engineering playbook](../guides/51-agent-engineering-playbook.md).
