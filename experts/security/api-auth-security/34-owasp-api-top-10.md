# OWASP API Security Top 10

> **Category**: api-auth-security · **Stack**: API · **OWASP/CWE**: OWASP API Top 10 (2023), CWE-639, CWE-287, CWE-770, CWE-918, CWE-307, CWE-208 · **Severity**: Critical · **Investing-relevance**: Worker endpoints (POST /api/regenerate, /api/geomonitor/event) and Supabase-backed RLS tables are the exact surfaces these categories target — BOLA, broken auth, and resource consumption are live risks today.

## Profile

### What It Is

The OWASP API Security Top 10 is a dedicated risk list for HTTP APIs (REST, GraphQL, gRPC-over-HTTP, RPC-style JSON), distinct from the general OWASP Top 10 for web apps. APIs expose object identifiers, business logic, and data directly to clients, so the dominant risks are **authorization** failures (the API trusts the caller's claim about *which* object or *which* function they may access) rather than classic injection.

The current edition is **2023**. The ten categories, with their official codes and names:

- **API1:2023 — Broken Object Level Authorization (BOLA)** · CWE-639
- **API2:2023 — Broken Authentication** · CWE-287
- **API3:2023 — Broken Object Property Level Authorization (BOPLA)** — merges 2019's *Excessive Data Exposure* and *Mass Assignment*
- **API4:2023 — Unrestricted Resource Consumption** · CWE-770 (replaces 2019's *Lack of Resources & Rate Limiting*)
- **API5:2023 — Broken Function Level Authorization (BFLA)**
- **API6:2023 — Unrestricted Access to Sensitive Business Flows** (new)
- **API7:2023 — Server Side Request Forgery (SSRF)** · CWE-918 (new to the API list)
- **API8:2023 — Security Misconfiguration**
- **API9:2023 — Improper Inventory Management**
- **API10:2023 — Unsafe Consumption of APIs** (new)

### Why It Matters (impact / blast radius)

APIs are the front door to your data, so a single broken authorization check is often a **full-table data breach**, not a single-record leak. BOLA (API1) is consistently the most common and most damaging API flaw: an attacker iterates an ID and walks the entire dataset. Because APIs are machine-friendly, exploitation is trivially scriptable — there is no UI to slow an attacker down. Blast radius spans confidentiality (mass data exfiltration), integrity (mass assignment to privileged fields), and availability (resource exhaustion / wallet-draining cost attacks on metered cloud and LLM APIs).

For the *investing* stack, the highest-leverage exposures are: the Supabase **service_role** key in the Worker bypasses RLS entirely (so authorization is 100% the Worker's job — a BFLA/BOLA bug there has no database safety net), and the POST endpoints have **no rate limiting** (API4/API6).

### Where It Appears (affected stacks/components)

- **Edge/serverless APIs**: Cloudflare Workers + Hono (`api.stockpickers.app`), Next.js Route Handlers and Server Actions.
- **BaaS data layers**: Supabase PostgREST / RLS — auto-generated CRUD over every table makes BOLA/BOPLA the default failure mode if policies are wrong.
- **Auth layers**: JWT/OAuth verification, bearer-token endpoints, session middleware.
- **Outbound calls**: any code fetching a third-party API or user-supplied URL (SSRF, unsafe consumption).
- **Ungoverned surfaces**: forgotten `/v1` endpoints, debug routes, staging hosts (improper inventory).

### Key References (OWASP/CWE/CVE IDs)

- OWASP API Security Top 10 (2023): https://owasp.org/API-Security/editions/2023/en/0x11-t10/
- CWE-639 Authorization Bypass Through User-Controlled Key (BOLA)
- CWE-287 Improper Authentication
- CWE-770 Allocation of Resources Without Limits or Throttling
- CWE-918 Server-Side Request Forgery
- CWE-307 Improper Restriction of Excessive Authentication Attempts
- CWE-208 Observable Timing Discrepancy

## Attack Surface & Techniques

### Attack Vectors

**API1 — BOLA.** Swap the object ID in a request (`GET /api/scan_runs/123` → `124`), or in a body/JWT claim, and read/modify another tenant's object. Includes UUID enumeration when UUIDs leak in lists or referers.

**API2 — Broken Authentication.** `alg=none` JWTs, RS256↔HS256 algorithm confusion, missing `exp`/`aud`/`iss` validation, no brute-force protection on login or bearer endpoints, credential stuffing, weak password reset, tokens that never expire or are not revocable.

**API3 — BOPLA.** *Excessive data exposure*: the API returns the whole DB row (`password_hash`, internal flags, other users' fields) and the client filters in the UI. *Mass assignment*: the API binds the request body straight onto the model, so a client sends `{"role":"admin","is_public":true}` and gets it.

**API4 — Unrestricted Resource Consumption.** No rate limit, no payload-size cap, no pagination cap, unbounded GraphQL query depth/aliasing, expensive operations (image resize, LLM calls, large exports) callable at will → DoS and runaway cloud bills.

**API5 — BFLA.** A regular user calls an admin-only function (`POST /api/regenerate`, `DELETE /api/users/{id}`) because the route is protected by obscurity, not by an authorization check. Often found by guessing verbs/paths or flipping `GET` to `PUT`/`DELETE`.

**API6 — Unrestricted Access to Sensitive Business Flows.** The *single* request is authorized, but the *flow* is abused at scale: scripted account creation, ticket scalping, inventory hoarding, scraping the entire product/pick catalog. No per-flow anti-automation.

**API7 — SSRF.** The API fetches a URL from user input (webhook target, "import from URL", image proxy). Attacker points it at `http://169.254.169.254/` (cloud metadata), `http://localhost:`internal-admin, or internal hostnames.

**API8 — Security Misconfiguration.** Permissive CORS (`*` with credentials), verbose stack traces, default creds, missing security headers, unpatched components, debug endpoints in prod.

**API9 — Improper Inventory Management.** Old API versions, undocumented "shadow" endpoints, and forgotten staging hosts that skip newer auth controls.

**API10 — Unsafe Consumption of APIs.** Blindly trusting data from a third-party/upstream API: no TLS validation, following redirects to attacker hosts, deserializing untrusted responses, propagating malformed data downstream.

### Real-World Examples / CVEs

JWT verification libraries have shipped concrete, NVD-confirmed authentication bypasses:

- **CVE-2015-9235** — npm `jsonwebtoken` **< 4.2.2**. `verify()` accepted the algorithm declared in the token header by default, enabling RS256↔HS256 confusion. Fixed in **4.2.2**. [GHSA-c7hr-j4mj-j2w6]
- **CVE-2023-48223** — npm `fast-jwt` **< 3.3.2**. A token with a `BEGIN RSA PUBLIC KEY` PEM header could bypass the allowed-algorithms check. Fixed in **3.3.2**. [GHSA-c2ff-88x2-x9pg]
- **CVE-2022-21449 — "Psychic Signatures"** — Oracle **Java 15, 16, 17, 18**. The ECDSA verifier accepted a signature with `r = s = 0`, so *any* signature validated. Forges signed JWTs (ES256/384/512), SAML, and OIDC tokens. Fixed in Oracle's **April 2022 CPU**.

> Note on recency: some 2026 JWT CVEs (e.g. a reported Hono advisory) circulate only on low-authority aggregator blogs and are **not** confirmed against NVD. Do not treat them as ground truth — verify against NVD/GitHub Advisory Database before acting.

### Threat Model (who, what, severity)

| Category | Who | What they get | Severity |
| --- | --- | --- | --- |
| API1 BOLA | Any authenticated user / scripted | Other tenants' records, en masse | Critical |
| API2 Broken Auth | Unauthenticated attacker | Forged identity, account takeover | Critical |
| API3 BOPLA | Authenticated user | Hidden fields read / privilege escalation via mass assign | High |
| API4 Resource | Unauthenticated / authenticated | DoS, runaway cost | High |
| API5 BFLA | Lower-privilege user | Admin actions | Critical |
| API6 Business Flow | Bot operators | Fraud, scraping, scalping | Medium–High |
| API7 SSRF | Authenticated user | Cloud metadata creds, internal pivot | Critical |
| API8 Misconfig | Opportunistic scanner | Footholds, info leak | High |
| API9 Inventory | Targeted attacker | Bypass via old/forgotten endpoints | Medium–High |
| API10 Unsafe Consumption | Compromised upstream | Injected/poisoned data | Medium–High |

## Mitigations

### Primary Defenses

- [ ] **Enforce object-level authz on every request** (API1): check `owner == caller` server-side for each object access; never trust IDs from the body or token alone. Prefer non-guessable IDs but treat that as defense-in-depth, not the control.
- [ ] **Pin a JWT algorithm allowlist** (API2): pass an explicit `algorithms: ['RS256']` to every verify call; reject `alg: none` case-insensitively; validate `iss`, `aud`, `exp`, `nbf`, `iat`, and `kid` against a trusted key set.
- [ ] **Use allowlist DTOs, not the raw model** (API3): explicitly select output fields and explicitly bind input fields. Never spread the request body onto a record.
- [ ] **Rate-limit and cap everything** (API4/API6): per-IP and per-token limits, max body size, mandatory pagination caps, GraphQL depth/complexity limits, timeouts on expensive ops.
- [ ] **Enforce function-level authz centrally** (API5): deny by default; require an explicit role/scope check on every privileged route.
- [ ] **Block SSRF at the fetch layer** (API7): allowlist outbound hosts, resolve DNS and reject private/link-local/loopback ranges (incl. `169.254.169.254`, `::1`, `fc00::/7`), disable redirects to non-allowlisted hosts.
- [ ] **Harden config** (API8): least-privilege CORS allow-list, no stack traces to clients, security headers, patched deps.
- [ ] **Inventory and retire endpoints** (API9): maintain an OpenAPI spec, scan for shadow/old routes, decommission deprecated versions.
- [ ] **Validate everything from upstream APIs** (API10): TLS verification on, schema-validate responses, no blind redirects, treat third-party data as untrusted input.

### Secure Code Patterns

**API1 — BOLA: scope the query to the caller (Supabase / Postgres).**

```sql
-- BAD: trusts the client-supplied id, returns any row
-- (service_role bypasses RLS, so the Worker is the only guard)
select * from scan_runs where id = $1;

-- GOOD: RLS policy ties access to the authenticated user / public flag
create policy "scan_runs read own or public"
on public.scan_runs for select
using (is_public = true or auth.uid() = owner_id);
```

```ts
// BAD (Hono on a Worker, using service_role): no ownership check
app.get('/api/scan_runs/:id', async (c) => {
  const { data } = await supabaseAdmin
    .from('scan_runs').select('*').eq('id', c.req.param('id')).single();
  return c.json(data); // any caller reads any run
});

// GOOD: derive the user from a verified token and scope the query
app.get('/api/scan_runs/:id', async (c) => {
  const user = c.get('user'); // set by verified-JWT middleware
  const { data, error } = await supabaseAdmin
    .from('scan_runs')
    .select('*')
    .eq('id', c.req.param('id'))
    .or(`is_public.eq.true,owner_id.eq.${user.id}`)
    .single();
  if (error || !data) return c.json({ error: 'not_found' }, 404);
  return c.json(data);
});
```

**API2 — Broken Authentication: pin the algorithm and validate claims.**

```ts
import { jwtVerify } from 'jose';

// BAD: trusts the token header's alg → RS256/HS256 confusion, alg=none
const { payload } = await jwtVerify(token, anyKey);

// GOOD: explicit allowlist + required claims
const { payload } = await jwtVerify(token, getKey, {
  algorithms: ['RS256'],            // never trust header alg
  issuer: 'https://issuer.example', // aud/iss pinned
  audience: 'investing-api',
  clockTolerance: 5,
});
if (!payload.exp) throw new Error('missing exp');
```

**API2 — Timing-safe bearer comparison (prevents CWE-208 leak of the secret).**

```ts
// BAD: === short-circuits, leaking length/prefix via timing
if (provided === c.env.FULLSCAN_SECRET) { /* ... */ }

// GOOD: constant-time compare over equal-length buffers
import { timingSafeEqual } from 'node:crypto';
function safeEqual(a: string, b: string) {
  const ab = Buffer.from(a), bb = Buffer.from(b);
  if (ab.length !== bb.length) return false; // hash first if length is secret
  return timingSafeEqual(ab, bb);
}
```

```python
# Python equivalent
import hmac
# BAD:  if token == settings.FULLSCAN_SECRET: ...
# GOOD:
if hmac.compare_digest(token, settings.FULLSCAN_SECRET):
    ...
```

**API3 — BOPLA: explicit input/output shaping (Zod allowlist).**

```ts
// BAD: mass assignment — client can set is_public, owner_id, role
const row = await req.json();
await supabaseAdmin.from('scan_runs').insert(row);

// GOOD: parse against a strict schema; .strict() rejects unknown keys
const Body = z.object({ symbol: z.string(), notes: z.string().max(500) }).strict();
const input = Body.parse(await req.json());
await supabaseAdmin.from('scan_runs')
  .insert({ ...input, owner_id: user.id }); // server sets sensitive fields
```

**API7 — SSRF-safe outbound fetch.**

```ts
// BAD: fetches whatever URL the caller supplies
const res = await fetch(userUrl);

// GOOD: allowlist host + reject private ranges + no redirects
const ALLOWED = new Set(['api.simfin.com', 'finnhub.io']);
const u = new URL(userUrl);
if (u.protocol !== 'https:' || !ALLOWED.has(u.hostname)) {
  throw new Error('blocked host');
}
const res = await fetch(u, { redirect: 'manual' }); // resolve DNS + block 169.254/loopback in prod
```

### Defense in Depth

- **Database-enforced authz** (Supabase RLS) so a Worker bug does not become a breach — but remember the **service_role key bypasses RLS**, so service-role code paths need their own checks.
- **A gateway / middleware** that centralizes auth, rate limiting, and CORS so individual handlers can't forget it.
- **WAF / Cloudflare rules** for crude rate limits and bot mitigation in front of the origin.
- **Least-privilege keys**: separate tokens per endpoint (you already have `FULLSCAN_SECRET` vs `GEOMONITOR_TOKEN`); rotate them.
- **Schema validation at both edges** (Zod inbound, schema-checked outbound) for API3 and API10.

### Detection & Monitoring

- Alert on **sequential / high-cardinality object-ID access** per token (BOLA enumeration signature).
- Alert on **401/403 spikes** and **per-IP request bursts** (brute force, scraping).
- Log **outbound fetch targets** and alert on requests to private/metadata IPs (SSRF).
- Track **per-endpoint cost and latency** to catch resource-consumption abuse before the bill does.
- Run **OpenAPI diff** in CI to catch undocumented endpoints (inventory drift); scan for `alg:none`-accepting libs with `npm audit` / SCA.

## How to Apply

### Decision Checklist

1. **For every endpoint, ask "whose object is this?"** — if the answer involves an ID from the client, you need an ownership check (API1).
2. **For every endpoint, ask "who is allowed to call this verb?"** — deny by default, allow by role/scope (API5).
3. **Does the response contain any field the client shouldn't see, or the body bind any field they shouldn't set?** — shape both (API3).
4. **Can this endpoint be called a million times cheaply?** — add limits and caps (API4/API6).
5. **Does this code fetch a URL or call an upstream API?** — allowlist + validate (API7/API10).
6. **Is the token verification pinned to an algorithm and validating `exp`/`aud`/`iss`?** (API2).
7. **Is this endpoint in the OpenAPI spec, and is the old version gone?** (API9).

### Common Mistakes

1. Relying on **unguessable UUIDs** as the *only* authorization control (they leak; that's still BOLA).
2. Filtering sensitive fields **in the frontend** while the API returns the full row (excessive data exposure).
3. Spreading `req.body` directly into an ORM `create`/`update` (mass assignment).
4. Protecting an admin route by **not linking to it** rather than by checking a role (BFLA via obscurity).
5. Passing a key to `jwt.verify` **without an `algorithms` allowlist**, leaving RS256↔HS256 confusion open.
6. Comparing secrets/tokens with `==`/`===` instead of a timing-safe compare (CWE-208).
7. Shipping **no rate limiting** on POST endpoints (current investing-stack gap on `/api/regenerate` and `/api/geomonitor/event`).
8. Using the Supabase **service_role** key in request paths and assuming RLS still protects you (it doesn't).
9. Building an "import from URL" / webhook feature with no SSRF guard against `169.254.169.254`.

### Integration with Other Topics

- **16-nextjs-middleware-authz** — centralizing function-level authz (API5) and session refresh at the edge.
- **11-security-headers-csp** — CORS allow-list and headers for API8 misconfiguration.
- **28-supabase-rls** — database-enforced object authz (API1/API3) and the service_role bypass caveat.
- **35-oauth-oidc** / **36-jwt-security** — deep dives on API2 token handling and the CVEs above.
- **38-rate-limiting-and-dos** — algorithms (token/leaky bucket, sliding window) for API4/API6.
- **10-ssrf** (and **19-nextjs-route-handlers-ssrf**) — full SSRF allowlist/DNS-rebinding defenses for API7.
- **40-dependency-supply-chain** — SCA to catch vulnerable JWT libs (CVE-2015-9235, CVE-2023-48223).
- **52-securing-vibecoded-checklist** — quick audit pass over AI-generated endpoints for these ten categories.

## Resources

### Essential Reading

- OWASP API Security Top 10 (2023 edition) — full category writeups and example attacks.
- OWASP API Security Project — methodology and version history (2019 → 2023 changes).
- *RFC 9700* — OAuth 2.0 Security Best Current Practice (token-handling guidance behind API2).
- PortSwigger Web Security Academy — JWT and access-control modules.

### Online Resources

- https://owasp.org/API-Security/editions/2023/en/0x11-t10/
- https://cwe.mitre.org/data/definitions/639.html (BOLA) and /287, /770, /918, /307, /208
- https://portswigger.net/web-security/jwt/algorithm-confusion
- https://nvd.nist.gov/vuln/detail/CVE-2022-21449 (Psychic Signatures)
- https://github.com/advisories/GHSA-c7hr-j4mj-j2w6 (CVE-2015-9235, jsonwebtoken)
- https://github.com/advisories/GHSA-c2ff-88x2-x9pg (CVE-2023-48223, fast-jwt)

### Practice Exercises

1. **BOLA hunt**: in the investing API, enumerate `scan_runs` IDs as an unauthenticated client and confirm only `is_public = true` rows return. Add an RLS regression test.
2. **Alg confusion**: take a sample RS256 token, re-sign it HS256 using the public key as the secret, and verify your `jwtVerify` call rejects it because of the `algorithms` allowlist.
3. **Mass assignment**: POST `{"is_public":true,"owner_id":"<someone-else>"}` to a create endpoint and confirm `.strict()` Zod parsing drops the extra fields and the server sets `owner_id` itself.
4. **Resource cap**: add a per-token rate limit and a max-body-size guard to `/api/regenerate`; load-test to confirm 429s fire before cost spikes.
5. **SSRF lab**: build a guarded fetch helper and prove it blocks `http://169.254.169.254/latest/meta-data/` and a redirect to a private host.
