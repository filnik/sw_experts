# Rate Limiting & DoS Protection

> **Category**: api-auth-security · **Stack**: API · **OWASP/CWE**: OWASP API4:2023 (Unrestricted Resource Consumption), CWE-770, CWE-307, CWE-799, CWE-208 · **Severity**: High · **Investing-relevance**: `POST /api/regenerate` and `POST /api/geomonitor/event` have no rate limiting; each `/api/regenerate` triggers an expensive full-scan + service_role DB writes, so an attacker (or a leaked bearer token) can drive cost and exhaust resources at will.

## Profile

### What It Is

Rate limiting caps how many requests a client can make in a time window; DoS (Denial of Service) protection is the broader discipline of keeping a service available under abusive or accidental load. The two overlap because most application-layer DoS is just "too many requests" or "one very expensive request."

The 2023 OWASP API Security Top 10 renamed the old "Lack of Resources & Rate Limiting" to **API4:2023 Unrestricted Resource Consumption** to capture the real risk: it is not only request *count* but consumption of CPU, memory, bandwidth, third-party API quota, and money (serverless invocations, LLM tokens, egress). A single unbounded query, an unpaginated list endpoint, or an unauthenticated expensive job all qualify.

Core algorithms:

- **Token bucket** — a bucket holds N tokens, refilled at a steady rate; each request spends a token. Allows controlled **bursts** up to bucket size. The standard choice for public APIs.
- **Leaky bucket** — requests queue and drain at a fixed rate, **smoothing** spikes into a constant outflow. Good for protecting a downstream with a hard throughput ceiling.
- **Fixed window** — count requests per calendar window (e.g. per minute). Simple, but allows a 2x burst at the window boundary.
- **Sliding window log** — store timestamps and count those within the trailing window. Accurate, but memory-heavy.
- **Sliding window counter** — weighted blend of current and previous fixed windows; near-accurate, cheap. The pragmatic default at scale.

### Why It Matters (impact / blast radius)

- **Availability**: one client can starve all others — CPU, DB connections, memory, or a rate-limited upstream (Alpaca, Finnhub, FRED) get consumed and legitimate traffic fails.
- **Cost / "denial of wallet"**: on Cloudflare Workers + Supabase + paid data APIs, unbounded invocations translate directly into a bill. An expensive endpoint with no cap is a financial DoS.
- **Brute force**: without per-account / per-IP throttling, attackers grind passwords, OTPs, password-reset tokens, and bearer secrets (CWE-307, CWE-799).
- **Resource exhaustion via input**: `limit=1000000`, deeply nested JSON, huge request bodies, or regex catastrophic backtracking turn one request into a crash.
- **Business-flow abuse** (API6:2023): unlimited account creation, coupon redemption, or scan runs even when each individual request looks legitimate.

### Where It Appears (affected stacks/components)

- **Authentication endpoints**: login, signup, password reset, MFA, magic links, OAuth token exchange.
- **Expensive / fan-out endpoints**: report generation, search, export, file upload, anything calling paid third-party APIs or running long jobs — e.g. `POST /api/regenerate`.
- **List/collection endpoints**: missing or unbounded `limit`/`offset`, unbounded `?include=` graph expansion (GraphQL especially).
- **Edge & gateway**: Cloudflare (WAF, Rate Limiting Rules, Bot Management), API gateways, reverse proxies.
- **Webhooks / event ingestion**: `POST /api/geomonitor/event` accepting unbounded event volume.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP API4:2023** — Unrestricted Resource Consumption (CWE-770).
- **OWASP API6:2023** — Unrestricted Access to Sensitive Business Flows.
- **CWE-770** — Allocation of Resources Without Limits or Throttling.
- **CWE-307** — Improper Restriction of Excessive Authentication Attempts.
- **CWE-799** — Improper Control of Interaction Frequency.
- **CWE-208** — Observable Timing Discrepancy (timing-safe secret comparison; relevant because the throttled credential check must also be constant-time).

## Attack Surface & Techniques

### Attack Vectors

- **Volumetric flooding**: many requests/sec from one or distributed sources to overwhelm compute or connection pools.
- **Credential stuffing / brute force**: high-rate guessing against login or against a static bearer token (FULLSCAN_SECRET, GEOMONITOR_TOKEN).
- **Expensive-endpoint amplification**: a single cheap-to-send request that triggers a costly server action (full scan, large export, LLM call). The best DoS-per-byte for an attacker.
- **Pagination / query abuse**: `limit=10_000_000`, `offset` walking, unbounded sorts, or N+1 expansions that explode DB load.
- **Payload bombs**: oversized bodies, deeply nested JSON, decompression bombs, ReDoS-prone regexes.
- **Rate-limit bypass**: rotating IPs, spoofed `X-Forwarded-For`, distributing keys across the keyspace of a per-key limiter, or hitting a path the limiter does not cover.
- **Header trust failure**: limiting by a client-controlled header (raw `X-Forwarded-For`) lets the attacker reset their own counter.

### Real-World Examples / CVEs

- **CWE-307 in the wild**: countless account-takeover incidents stem from login endpoints without lockout/throttle. The class, not a single CVE, is the lesson — pair throttling with timing-safe credential comparison.
- **CVE-2022-21449 ("Psychic Signatures")** — Java 15–18 accepted ECDSA signatures with `r=0, s=0`, allowing forged JWT/SAML/OIDC tokens. Fixed in Oracle's April 2022 CPU. Relevant here because forged tokens bypass per-identity rate limits entirely; never rely on rate limiting to compensate for a broken auth primitive.
- **CVE-2015-9235** — npm `jsonwebtoken` < **4.2.2** trusted the header `alg`, enabling algorithm-confusion forgery (`[GHSA-c7hr-j4mj-j2w6]`). **CVE-2023-48223** — npm `fast-jwt` < **3.3.2** accepted a crafted `BEGIN RSA PUBLIC KEY` PEM to bypass verification (`[GHSA-c2ff-88x2-x9pg]`). Both let attackers mint valid-looking tokens that defeat identity-keyed throttling.
- *Note*: blog-reported 2026 JWT CVEs (e.g. a "Hono CVE-2026-22817") appear only on low-authority aggregators and are **not** confirmed against NVD — do not treat them as ground truth.

### Threat Model (who, what, severity)

- **Who**: unauthenticated internet scanners and bots; credential-stuffing operators; a competitor or griefer; an insider or anyone with a leaked bearer token.
- **What**: exhaust compute/DB/connections, run up cost, brute-force secrets, abuse business flows.
- **Severity**: **High**. For an expensive, internet-reachable endpoint guarded only by a single static secret (the investing `/api/regenerate` shape), it trends **Critical** the moment that secret leaks — there is no second control to slow the attacker down.

## Mitigations

### Primary Defenses

- [ ] Apply a rate limit to **every** mutating and expensive endpoint, especially `/api/regenerate` and `/api/geomonitor/event` — default-deny posture, not opt-in.
- [ ] Use **token bucket** (or sliding-window counter) for public traffic; pick a sensible per-identity and per-IP limit, with a small burst allowance.
- [ ] Throttle **auth attempts** per account and per IP (CWE-307): exponential backoff and/or temporary lockout; alert on spikes.
- [ ] Enforce **strict input bounds**: max `limit` (e.g. cap at 100), mandatory pagination, max request body size, max JSON depth, request timeout.
- [ ] Add an **edge layer**: Cloudflare Rate Limiting Rules + WAF managed rules + Bot Management in front of the origin so abuse is dropped before it reaches the Worker.
- [ ] Return **HTTP 429** with a `Retry-After` header; never silently drop (clients then hammer harder).
- [ ] Use **timing-safe comparison** for the bearer token so the throttle and the secret check together resist both brute force and timing leaks (CWE-208).
- [ ] Cap **concurrency / cost**, not just rate: limit in-flight expensive jobs and per-tenant third-party API spend.
- [ ] Add **CAPTCHA / proof-of-work** (Cloudflare Turnstile) on signup, login-after-failures, and other abusable unauthenticated flows.

### Secure Code Patterns

**Edge rate limiting on Cloudflare Workers + Hono.** The investing `/api/regenerate` currently has no limiter; gate it before the expensive work runs.

```ts
// BAD — Hono route on Cloudflare Workers: bearer check, then unbounded expensive work.
// Anyone who can reach it (or who leaks FULLSCAN_SECRET) can fire it as fast as they like.
app.post("/api/regenerate", async (c) => {
  const auth = c.req.header("authorization") ?? "";
  if (auth !== `Bearer ${c.env.FULLSCAN_SECRET}`) {  // also not timing-safe
    return c.json({ error: "unauthorized" }, 401);
  }
  await runFullScan(c.env); // minutes of CPU + many service_role DB writes + paid API calls
  return c.json({ ok: true });
});
```

```ts
// GOOD — timing-safe auth + identity-keyed rate limit + concurrency guard before any work.
import { timingSafeEqual } from "node:crypto";

function safeEqual(a: string, b: string): boolean {
  const ab = new TextEncoder().encode(a);
  const bb = new TextEncoder().encode(b);
  if (ab.length !== bb.length) return false; // length leak is acceptable here
  return timingSafeEqual(ab, bb);
}

app.post("/api/regenerate", async (c) => {
  const auth = c.req.header("authorization") ?? "";
  const expected = `Bearer ${c.env.FULLSCAN_SECRET}`;
  if (!safeEqual(auth, expected)) return c.json({ error: "unauthorized" }, 401);

  // Cloudflare Rate Limiting binding (configured in wrangler.toml).
  // Key by a stable identity, NOT raw client-controlled headers.
  const ip = c.req.header("cf-connecting-ip") ?? "unknown"; // set by Cloudflare, trustworthy
  const { success } = await c.env.REGEN_LIMITER.limit({ key: ip });
  if (!success) {
    c.header("Retry-After", "60");
    return c.json({ error: "rate_limited" }, 429);
  }

  // Single-flight: refuse overlapping expensive runs (cost/concurrency cap).
  const running = await c.env.KV.get("regen:running");
  if (running) return c.json({ error: "already_running" }, 409);
  await c.env.KV.put("regen:running", "1", { expirationTtl: 900 });
  try {
    await runFullScan(c.env);
  } finally {
    await c.env.KV.delete("regen:running");
  }
  return c.json({ ok: true });
});
```

```toml
# wrangler.toml — Cloudflare Workers native rate limiting binding
# (fixed-window per period; `period` must be 10 or 60 seconds only).
[[unsafe.bindings]]
name = "REGEN_LIMITER"
type = "ratelimit"
namespace_id = "1001"
simple = { limit = 5, period = 60 }   # 5 requests per 60s window, per key
```

**Bounded pagination (CWE-770).** Never trust a client-supplied page size.

```ts
// BAD — Next.js Route Handler honors any limit the client asks for.
const limit = Number(req.nextUrl.searchParams.get("limit") ?? 50); // limit=1000000 → table scan
const rows = await db.from("picks").select("*").limit(limit);
```

```ts
// GOOD — validate and clamp with Zod; cap the maximum.
import { z } from "zod";
const Query = z.object({
  limit: z.coerce.number().int().min(1).max(100).default(50),
  cursor: z.string().uuid().optional(),
});
const { limit, cursor } = Query.parse(Object.fromEntries(req.nextUrl.searchParams));
let q = db.from("picks").select("*").order("id", { ascending: true }).limit(limit);
if (cursor) q = q.gt("id", cursor); // keyset pagination, not unbounded offset
const rows = await q;
```

**Brute-force throttle in Python (per account + per IP).**

```python
# BAD — unlimited verification attempts; classic CWE-307.
def verify_otp(user_id: str, code: str) -> bool:
    return code == lookup_expected_otp(user_id)  # also non-constant-time compare
```

```python
# GOOD — fixed cap + backoff, with constant-time comparison.
import hmac, time

MAX_ATTEMPTS, WINDOW_S = 5, 300

def verify_otp(store, user_id: str, ip: str, code: str) -> bool:
    key = f"otp:{user_id}:{ip}"
    attempts = store.incr(key)
    if attempts == 1:
        store.expire(key, WINDOW_S)
    if attempts > MAX_ATTEMPTS:
        time.sleep(min(2 ** (attempts - MAX_ATTEMPTS), 8))  # backoff
        raise TooManyAttempts(retry_after=WINDOW_S)
    expected = lookup_expected_otp(user_id)
    return hmac.compare_digest(code.encode(), expected.encode())  # CWE-208 safe
```

### Defense in Depth

1. **Edge** — Cloudflare WAF managed rulesets, Rate Limiting Rules (by IP/ASN/path/header), Bot Management, and Turnstile drop the bulk of abuse before it bills you a Worker invocation.
2. **Gateway / app** — per-identity token bucket in the Worker, body-size and timeout limits.
3. **Domain logic** — single-flight locks, per-tenant cost budgets for third-party APIs, idempotency keys so retries are free.
4. **Data layer** — DB statement timeouts, connection-pool caps, query cost limits; Supabase RLS still enforced so a flood cannot also exfiltrate.
5. **Infra** — autoscaling with hard ceilings (so scale-to-cost has a roof), circuit breakers to shed load gracefully.

### Detection & Monitoring

- Alert on **429 rate**, sudden traffic spikes, and per-key request distribution skew.
- Track **auth-failure rate** per endpoint/account/IP; page on credential-stuffing patterns.
- Watch **p99 latency**, DB connection saturation, Worker CPU time, and **third-party API quota** burn.
- Monitor **cost** as a signal: a billing anomaly is often the first sign of denial-of-wallet.
- Log limiter decisions (allowed/blocked, key, remaining) for forensics and tuning — without logging the secret itself.

## How to Apply

### Decision Checklist

- Is the endpoint **mutating or expensive**? → It must have a rate limit and (if costly) a concurrency cap.
- Is it an **auth/credential** endpoint? → Per-account and per-IP throttle with backoff, plus constant-time compare.
- Does it return a **list**? → Mandatory pagination with a hard `max` limit; prefer keyset over offset.
- Bursty or smooth traffic? → **Token bucket** for bursts, **leaky bucket** to protect a fixed-rate downstream.
- Distributed across edge nodes? → Use a **shared store** (Cloudflare Rate Limiting binding, Durable Object, or Redis), not per-instance in-memory counters.
- What identity do you key on? → A **trustworthy** value (`cf-connecting-ip`, authenticated user id), never raw `X-Forwarded-For`.
- Unauthenticated and abusable? → Add **Turnstile/CAPTCHA** or proof-of-work.

### Common Mistakes

1. **No limit on the expensive endpoint** — the investing `/api/regenerate` / `/api/geomonitor/event` shape: one bearer token and unbounded cost behind it.
2. **In-memory counters on serverless/edge** — every Worker isolate has its own map, so the effective limit is N× your number, or zero across cold starts. Use a shared store.
3. **Rate limiting by a spoofable header** — keying on raw `X-Forwarded-For` lets the attacker reset their own bucket.
4. **Fixed window at the boundary** — allows ~2x burst at each window edge; use sliding-window if precision matters.
5. **Throttling requests but not cost** — 10 req/min is still fatal if each request is a multi-minute scan or a large LLM call. Cap concurrency and spend too.
6. **Forgetting pagination bounds** — limiting request *rate* while allowing `limit=10_000_000` per request.
7. **429 without `Retry-After`** — clients retry immediately and amplify the problem.
8. **Treating rate limiting as a substitute for auth** — it slows attackers, it does not authenticate them; a forged token (see CVE-2022-21449) bypasses identity-keyed limits entirely.

### Integration with Other Topics

- **34-owasp-api-top-10** and **35-oauth-oidc** — rate limiting protects auth flows but never replaces correct authz/authn.
- **36-jwt-security** — algorithm-confusion/forgery defeats identity-keyed limits; pin an `algorithms` allowlist.
- **16-nextjs-middleware-authz** — apply edge throttling and identity checks in `web/middleware.ts` before route handlers.
- **11-security-headers-csp** — complementary edge hardening alongside WAF rules.
- **28-supabase-rls** — RLS is the backstop so a flood cannot also exfiltrate data; service_role writes (used by `/api/regenerate`) bypass RLS, raising the stakes on throttling that endpoint.
- **43-cloudflare-workers-pages-security** — WAF, Rate Limiting Rules, Bot Management, Turnstile configuration.
- **53-sast-dast-tools** and **55-logging-monitoring-detection** — load/abuse tests and 429/cost alerting.
- **52-securing-vibecoded-checklist** — "every mutating endpoint is rate-limited" belongs on the ship checklist.

## Resources

### Essential Reading

- OWASP API Security Top 10 (2023) — API4:2023 Unrestricted Resource Consumption: https://owasp.org/API-Security/editions/2023/en/0x11-t10/
- CWE-770 — Allocation of Resources Without Limits or Throttling: https://cwe.mitre.org/data/definitions/770.html
- CWE-307 — Improper Restriction of Excessive Authentication Attempts: https://cwe.mitre.org/data/definitions/307.html
- OWASP Cheat Sheet — Denial of Service / Authentication (lockout, throttling guidance).

### Online Resources

- Cloudflare docs — Rate Limiting Rules, Workers Rate Limiting binding, WAF, Bot Management, Turnstile: https://developers.cloudflare.com/
- NVD — CVE-2022-21449 (Psychic Signatures): https://nvd.nist.gov/vuln/detail/CVE-2022-21449
- GitHub Advisory — CVE-2023-48223 (fast-jwt): https://github.com/advisories/GHSA-c2ff-88x2-x9pg
- GitHub Advisory — CVE-2015-9235 (jsonwebtoken): https://github.com/advisories/GHSA-c7hr-j4mj-j2w6

### Practice Exercises

1. Add the Cloudflare Workers Rate Limiting binding to `/api/regenerate` (5 req/60s per `cf-connecting-ip`) plus a KV single-flight lock; confirm overlapping calls return 409 and floods return 429 with `Retry-After`.
2. Implement a token-bucket limiter backed by a Durable Object and prove it holds across multiple edge isolates (a per-isolate in-memory version will not).
3. Add Zod-clamped keyset pagination (`max=100`) to a list endpoint and confirm `limit=1000000` is rejected, not honored.
4. Build a login throttle with exponential backoff and `hmac.compare_digest`; verify it blocks credential stuffing without leaking timing.
5. Configure Cloudflare Turnstile on an unauthenticated signup flow and a WAF Rate Limiting Rule on the path; observe blocked traffic in the dashboard.
