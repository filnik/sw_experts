# Supabase API Keys & Roles

> **Category**: supabase-baas-database · **Stack**: Supabase · **OWASP/CWE**: OWASP A02:2025 (Security Misconfiguration), A01:2025 (Broken Access Control), A04:2025 (Cryptographic Failures); CWE-862 (Missing Authorization), CWE-863 (Incorrect Authorization), CWE-200 (Exposure of Sensitive Information), CWE-321 (Use of Hard-coded Cryptographic Key) · **Severity**: Critical · **Investing-relevance**: The Hono API on Cloudflare Workers holds the `service_role` key (bypasses RLS); the web app ships `NEXT_PUBLIC_SUPABASE_ANON_KEY` to the browser. One leaked secret key = full database read/write.

## Profile

### What It Is

Supabase fronts your Postgres database with an auto-generated REST/Realtime API. Every request carries an **API key** that selects a Postgres **role**, and that role decides what the request can touch. Getting this mapping right is the entire ballgame: the key *is* the authorization boundary for the Data API.

Two key models coexist (you will see both in the wild through 2026):

- **Legacy JWT keys** — `anon` and `service_role`. Both are long-lived **signed JWTs** whose `role` claim names a Postgres role of the same name. They are signed with the project's **JWT secret** and never expire by default.
  - `anon` — the **publicly shareable** key. Low privilege; assumes the `anon` Postgres role; **subject to Row Level Security (RLS)**. Safe to embed in browser/mobile code *only because* RLS is supposed to stand behind it.
  - `service_role` — the **elevated** key. Assumes the `service_role` Postgres role, which **bypasses RLS entirely** (`BYPASSRLS`). It is a god key. **Server-only. Never ships to a browser or any client-delivered bundle.**
- **New API key format** (recommended, GA through 2025) — non-JWT, opaque, prefix-typed:
  - `sb_publishable_...` — replaces `anon`. Browser-safe, RLS-bound.
  - `sb_secret_...` — replaces `service_role`. Server-only, RLS-bypassing. You can create **multiple** secret keys, name them, and **rotate** them independently. Supabase **rejects secret keys sent from a browser (HTTP 401)** and **auto-revokes** any secret key it detects leaked to a public GitHub repo.

Behind both models sit **JWT signing keys**. Supabase now supports **asymmetric** signing keys (ECC/RSA): the public key is published at a JWKS endpoint so your backend can verify user JWTs **locally** without a round-trip to the Auth server, and you can rotate signing keys with **zero downtime** (publish new key, migrate, retire old).

> **Timeline (published plan, not a hard guarantee):** From **Nov 1, 2025**, newly created or restored projects no longer receive legacy `anon`/`service_role` keys — only the new `sb_publishable_`/`sb_secret_` format. Legacy keys on existing projects are slated for removal in **late 2026**. Migrate proactively.

### Why It Matters (impact / blast radius)

The keys are tiered by blast radius, and the gap between tiers is enormous:

- **A leaked `service_role` / `sb_secret_` key is total compromise.** It bypasses RLS, so every row in every table is readable and writable — user PII, portfolio data, auth metadata. There is no per-table escape hatch. This is the single worst secret you can leak from a Supabase project.
- **The `anon` / publishable key is *meant* to be public**, but it is only safe if **RLS is enabled and correctly policied on every exposed table**. A table with RLS off (or RLS on but standing grants and no policy) is fully reachable by anyone holding the anon key — which is everyone. This is the most common real-world Supabase breach (see CVE-2025-48757 below).
- **For the investing project specifically**: the Cloudflare Worker (`api.stockpickers.app`) uses the `service_role` key to write `scan_runs`/`picks` (intentionally bypassing RLS for ingestion). If that key reaches a client, a log, or a public repo, an attacker can rewrite or wipe the entire dataset and read every `user_profiles` row. The web app correctly ships only `NEXT_PUBLIC_SUPABASE_ANON_KEY`.

### Where It Appears (affected stacks/components)

- **Browser / Edge frontend** — `NEXT_PUBLIC_SUPABASE_ANON_KEY` (publishable) baked into the Next.js 15 bundle on Cloudflare Pages. Public by design; RLS is the only thing protecting the data.
- **Server-side rendering & route handlers** — `@supabase/ssr` clients created per-request; these use the anon key + the user's session cookie, **not** the service key.
- **Backend services** — the Hono API on Cloudflare Workers, holding `service_role` in a Worker secret for RLS-bypassing writes. Any cron job, ETL, or admin script is in this bucket.
- **CI/CD & local dev** — `.env` files, Worker secrets, GitHub Actions secrets. The Python CLI's `core/config.py` hardcoded `FRED_API_KEY` fallback is the exact anti-pattern to avoid for Supabase keys too.
- **The Postgres roles themselves** — `anon`, `authenticated`, `service_role`, and the grants/RLS policies attached to each.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10:2025** — **A02 Security Misconfiguration** (over-exposed schema, RLS-off tables, leaked keys), **A01 Broken Access Control** (missing/weak RLS), **A04 Cryptographic Failures** (mis-handled JWT signing keys / secrets in source).
- **CWE-862** Missing Authorization · **CWE-863** Incorrect Authorization · **CWE-200** Information Exposure · **CWE-321** Use of Hard-coded Cryptographic Key · **CWE-522** Insufficiently Protected Credentials.
- **CVE-2025-48757** — CVSS 3.1 **9.3 Critical**, CWE-863. A missing-RLS class failure (in Lovable AI-generated apps), illustrative here — **not** a Supabase platform flaw. Details below.
- No verifiable PostgREST RLS-bypass CVE exists; do not cite one (see Real-World Examples).

## Attack Surface & Techniques

### Attack Vectors

- **Service-key exposure in client code.** The classic catastrophe: someone wires the `service_role` key into a frontend env var (`NEXT_PUBLIC_*`), a mobile app, or a public repo. RLS no longer matters — the attacker reads/writes everything.
- **Key in source control / logs / error responses.** Committed `.env`, debug logs echoing headers, or a verbose 500 leaking the `Authorization` bearer.
- **RLS-off tables reachable by the anon key.** Supabase auto-exposes the `public` schema as REST. A table created without RLS, or with RLS enabled but no policy *and* leftover grants, is openly readable/writable with the public anon key. No "hack" required — just point a client at the project URL.
- **Over-broad grants.** `GRANT ALL ON ... TO anon` (or to `authenticated`) on the `public` schema widens what the anon/publishable key can do even when you thought RLS had it covered.
- **JWT tampering / weak secret.** If the project JWT secret leaks (legacy model), an attacker can forge a token with `"role": "service_role"` and bypass RLS. Asymmetric signing keys mitigate this — the private key never leaves Supabase.
- **Schema/metadata leakage.** Historically the anon key could pull the full OpenAPI/PostgREST spec, enumerating every table and column. Supabase **removed OpenAPI-spec access via the anon key** (2025 changelog), but assume your schema is discoverable and never rely on it being secret.
- **Stale, un-rotated keys.** Long-lived JWT keys that were never rotated after a developer offboarded, a laptop was lost, or a contractor's repo went public.

### Real-World Examples / CVEs

- **CVE-2025-48757 — missing-RLS class, illustrative (vendor-disputed).** CVSS 3.1 **9.3 Critical**, **CWE-863 Incorrect Authorization**. In **Lovable** (an AI app generator) through 2025-04-15, generated apps shipped Supabase tables **without adequate RLS**, allowing **unauthenticated read/write to arbitrary tables** via the public anon key. This is the textbook "RLS off but data exposed" failure. Frame it correctly: it is a **codegen / configuration** failure (the AI generated apps that didn't enable RLS), **not** a vulnerability in Supabase's platform. The fix is to generate and enforce RLS. The vendor disputed the assignment, but the *class* of bug is extremely common — treat it as the canonical example of why the anon key is only as safe as your RLS.
- **The leaked-service-key incident pattern.** There is no single CVE, but the recurring industry incident is a `service_role` key pushed to a public GitHub repo or wired into a frontend; within minutes scrapers find it and dump/destroy the database. Supabase's secret-key auto-revocation and GitHub secret scanning exist precisely because this happens constantly.
- **No verifiable PostgREST RLS-bypass CVE.** A blog claim circulates citing **CVE-2022-35912** as a PostgREST RLS bypass — this is **false**; CVE-2022-35912 is a **Grails RCE**. PostgREST's GitHub Security Advisories page lists **no published advisories**. Do not cite a "PostgREST RLS-bypass CVE"; it is unconfirmed.

### Threat Model (who, what, severity)

| Who | What they want | Vector | Severity |
| --- | --- | --- | --- |
| Automated repo scraper | Any live `service_role`/`sb_secret_` key | Public GitHub commit, exposed `.env` | Critical |
| Opportunistic attacker | Free read/write to your data | Anon key + an RLS-off table | Critical |
| Curious user / competitor | Other users' rows | Weak RLS policy reachable via anon key | High |
| Insider / ex-contractor | Persistent backdoor | Un-rotated legacy key kept after offboarding | High |
| Network/XSS attacker | The session/anon key in the browser | It's already public — pivot to RLS gaps | Medium (key) / High (if RLS weak) |
| Forger | `service_role` token | Leaked project JWT secret (legacy) → mint admin JWT | Critical |

## Mitigations

### Primary Defenses

- [ ] **Never expose the `service_role` / `sb_secret_` key to the browser or any client-delivered code.** Not in `NEXT_PUBLIC_*`, not in a mobile bundle, not in a public Worker route response. Server-only, always.
- [ ] **Migrate to the new key format** (`sb_publishable_` / `sb_secret_`). You gain browser rejection of secret keys, GitHub auto-revocation, and named, independently-rotatable secret keys.
- [ ] **Enable RLS on every table in an exposed schema**, with explicit policies. The anon/publishable key is only as safe as your RLS. Treat RLS-off + exposed as a Critical finding (cross-ref `28-supabase-rls`).
- [ ] **Adopt asymmetric JWT signing keys** so backends verify user JWTs locally via JWKS and you can rotate with zero downtime.
- [ ] **Store secret keys in a secrets manager**, never in source. Cloudflare Worker secrets (`wrangler secret put`), not `wrangler.toml`/`.env` committed to git (cross-ref `39-secrets-management`).
- [ ] **Scope and rotate secret keys.** Create per-service `sb_secret_` keys (e.g. one for the ingestion Worker, one for cron) so you can revoke one without breaking everything.
- [ ] **REVOKE default grants** from `anon`/`authenticated` on `public`, and prefer a dedicated exposed schema (e.g. `api`) over `public` (cross-ref `33-baas-data-exposure` / `securing-your-api`).
- [ ] **Use the right key per call site**: anon/publishable + user session cookie for user-context requests; service/secret key only for trusted server jobs that *must* bypass RLS.
- [ ] **Enable GitHub secret scanning + push protection** on every repo that could touch a key.

### Secure Code Patterns

**1) Server-side admin client — keep the secret key on the server.**

```typescript
// BAD — service_role key exposed to the browser. Catastrophic: RLS is bypassed
// and the key ships in the client bundle for anyone to read in DevTools.
// next.config / client component:
const supabase = createClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL!,
  process.env.NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY!, // <-- NEVER. NEXT_PUBLIC_* is public.
);
```

```typescript
// GOOD — admin client lives ONLY in server code (Route Handler / Worker / server action).
// The secret key is read from a non-public env / Worker secret and never sent to the client.
import { createClient } from "@supabase/supabase-js";

// `SUPABASE_SECRET_KEY` is a Worker secret / server-only env (no NEXT_PUBLIC_ prefix).
export function createAdminClient() {
  return createClient(
    process.env.SUPABASE_URL!,            // server env
    process.env.SUPABASE_SECRET_KEY!,     // sb_secret_... — RLS-bypassing, server-only
    { auth: { autoRefreshToken: false, persistSession: false } },
  );
}
```

**2) Browser / SSR client — publishable key + RLS, never the secret.**

```typescript
// GOOD — @supabase/ssr browser client. Publishable (anon) key is fine here BECAUSE
// RLS stands behind it. The user's session cookie supplies auth.uid() for policies.
import { createBrowserClient } from "@supabase/ssr";

export function createClient() {
  return createBrowserClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!, // publishable / anon — public by design
  );
}
// On the server, always revalidate the user with supabase.auth.getUser(),
// never trust getSession() (cross-ref 16-nextjs-middleware-authz, 28-supabase-rls).
```

**3) Hono on Cloudflare Workers — secret key from a Worker secret, not source.**

```typescript
// BAD — secret key hardcoded (or read from a committed file). CWE-321 / CWE-798.
const supabase = createClient(url, "sb_secret_AbCd...hardcoded..."); // never
```

```typescript
// GOOD — secret key injected via Worker binding (wrangler secret put SUPABASE_SECRET_KEY).
import { Hono } from "hono";
import { createClient } from "@supabase/supabase-js";

type Env = { SUPABASE_URL: string; SUPABASE_SECRET_KEY: string };
const app = new Hono<{ Bindings: Env }>();

app.post("/api/regenerate", async (c) => {
  // (bearer check + Zod validation happen first — see src/services/auth.ts)
  const admin = createClient(c.env.SUPABASE_URL, c.env.SUPABASE_SECRET_KEY, {
    auth: { persistSession: false },
  });
  // RLS-bypassing write — intentional and trusted server-side only.
  await admin.from("scan_runs").insert(/* ... */);
  return c.json({ ok: true });
});
```

**4) Lock down a table so the anon key can't read it without a policy.**

```sql
-- GOOD — defense in depth on an exposed table.
-- 1) Enable RLS so no row is returned without an explicit policy.
alter table public.user_profiles enable row level security;

-- 2) Remove standing grants from public roles (belt and braces beyond RLS).
revoke all on public.user_profiles from anon, authenticated;
grant select, update on public.user_profiles to authenticated;

-- 3) Owner-only policy; cache auth.uid() per statement for performance.
create policy "own profile" on public.user_profiles
  for all
  to authenticated
  using ( (select auth.uid()) = id )
  with check ( (select auth.uid()) = id );
-- anon role gets NO policy here -> the public anon key sees zero rows. Correct.
```

### Defense in Depth

- **RLS is the safety net under the public key, not an optional extra.** Even if a key is mis-scoped, correct RLS contains the damage. Even if RLS has a gap, a least-privilege key narrows it. Run both.
- **Schema isolation.** Put API-exposed tables in a dedicated `api` schema with curated grants; keep raw/internal tables in `public` (or another non-exposed schema) so they are not auto-served by PostgREST.
- **Per-service scoped secret keys** so a single leak revokes a single blast radius, and rotation is routine rather than an emergency.
- **Asymmetric signing keys** so a stolen verification (public) key grants nothing, and you can rotate signing material without downtime.
- **Edge controls** (Cloudflare WAF, allow-list CORS, bot management) in front of the API — they don't replace RLS but raise the cost of mass enumeration. Note the investing `POST` endpoints currently have **no rate limiting** (cross-ref `34-owasp-api-top-10`).
- **Secret hygiene** end-to-end: secret scanners, push protection, and rotation runbooks (cross-ref `39-secrets-management`, `40-dependency-supply-chain`).

### Detection & Monitoring

- **Run the Supabase Security Advisor / lints** (one-click RLS audit). It flags RLS-disabled tables in exposed schemas, mutable function `search_path`, and the `0003_auth_rls_initplan` performance lint. Treat "RLS disabled in public" as release-blocking.
- **Enable GitHub secret scanning + push protection** and Supabase's leaked-key auto-revocation; alert on any secret-key detection.
- **Monitor the Supabase logs / Postgres logs** for anomalous Data API volume, `42501` (insufficient privilege) bursts (probing), and unexpected `service_role` usage from new IPs.
- **Inventory keys.** Know exactly which key lives where (browser, Worker, CI). On rotation or offboarding, revoke and confirm nothing breaks *and* nothing keeps working that shouldn't.
- **Alert on legacy-key usage** as you migrate, so you can prove the old `anon`/`service_role` keys are fully retired before the late-2026 removal.

## How to Apply

### Decision Checklist

1. **Which key does this call site need?**
   - Browser / SSR with a logged-in user → **publishable/anon** key + session cookie. RLS enforces access.
   - Trusted server job that must bypass RLS (ingestion, admin, cron) → **secret/service_role** key, server-only.
   - Never the reverse.
2. **Is this key going anywhere a client can read it?** If the env var has a `NEXT_PUBLIC_` prefix (or ships in any client bundle), it **must** be the publishable/anon key — never the secret one.
3. **Is RLS enabled with explicit policies on every exposed table?** If not, the anon key reads it. Fix before shipping.
4. **New format or legacy?** Prefer `sb_publishable_`/`sb_secret_`. If still on legacy, plan migration ahead of the late-2026 removal.
5. **Are secret keys scoped and rotatable?** One per service; rotation runbook documented; stored in a secrets manager.
6. **Signing keys asymmetric?** If you verify user JWTs in your backend, move to asymmetric keys + JWKS for local verification and zero-downtime rotation.
7. **Schema exposure minimized?** Exposed tables in a dedicated schema; default grants revoked from `anon`/`authenticated`.

### Common Mistakes

1. **Putting the `service_role`/secret key in a `NEXT_PUBLIC_*` var** or any client bundle — instant total compromise.
2. **Shipping a table with RLS off** in the `public` schema and assuming the anon key "can't see it." It can. Everyone can.
3. **RLS enabled but no policy *and* standing grants** — depending on grants, the table may still be reachable; always pair RLS with a `REVOKE` of default grants.
4. **Hardcoding keys** in source (`core/config.py`-style fallbacks), committed `.env`, or `wrangler.toml`.
5. **One god secret key everywhere**, so rotation means downtime and any leak is maximal.
6. **Never rotating** legacy keys after offboarding, laptop loss, or a repo going public.
7. **Trusting `getSession()` server-side** to gate the secret key's use — always `getUser()` to revalidate (cross-ref `28-supabase-rls`).
8. **Assuming the schema is secret.** OpenAPI exposure via anon was removed, but attackers still enumerate; security must not depend on schema obscurity.
9. **Forging risk ignored**: leaking the legacy **JWT secret** lets attackers mint a `service_role` token even if you never leaked the key itself. Rotate the secret / move to asymmetric keys.

### Integration with Other Topics

- `28-supabase-rls` — the safety net under the anon/publishable key; the service/secret key bypasses it. The two topics are inseparable.
- `33-baas-data-exposure` — auto-exposed `public` schema, grants, dedicated `api` schema, and `42501` behavior.
- `16-nextjs-middleware-authz` — `web/middleware.ts` session refresh; `getUser()` vs `getSession()`; where the anon key + cookie meet route protection.
- `34-owasp-api-top-10` / `35-oauth-oidc` / `36-jwt-security` — bearer auth for the Hono API, OAuth/OIDC, JWT structure, and the asymmetric-signing-key verification flow.
- `39-secrets-management` — storing/rotating the secret key, `FULLSCAN_SECRET`, `GEOMONITOR_TOKEN` in Worker secrets.
- `40-dependency-supply-chain` / `41-cicd-security` — secret scanning, push protection, preventing key commits.
- `11-security-headers-csp` — CSP/cookie flags protecting the session that backs anon-key requests.
- `52-securing-vibecoded-checklist` — the gate that catches RLS-off tables and exposed secret keys in AI-generated code (the CVE-2025-48757 failure class).

## Resources

### Essential Reading

- **Supabase — Understanding API keys** (anon/service_role, new `sb_publishable_`/`sb_secret_` format, JWT signing keys, migration timeline).
- **Supabase — Securing your API** (RLS opt-in, grants, dedicated schema, schema exposure).
- **Supabase — Row Level Security** and the **RLS performance & best practices** guide (`0003_auth_rls_initplan`).
- **Supabase Security 2025 retrospective** (leaked-key auto-revocation, advisors, OpenAPI-spec access removal via anon).
- **OWASP Top 10:2025** — A02 Security Misconfiguration, A01 Broken Access Control, A04 Cryptographic Failures.

### Online Resources

- Supabase API keys: https://supabase.com/docs/guides/api/api-keys
- Securing your API: https://supabase.com/docs/guides/api/securing-your-api
- RLS performance & best practices: https://supabase.com/docs/guides/troubleshooting/rls-performance-and-best-practices-Z5Jjwv
- Server-side auth (Next.js, `@supabase/ssr`): https://supabase.com/docs/guides/auth/server-side/nextjs
- Supabase security 2025 retro: https://supabase.com/blog/supabase-security-2025-retro
- CVE-2025-48757 (NVD): https://nvd.nist.gov/vuln/detail/CVE-2025-48757
- OWASP Top 10:2025: https://owasp.org/Top10/2025/
- PostgREST security advisories (currently none published): https://github.com/PostgREST/postgrest/security/advisories

### Practice Exercises

1. **Key-placement audit**: grep the investing repos for every place a Supabase key is read. Confirm only the anon/publishable key has a `NEXT_PUBLIC_` prefix and the secret key exists only as a Worker secret. Document each call site.
2. **Prove RLS contains the anon key**: with the anon key, attempt to read `user_profiles` and `picks` directly via the REST endpoint; confirm you get zero rows (or only `is_public=true` `scan_runs`). Then disable RLS on a throwaway table and watch it become world-readable.
3. **Migrate a key**: create a scoped `sb_secret_` key for the ingestion Worker, switch the Worker to it, verify writes still work, then revoke the legacy `service_role` key and confirm the old key is dead.
4. **Rotate signing keys**: enable asymmetric JWT signing keys, fetch the JWKS, verify a user JWT locally in the Hono API without calling the Auth server, then rotate the signing key and confirm zero downtime.
5. **Leak drill**: push a *fake* `sb_secret_`-style string to a throwaway public repo with GitHub push protection enabled; observe it being blocked, and review what Supabase's auto-revocation would do with a real one.
6. **Grant hardening**: on an exposed table, `REVOKE ALL ... FROM anon, authenticated`, then re-grant only what policies need; confirm PostgREST returns `42501` for anything you didn't grant.
