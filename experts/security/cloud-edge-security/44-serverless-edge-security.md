# Serverless & Edge Runtime Security

> **Category**: cloud-edge-security · **Stack**: Cloud · **OWASP/CWE**: OWASP A10:2021 SSRF (consolidated into A01:2025 Broken Access Control), A05:2021 Security Misconfiguration, A01:2021 Broken Access Control · CWE-918 (SSRF), CWE-269 (Improper Privilege Management), CWE-668 (Exposure to Wrong Sphere) · **Severity**: High · **Investing-relevance**: The Next.js 15 frontend runs on Cloudflare Pages (edge) and the Hono API on Cloudflare Workers (`api.stockpickers.app`); both hold high-value bearer tokens and a Supabase service-role key in bindings, with no egress controls and no rate limiting on POST endpoints.

## Profile

### What It Is

Serverless and edge runtimes (Cloudflare Workers/Pages, Lambda, Vercel/Next.js Edge functions, Deno Deploy) trade a persistent server for short-lived, stateless invocations that run close to the user. Cloudflare Workers run on **workerd**, executing your code inside a **V8 isolate** — software-based memory isolation, not a container or VM. This model changes the security posture in ways that bite teams who carry server-era assumptions:

- **Statelessness.** No durable in-process memory between requests. State lives in bindings (KV, D1, R2, Durable Objects) or external services. "Cache the token in a module global" is fragile and can leak across tenants on a reused isolate.
- **No filesystem, no native addons, no `process.exit()`.** The runtime is intentionally minimal. There is no `/etc/passwd` to read, no local socket, no shelling out — which removes whole bug classes but breaks libraries that assume Node.
- **Cold-start secret loading.** Secrets arrive as **bindings on the `env` argument**, not process-level env. Loading, caching, and *not logging* them correctly across cold and warm starts is the crux of edge secret hygiene.
- **Outbound `fetch` is the new attack surface.** An edge function is often a thin proxy. If user input reaches an outbound URL, you have **SSRF** (CWE-918) — and at the edge there is frequently *no egress firewall* to catch it.
- **Function permissions.** Each function's blast radius equals the union of its bindings and IAM grants. Over-broad permissions (a read endpoint holding the service-role key) turn a small bug into a full compromise.

### Why It Matters (impact / blast radius)

- A **service-role / admin key** bound to an edge function bypasses every database access control (Supabase RLS) — SSRF or code injection in that function reads and writes all tenant data.
- **SSRF from a serverless function** is uniquely dangerous in classic clouds because the function can reach the **cloud metadata endpoint** (`169.254.169.254`) and steal short-lived IAM credentials. On Cloudflare Workers there is no such metadata endpoint, but SSRF still pivots to internal services, other Workers via service bindings, and unauthenticated origins behind your firewall.
- **No native rollback.** Cloudflare Workers secret/binding updates require a redeploy; there is no built-in versioning of secrets. A leaked secret means rotate-and-redeploy, and any isolate still warm may hold the old value briefly.
- **Cost and availability.** Statelessness plus no rate limiting means an attacker can fan out invocations; CPU is billed (Paid default 30 s, raisable to 5 min / 300,000 ms). Unbounded outbound `fetch` loops or recursion can rack up cost and exhaust subrequest budgets.

### Where It Appears (affected stacks/components)

- **Cloudflare Workers / Pages Functions** (workerd, V8 isolates) — the investing stack's API and frontend.
- **Next.js Edge Runtime** (middleware, route handlers with `export const runtime = 'edge'`) — a restricted subset of Node running on V8.
- **AWS Lambda / Lambda@Edge, Vercel Functions, Deno Deploy, Fastly Compute** — same statelessness and least-privilege concerns; Lambda adds the metadata-endpoint SSRF risk.
- **Image/proxy endpoints** — Next.js `/_next/image`, avatar/OG-image fetchers, webhook relays, "fetch this URL for me" features.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP A10:2021 — SSRF** (in the published **OWASP Top 10:2025**, SSRF is consolidated into **A01 Broken Access Control**).
- **OWASP A05:2021 — Security Misconfiguration** (over-broad bindings/permissions, debug exposure).
- **OWASP A01:2021 — Broken Access Control** (a function acting with more authority than the caller).
- **CWE-918** — Server-Side Request Forgery.
- **CWE-269** — Improper Privilege Management; **CWE-250** — Execution with Unnecessary Privileges.
- **CWE-668** — Exposure of Resource to Wrong Sphere (secrets/state leaking across isolates or to logs).
- **CVE-2025-6087** (CVSS 7.8) — SSRF via `/_next/image` in `@opennextjs/cloudflare` (fixed in 1.3.0) and `create-cloudflare` / c3 (fixed in 2.49.3).

## Attack Surface & Techniques

### Attack Vectors

1. **SSRF via user-controlled fetch target.** A function takes a URL (or a hostname, path, or "source") from the request and passes it to `fetch()`. The attacker points it at internal services, other Workers, localhost origins behind the edge, or (on Lambda/EC2) `http://169.254.169.254/latest/meta-data/iam/security-credentials/` to steal IAM creds.
2. **Image-proxy SSRF.** Next.js `/_next/image?url=...` and similar resizers fetch arbitrary URLs server-side. CVE-2025-6087 is exactly this in the Cloudflare adapter. Open redirects on allowed hosts can chain past naive allowlists.
3. **Over-privileged function.** A read-only `GET` endpoint is bound to the Supabase **service-role** key "because it was easy." Any read-path bug now writes/deletes all data. Same anti-pattern: one Worker holding every secret instead of per-function scoping.
4. **Secret leakage via logs.** `console.log(env)` or `console.log(request.headers)` ships bindings and bearer tokens to your log pipeline (Logpush/Sentry/Datadog). At the edge, logs are easy to enable and easy to over-share.
5. **Cross-isolate state bleed.** Caching a per-user value in a module-level global. The isolate is reused for the next request — possibly a different user — leaking the cached value (CWE-668).
6. **Missing egress control.** With no outbound allowlist, a compromised dependency or SSRF can exfiltrate data to any host. Edge runtimes rarely have a default egress firewall.
7. **Resource / cost abuse.** No rate limiting on POST endpoints (the investing API's `/api/regenerate`, `/api/geomonitor/event`) lets an attacker brute-force bearer tokens or trigger expensive fan-out work. CPU is metered; recursion and subrequest loops amplify it.
8. **Plaintext env vars vs. secrets.** On Workers, **env vars are plaintext** (text/JSON, not encrypted) and **secrets are encrypted, write-only** bindings. Putting a credential in a plaintext var exposes it in the dashboard, `wrangler` config, and CI.

### Real-World Examples / CVEs

- **CVE-2025-6087** (CVSS 7.8, HIGH) — SSRF through the `/_next/image` endpoint in `@opennextjs/cloudflare` versions **< 1.3.0** and in `create-cloudflare` (c3) **< 2.49.3**. The image-optimization route fetched attacker-supplied URLs without sufficient host validation. **Fixed in 1.3.0 / 2.49.3** — upgrade and pin.
- **Wrangler dev-server advisories (2023)** — **GHSA-cfph-4qqh-w828** and **GHSA-8c93-4hch-xgxp**: arbitrary file read / path traversal in the local dev server. Dev-time, but a reminder that the local toolchain is part of the attack surface.
- **Miniflare SSRF (2023)** — **GHSA-fwvg-2739-22v7 / CVE-2023-7078** (published Dec 2023, fixed in `miniflare@3.20231030.2`): SSRF in the Miniflare local simulator. Again dev/CI-scoped, but CI runners often sit in privileged networks.
- **Classic-cloud pattern (Capital One, 2019)** — SSRF against EC2 metadata exfiltrated IAM credentials and ~100M records. The mechanism (function-reachable metadata endpoint) applies to Lambda; Cloudflare Workers lack this specific endpoint, but the *user-input-to-fetch* pattern is identical.

### Threat Model (who, what, severity)

- **Who:** unauthenticated internet attackers hitting public endpoints; authenticated users probing for SSRF/privilege gaps; a malicious or compromised npm dependency running inside your isolate; an insider with dashboard/`wrangler` access.
- **What they want:** the service-role key and other bindings, internal/origin access via SSRF, tenant data, free compute, and a foothold to pivot across Workers via service bindings.
- **Severity:** **High to Critical.** A single over-privileged function plus one SSRF or injection bug equals full database compromise. SSRF alone is High; combined with an admin binding it is Critical. The absence of egress control and rate limiting raises both likelihood and blast radius.

## Mitigations

### Primary Defenses

- [ ] **Least-privilege bindings per function.** Bind only the secrets and resources a given Worker actually needs. Never bind the Supabase **service-role** key to a read-only or public endpoint.
- [ ] **Store credentials as encrypted secrets, not plaintext env vars.** Use `wrangler secret put`, the dashboard secrets UI, or Secrets Store. Reserve plaintext text/JSON vars for non-sensitive config.
- [ ] **Validate every outbound fetch target against a strict allowlist** of scheme + exact host (not `endsWith`/substring). Block private/loopback/link-local ranges and `169.254.169.254`. Disable or constrain redirects.
- [ ] **Never log `env`, full headers, or request bodies.** Redact `Authorization` and any binding before logging.
- [ ] **Add rate limiting** to POST endpoints (Cloudflare Rate Limiting rules in the `http_ratelimit` phase, or a KV/Durable Object counter) to stop token brute-force and cost abuse.
- [ ] **Keep secrets out of module-global caches keyed by user.** Treat the isolate as shared; never cache per-tenant data in a global.
- [ ] **Pin and patch edge adapters.** `@opennextjs/cloudflare >= 1.3.0`, `create-cloudflare >= 2.49.3`; keep `wrangler`/`miniflare` current.
- [ ] **Use timing-safe comparison for bearer/secret checks** (the investing API already does this in `src/services/auth.ts`; see 37-api-keys-and-tokens).
- [ ] **Define egress allowlists** where the platform supports them; otherwise enforce them in code on every `fetch`.

### Secure Code Patterns

**SSRF-safe outbound fetch (TypeScript / Workers / Hono):**

```ts
// BAD — user controls the fetch target; classic SSRF (CWE-918)
app.get("/proxy", async (c) => {
  const url = c.req.query("url")!;        // attacker-controlled
  const res = await fetch(url);            // hits internal hosts, other Workers, metadata
  return new Response(await res.text());
});
```

```ts
// GOOD — strict scheme + exact-host allowlist, block private ranges, no redirects
const ALLOWED_HOSTS = new Set(["api.simfin.com", "finnhub.io"]);

function isPrivateHost(host: string): boolean {
  // block loopback, link-local (metadata), and RFC1918 literals
  return /^(127\.|10\.|192\.168\.|169\.254\.|0\.0\.0\.0|localhost$)/i.test(host) ||
    /^172\.(1[6-9]|2\d|3[01])\./.test(host) || host === "[::1]";
}

app.get("/proxy", async (c) => {
  let target: URL;
  try { target = new URL(c.req.query("url") ?? ""); }
  catch { return c.json({ error: "invalid url" }, 400); }

  if (target.protocol !== "https:") return c.json({ error: "https only" }, 400);
  if (!ALLOWED_HOSTS.has(target.hostname)) return c.json({ error: "host not allowed" }, 403);
  if (isPrivateHost(target.hostname)) return c.json({ error: "blocked" }, 403);

  const res = await fetch(target.toString(), { redirect: "error" }); // no redirect-based bypass
  return new Response(res.body, { status: res.status });
});
```

**Cold-start secret loading without leaking (Workers `env` binding):**

```ts
// BAD — plaintext env var for a credential, and it gets logged on every cold start
export default {
  async fetch(req: Request, env: { SERVICE_ROLE_KEY: string }) {
    console.log("env:", env);                 // ships the secret to your logs (CWE-532)
    return new Response("ok");
  },
};
```

```ts
// GOOD — secret comes from an encrypted binding; never logged; created via `wrangler secret put`
//   wrangler secret put SUPABASE_SERVICE_ROLE_KEY   (encrypted, write-only)
export default {
  async fetch(req: Request, env: { SUPABASE_SERVICE_ROLE_KEY: string }) {
    // Use the secret directly from env on each invocation; do NOT cache per-user state in globals.
    const supabase = createClient(env.SUPABASE_URL, env.SUPABASE_SERVICE_ROLE_KEY);
    // ... no console.log(env), no logging of Authorization headers ...
    return new Response("ok");
  },
};
```

**Least-privilege split (Hono routing):**

```ts
// BAD — one Worker, all secrets, public + admin routes share the service-role key
const app = new Hono<{ Bindings: { SUPABASE_SERVICE_ROLE_KEY: string } }>();
app.get("/api/public/scans", handler);   // read path now holds an all-powerful key
app.post("/api/regenerate", handler);
```

```ts
// GOOD — public reads use the anon key + RLS; only the privileged write path sees service-role.
// Bind SERVICE_ROLE_KEY only to the Worker/route that needs it; gate it behind a verified bearer.
app.get("/api/public/scans", async (c) => {
  const sb = createClient(c.env.SUPABASE_URL, c.env.SUPABASE_ANON_KEY); // RLS enforced
  return c.json(await readPublicScans(sb));
});

app.post("/api/regenerate", requireBearer("FULLSCAN_SECRET"), async (c) => {
  const sb = createClient(c.env.SUPABASE_URL, c.env.SUPABASE_SERVICE_ROLE_KEY); // bypasses RLS
  return c.json(await regenerate(sb, c));
});
```

### Defense in Depth

- **Network egress allowlist.** Where the platform supports outbound restrictions (e.g., VPC egress on Lambda, proxy bindings), pin allowed destinations. On Workers, enforce in code and consider routing third-party calls through a single audited helper.
- **Per-function IAM / scoped tokens.** On AWS, one execution role per function, no `*` resources. On Supabase, prefer scoped tokens and RLS over service-role wherever a write doesn't truly need to bypass policy.
- **Block the metadata endpoint** explicitly in any allowlist (`169.254.169.254`, `[fd00:ec2::254]`) for Lambda/EC2-adjacent code; enable IMDSv2 on AWS.
- **Subrequest and CPU caps.** Keep CPU limits modest; cap fan-out; add timeouts to every `fetch`.
- **WAF in front.** Cloudflare WAF Managed Rules + OWASP Core Ruleset and Rate Limiting sit ahead of the Worker — defense in depth, not a substitute for in-function validation (see 45-cloudflare-waf-ddos).

### Detection & Monitoring

- **Alert on outbound to private/metadata ranges** and on `fetch` to non-allowlisted hosts (log the denied host, not the secret).
- **Log secret-access shape, not values.** Track which function used which binding; never emit the binding value.
- **Watch invocation spikes and CPU-time outliers** per endpoint — a signal of brute-force or SSRF scanning.
- **Dependency scanning in CI** (Dependabot/`npm audit`) for `@opennextjs/cloudflare`, `wrangler`, `miniflare`, adapters — exactly the packages with the CVEs above.
- **Logpush with redaction** for Workers; scrub `Authorization` and bindings at the source.

## How to Apply

### Decision Checklist

- Does this function take any URL/host/path from the request and put it into `fetch()`? → SSRF-harden it (allowlist, block private ranges, `redirect: "error"`).
- Does this function *need* the service-role/admin key, or can it use anon + RLS? → Use the least powerful credential.
- Is every credential an **encrypted secret**, or did one slip into a plaintext env var?
- Is anything logging `env`, headers, or bodies? → Redact.
- Are POST/expensive endpoints rate-limited?
- Are edge adapters pinned to patched versions (`@opennextjs/cloudflare >= 1.3.0`, c3 `>= 2.49.3`)?
- Is any per-user data cached in a module global? → Move it to a request-scoped variable or a proper store.

### Common Mistakes

1. **Putting credentials in plaintext env vars** instead of encrypted secrets — they then surface in the dashboard, `wrangler.toml`/`wrangler.jsonc`, and CI logs.
2. **`console.log(env)` / logging full headers** during debugging and forgetting to remove it — the fastest way to leak a service-role key.
3. **Binding the service-role key to read-only or public endpoints**, collapsing the gap between a read bug and total data loss.
4. **Trusting host allowlists that use `endsWith`/substring** — `evil.com/api.simfin.com` or `api.simfin.com.attacker.com` slip through. Parse with `URL` and compare exact hostnames.
5. **Allowing redirects on proxied fetches** — an allowed host 302s to an internal target, bypassing the allowlist. Use `redirect: "error"`.
6. **Caching per-user values in module globals**, assuming a fresh isolate per request — isolates are reused and shared.
7. **No rate limiting on POST endpoints**, enabling bearer-token brute-force and cost-amplification (the investing API's current gap).
8. **Assuming "edge = no SSRF"** — Workers can't hit the AWS metadata endpoint, but they *can* reach internal origins, service-bound Workers, and any host you forgot to deny.

### Integration with Other Topics

- **43-cloudflare-workers-pages-security** — the Workers/Pages bindings and secrets model that this file's least-privilege and cold-start guidance builds on (see also 39-secrets-management for the broader secrets lifecycle).
- **45-cloudflare-waf-ddos** — WAF, rate limiting, and bot/DDoS controls that front the Worker.
- **46-cors-pitfalls** — CORS allowlist validation; the same `endsWith` bypass mistakes apply to Origin checks.
- **16-nextjs-middleware-authz** — edge middleware runs on the same restricted runtime; authz decisions there share these constraints.
- **19-nextjs-route-handlers-ssrf** / **10-ssrf** — the broader SSRF playbook this file specializes for serverless egress.
- **28-supabase-rls** — why service-role bypasses RLS and when it's actually justified.
- **37-api-keys-and-tokens** — timing-safe bearer comparison and token handling for edge APIs.
- **52-securing-vibecoded-checklist** — the ship-it checklist that should flag over-privileged functions and unvalidated fetch targets.

## Resources

### Essential Reading

- Cloudflare Docs — Secrets: https://developers.cloudflare.com/workers/configuration/secrets/
- Cloudflare Docs — Workers limits (memory, CPU, subrequests): https://developers.cloudflare.com/workers/platform/limits/
- OWASP Top 10:2021 — A10 SSRF: https://owasp.org/Top10/2021/A10_2021-Server-Side_Request_Forgery_%28SSRF%29/
- OWASP Top 10:2025 (published; SSRF consolidated into A01 Broken Access Control): https://owasp.org/Top10/2025/
- CWE-918 (SSRF): https://cwe.mitre.org/data/definitions/918.html · CWE-269 (Improper Privilege Management): https://cwe.mitre.org/data/definitions/269.html

### Online Resources

- workerd (open-source runtime): https://github.com/cloudflare/workerd
- OWASP SSRF Prevention Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html
- GHSA-fwvg-2739-22v7 (Miniflare SSRF) and CVE-2025-6087 advisory pages on the GitHub Advisory Database.
- Cloudflare Rate Limiting rules: https://developers.cloudflare.com/waf/rate-limiting-rules/

### Practice Exercises

1. **Find the over-privileged binding.** Audit each route in a Workers/Hono app and list, per route, which secret it actually uses. Move the service-role key off every route that doesn't perform a privileged write.
2. **Break a naive allowlist.** Given a proxy that checks `url.hostname.endsWith("simfin.com")`, craft three bypasses (subdomain spoof, redirect, private-IP literal). Then fix it with exact-host matching, private-range blocking, and `redirect: "error"`.
3. **Hunt the leak.** Grep a Workers codebase for `console.log` calls that include `env`, `headers`, or `Authorization`, and replace them with redacted logging.
4. **Add rate limiting.** Put a Durable Object or KV-based counter (or a Cloudflare Rate Limiting rule) in front of a POST endpoint and verify it caps bearer-token brute-force attempts.
5. **Patch drill.** Reproduce why `@opennextjs/cloudflare < 1.3.0` is vulnerable to CVE-2025-6087, then confirm the upgrade closes the `/_next/image` SSRF.
