# Cloudflare Workers & Pages Security

> **Category**: cloud-edge-security · **Stack**: Cloud · **OWASP/CWE**: A05:2021 Security Misconfiguration, A02:2021 Cryptographic Failures · CWE-200 (Exposure of Sensitive Information), CWE-312 (Cleartext Storage), CWE-526 (Exposure Through Environment Variables) · **Severity**: High · **Investing-relevance**: The investing backend (Hono on Workers) holds the Supabase `service_role` key and bearer tokens as bindings; a leaked secret or a `NEXT_PUBLIC_` mistake on Pages is full-database compromise.

## Profile

### What It Is

Cloudflare Workers run JavaScript/TypeScript at the edge inside **V8 isolates** (not containers or VMs). Cloudflare Pages serves static sites plus **Pages Functions** (Workers under the hood). Both expose external resources through **bindings**: env vars, secrets, KV, D1, R2, Durable Objects, Queues, and **service bindings** (Worker-to-Worker RPC).

The security model is the binding model. Unlike a Node.js server, a Worker does **not** read process-level environment variables by default. Everything it can touch arrives on the `env` argument to the handler. Get the binding configuration wrong — a secret stored as a plaintext var, a credential inlined into a Pages client bundle, a shared isolate leaking state — and you have a confidentiality breach.

Two binding kinds matter most:
- **Secrets**: encrypted, write-only. Values are **not retrievable** via Wrangler or the dashboard after creation. Set with `wrangler secret put`, the dashboard, or Secrets Store.
- **Environment variables**: plaintext (text or JSON), **not encrypted**. Visible in `wrangler.toml`/`wrangler.jsonc`, the dashboard, and version history. Never put credentials here.

### Why It Matters (impact / blast radius)

A single leaked binding on an edge Worker can mean total compromise because edge backends often hold the highest-privilege keys. In the investing backend, the Worker uses the Supabase **`service_role`** key, which **bypasses Row Level Security**. Leaking it grants read/write to every table — `picks`, `scan_runs`, `user_profiles` — regardless of policies. Leaking `FULLSCAN_SECRET` or `GEOMONITOR_TOKEN` lets an attacker trigger expensive regeneration or inject fabricated geomonitor events.

On the Pages/Next.js side, the blast radius is different but just as real: any variable prefixed `NEXT_PUBLIC_` is **inlined into the client JavaScript bundle** at build time and shipped to every browser. Put a secret there and it is public the moment you deploy.

### Where It Appears (affected stacks/components)

- **Cloudflare Workers** backends (Hono, itty-router, raw `fetch` handlers) — the investing API at `api.stockpickers.app`.
- **Cloudflare Pages + Pages Functions** — the Next.js 15 frontend on the edge.
- **`wrangler.toml` / `wrangler.jsonc`** — where plaintext `[vars]` are declared and accidentally committed.
- **Build pipelines** — `NEXT_PUBLIC_*` inlining, dashboard build-env vars, CI secrets.
- **Service bindings** — internal trust boundaries between Workers that skip the public internet (and skip its auth checks).

### Key References (OWASP/CWE/CVE IDs)

- **OWASP A05:2021** Security Misconfiguration; **A02:2021** Cryptographic Failures.
- **CWE-200** Exposure of Sensitive Information to an Unauthorized Actor.
- **CWE-312** Cleartext Storage of Sensitive Information.
- **CWE-526** Exposure of Sensitive Information Through Environmental Variables.
- Cloudflare Secrets docs: https://developers.cloudflare.com/workers/configuration/secrets/

## Attack Surface & Techniques

### Attack Vectors

1. **Secret stored as a plaintext var.** A developer adds `SUPABASE_SERVICE_ROLE_KEY` under `[vars]` in `wrangler.jsonc` "to test quickly." It lands in git history and the dashboard in cleartext.
2. **`NEXT_PUBLIC_` leak.** A secret API key is prefixed `NEXT_PUBLIC_` and inlined into the Pages client bundle, retrievable by `curl`-ing the JS chunks.
3. **Logging `env`.** `console.log(env)` or an error reporter that serializes the whole context ships every secret to your log drain — and anyone with log access.
4. **Committed `.dev.vars`.** Local-dev secrets file checked into the repo.
5. **Over-trusted service bindings.** Worker A calls Worker B over a service binding assuming "internal = trusted," so B skips auth — but B is also exposed on a public route, or A is compromised.
6. **Environment cross-contamination.** Production secrets reused in a preview/dev environment that has weaker access controls or is shared with contractors.
7. **Stale secret after rotation.** Secrets are **not** snapshotted into a Worker's code versions — a `wrangler rollback` (or dashboard rollback) restores code and config but never re-creates a secret you deleted or rotated, so a redeploy that misses a binding silently runs with the old or missing secret.

### Real-World Examples / CVEs

- **CVE-2025-6087 / GHSA-rvpw-p7vw-wj3m** (CVSS 7.8, HIGH) — SSRF via the `/_next/image` endpoint in `@opennextjs/cloudflare` **< 1.3.0** and `create-cloudflare` (c3) **< 2.49.3**. Fixed in **1.3.0** / **2.49.3**. Directly relevant to Next-on-Cloudflare-Pages deployments: an attacker abuses the image-optimization proxy to make the edge fetch attacker-chosen internal URLs. Pin/upgrade these toolchain packages.
- **Wrangler dev-server advisories (2023)** — **GHSA-cfph-4qqh-w828** and **GHSA-8c93-4hch-xgxp**: arbitrary file read / path traversal in the local dev server. Local-only impact, but a reminder that `wrangler dev` is a real attack surface on a dev machine.
- **Miniflare SSRF — GHSA-fwvg-2739-22v7 / CVE-2023-7078** (2023): SSRF in the local Workers simulator (miniflare >= 3.20230821.0, < 3.20231030.2; fixed in 3.20231030.2). Keep Wrangler/Miniflare current.

(Verify exact affected ranges against the advisory database before acting; do not assume your lockfile is clean.)

### Threat Model (who, what, severity)

| Who | What they do | Severity |
| --- | --- | --- |
| Anonymous internet user | Scrapes `NEXT_PUBLIC_*` from the Pages bundle; probes `/_next/image` for SSRF | High (SSRF) / context-dependent (public keys) |
| Repo reader / leaked git history | Recovers a plaintext `service_role` key from `wrangler.jsonc` or `.dev.vars` | Critical (RLS bypass, full DB) |
| Insider with log/dashboard access | Reads secrets from logged `env` or plaintext vars | High |
| Compromised dependency in build | Exfiltrates build-time env or injects into the bundle | High |
| Attacker who pivots via a service binding | Reaches a trusting internal Worker without auth | High |

## Mitigations

### Primary Defenses

- [ ] Store **every credential as a Secret** (`wrangler secret put` / Secrets Store), never as a plaintext `[vars]` entry.
- [ ] Keep `service_role` and all bearer tokens (`FULLSCAN_SECRET`, `GEOMONITOR_TOKEN`) out of `wrangler.jsonc`, git, and any `NEXT_PUBLIC_*` name.
- [ ] Prefix **only** truly public values with `NEXT_PUBLIC_` (Supabase URL, anon key, public API URL). Treat the anon key as public-but-rate-limited and RLS-protected, never the service key.
- [ ] Never log `env` or spread it into error reports; log named, non-secret fields only.
- [ ] Separate **dev / preview / production** environments with distinct secret values and distinct access scopes; never reuse prod secrets in preview.
- [ ] Add `.dev.vars`, `.env`, and `*.local` to `.gitignore`; scan history for already-committed secrets.
- [ ] Gate internal/admin Workers and dashboards behind **Cloudflare Access** (Zero Trust), not just network obscurity.
- [ ] Authenticate service-binding callers explicitly; do not assume "internal" means "trusted."
- [ ] Rotate secrets on a schedule and after any suspected exposure; redeploy and confirm the new binding is live. Remember a `wrangler rollback` reverts code/config but **never** restores a deleted or rotated secret, so re-set secrets explicitly after any rollback.

### Secure Code Patterns

**Secrets vs. plaintext vars — wrangler config:**

```jsonc
// BAD — wrangler.jsonc: secret in plaintext [vars], committed to git
{
  "name": "investing-api",
  "vars": {
    "SUPABASE_SERVICE_ROLE_KEY": "eyJhbGciOi...REAL_KEY...",  // BAD: cleartext, in repo + dashboard
    "FULLSCAN_SECRET": "s3cr3t"                                // BAD
  }
}
```

```jsonc
// GOOD — wrangler.jsonc: only non-secret config here; secrets set out-of-band
{
  "name": "investing-api",
  "vars": {
    "ENVIRONMENT": "production",
    "ALLOWED_ORIGINS": "https://stockpickers.app"  // non-secret config only
  }
  // Secrets set via:  wrangler secret put SUPABASE_SERVICE_ROLE_KEY
  //                   wrangler secret put FULLSCAN_SECRET
  //                   wrangler secret put GEOMONITOR_TOKEN
}
```

**Reading bindings in a Hono Worker (typed env, no leakage):**

```typescript
// GOOD — typed Bindings; secrets reached only via the handler's env
import { Hono } from "hono";
import { createClient } from "@supabase/supabase-js";

type Bindings = {
  SUPABASE_URL: string;            // var (non-secret)
  SUPABASE_SERVICE_ROLE_KEY: string; // SECRET binding
  FULLSCAN_SECRET: string;           // SECRET binding
};

const app = new Hono<{ Bindings: Bindings }>();

app.post("/api/regenerate", async (c) => {
  // service_role bypasses RLS — only construct the admin client server-side
  const supabase = createClient(
    c.env.SUPABASE_URL,
    c.env.SUPABASE_SERVICE_ROLE_KEY,
    { auth: { persistSession: false } }
  );
  // ... Zod-validated work ...
  return c.json({ ok: true });
});

export default app;
```

**Never log the env:**

```typescript
// BAD — dumps every secret into your log drain
app.onError((err, c) => {
  console.error("error", { err, env: c.env }); // BAD: c.env contains secrets
  return c.json({ error: "internal" }, 500);
});
```

```typescript
// GOOD — log named, non-secret context only
app.onError((err, c) => {
  console.error("request_failed", {
    path: c.req.path,
    method: c.req.method,
    message: err.message,
  });
  return c.json({ error: "internal" }, 500);
});
```

**Client-side env — public vs. secret:**

```typescript
// BAD — Next.js: secret prefixed NEXT_PUBLIC_, inlined into the browser bundle
const supabase = createClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL!,
  process.env.NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY! // BAD: service key shipped to every browser
);
```

```typescript
// GOOD — anon key (RLS-protected) on the client; service key never leaves the server
const supabase = createClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL!,
  process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY! // public by design, guarded by RLS
);
```

**Service binding with explicit auth:**

```typescript
// GOOD — the callee verifies a shared secret even over a service binding
// (env.AUTH_SVC is a service binding to another Worker)
const res = await env.AUTH_SVC.fetch("https://internal/verify", {
  headers: { authorization: `Bearer ${env.INTERNAL_SVC_TOKEN}` },
});
// The callee Worker checks INTERNAL_SVC_TOKEN with a timing-safe comparison
// before trusting the request — "internal" is not a substitute for auth.
```

### Defense in Depth

- **Cloudflare Access** in front of admin endpoints, preview deployments, and any non-public Pages project — identity-based gating before a request reaches your code.
- **Secure response headers** on Pages Functions and Workers (HSTS, `X-Content-Type-Options: nosniff`, a restrictive CSP, `Referrer-Policy`). See `11-security-headers-csp`.
- **Least-privilege bindings**: a Worker that only reads should get a read-scoped binding; do not attach KV/D1/R2 a Worker never uses.
- **Timing-safe secret comparison** for bearer tokens (the investing backend does this in `src/services/auth.ts`) so token checks don't leak via timing. See `37-api-keys-and-tokens`.
- **Pin and patch the Cloudflare toolchain** (`@opennextjs/cloudflare`, `create-cloudflare`, Wrangler) to dodge issues like CVE-2025-6087. See `40-dependency-supply-chain` (and `26-python-dependency-security` for the Python side).
- **Rate limiting / WAF** in front of unauthenticated POST endpoints — the investing API currently has **no rate limiting** on `/api/regenerate` and `/api/geomonitor/event`. See `45-waf-ddos-bot`.

### Detection & Monitoring

- Enable **Workers logs / Logpush / Tail** and alert on anomalies — but ensure secrets are not being logged in the first place.
- Run **secret scanning** (gitleaks, GitHub secret scanning, `trufflehog`) in CI and on the whole git history.
- Diff `wrangler.jsonc` `[vars]` in code review; any credential-looking value there fails the review.
- Track **Cloudflare audit logs** for secret edits, binding changes, and Access policy changes.
- Monitor `/_next/image` and other proxy endpoints for SSRF-shaped requests (internal/metadata IPs, unexpected hosts).

## How to Apply

### Decision Checklist

- Is this value sensitive? → **Secret binding.** Public? → var (and `NEXT_PUBLIC_` only if the browser truly needs it).
- Does the browser need it? If yes, it is public by definition — never put a secret there.
- Does each environment (dev/preview/prod) have its **own** secret value and access scope?
- Is anything logging or serializing `env`?
- Is every service binding's callee authenticating the caller?
- Are admin/preview surfaces behind **Cloudflare Access**?
- Is the Cloudflare toolchain pinned to patched versions?
- Do unauthenticated POST endpoints have rate limiting / WAF in front?

### Common Mistakes

1. **Secrets in `[vars]`.** Treating `wrangler.jsonc` vars as a secret store — they are plaintext and committed.
2. **`NEXT_PUBLIC_` on a secret.** Shipping a service key to every browser via build-time inlining.
3. **Logging `env`.** Dumping the binding object into logs or error reporters.
4. **Reusing prod secrets in preview.** Preview/dev environments with weaker access then hold production credentials.
5. **Trusting service bindings blindly.** "Internal" treated as "authenticated."
6. **Committing `.dev.vars` / `.env`.** Local secret files in the repo.
7. **Assuming a rollback restores secrets.** Workers do have native versioning and `wrangler rollback`, but secrets are not snapshotted into versions — rolling back code can still leave a missing or stale secret binding, so re-set secrets after any rollback.
8. **Hardcoded fallbacks.** Inline default keys (as in the Python CLI's `FRED_API_KEY` fallback in `core/config.py`) — a pattern to ban everywhere, including Workers.

### Integration with Other Topics

- `11-security-headers-csp` — secure headers on Pages Functions and Workers.
- `16-nextjs-middleware-authz` — `web/middleware.ts` session refresh runs at the edge; the same secret-handling rules apply.
- `28-supabase-rls` — why the `service_role` binding is so dangerous (it bypasses RLS).
- `37-api-keys-and-tokens` — timing-safe bearer comparison for `FULLSCAN_SECRET` / `GEOMONITOR_TOKEN`.
- `40-dependency-supply-chain` (and `26-python-dependency-security`) — patching the Cloudflare toolchain (CVE-2025-6087).
- `44-serverless-edge-security` — the workerd runtime limits that shape what a Worker can (and cannot) do.
- `45-waf-ddos-bot` — WAF/rate limiting in front of unauthenticated POST endpoints.
- `52-securing-vibecoded-checklist` — the consolidated pre-ship checklist.

## Resources

### Essential Reading

- Cloudflare — Secrets: https://developers.cloudflare.com/workers/configuration/secrets/
- Cloudflare — Environment variables & bindings: https://developers.cloudflare.com/workers/configuration/environment-variables/
- Cloudflare — Secrets Store: https://developers.cloudflare.com/secrets-store/
- Cloudflare — Service bindings: https://developers.cloudflare.com/workers/runtime-apis/bindings/service-bindings/
- Cloudflare — Pages Functions: https://developers.cloudflare.com/pages/functions/
- Cloudflare Access (Zero Trust): https://developers.cloudflare.com/cloudflare-one/policies/access/

### Online Resources

- OWASP A05:2021 Security Misconfiguration: https://owasp.org/Top10/A05_2021-Security_Misconfiguration/
- CWE-526 Exposure Through Environment Variables: https://cwe.mitre.org/data/definitions/526.html
- CWE-312 Cleartext Storage of Sensitive Information: https://cwe.mitre.org/data/definitions/312.html
- GitHub Advisory Database (search `@opennextjs/cloudflare`, `wrangler`, `miniflare`): https://github.com/advisories
- Next.js environment variables (`NEXT_PUBLIC_` semantics): https://nextjs.org/docs/app/building-your-application/configuring/environment-variables

### Practice Exercises

1. Audit `wrangler.jsonc`: list every value under `[vars]` and decide whether each must become a Secret binding. Migrate the secrets with `wrangler secret put` and confirm they are no longer in git.
2. Grep the Pages build output (`curl` the deployed JS chunks) for any `NEXT_PUBLIC_` value that should not be public; confirm only the URL and anon key are present.
3. Add a CI step (gitleaks or `trufflehog`) that fails the build if a credential-shaped string appears in the repo or its history.
4. Put a preview environment behind Cloudflare Access and verify an unauthenticated request is blocked before it reaches your Worker code.
5. Pin `@opennextjs/cloudflare` and `create-cloudflare` to patched versions (>= 1.3.0 / >= 2.49.3) and re-run a dependency audit to confirm CVE-2025-6087 is resolved.
