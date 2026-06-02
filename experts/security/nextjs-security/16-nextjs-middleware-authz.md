# Next.js Middleware & Authorization Bypass

> **Category**: nextjs-security · **Stack**: Next.js · **OWASP/CWE**: OWASP A01:2021 Broken Access Control · CWE-285 (Improper Authorization) · CVE-2025-29927 · **Severity**: Critical · **Investing-relevance**: `web/middleware.ts` refreshes the Supabase session on every request — if it also gated routes, a spoofed header could expose private scan_runs/picks dashboards.

## Profile

### What It Is

Next.js middleware (`middleware.ts` / `middleware.js` at the project root or `src/`) runs on the Edge runtime before a request reaches a route, page, or Route Handler. It is the natural place teams put redirect-to-login logic, session refresh, locale rewrites, and A/B routing. The temptation — and the trap — is to make middleware the *only* gate protecting authenticated or admin-only pages.

**CVE-2025-29927** (disclosed March 2025, CVSS 9.1, CWE-285) is an authorization-bypass flaw in Next.js itself. Next.js uses an internal header, `x-middleware-subrequest`, to prevent infinite middleware recursion: when middleware issues a subrequest, this header tells the framework to skip middleware on that inner request. The bug is that Next.js trusted this header *even when it arrived from outside* — so an attacker who simply added `x-middleware-subrequest` to an external request caused Next.js to skip the middleware chain entirely. Every check living in middleware (auth redirects, role gates, header injection) vanished for that request.

This file is about two things: (1) patching CVE-2025-29927, and (2) the deeper architectural lesson it teaches — *middleware must never be your only authorization layer*.

### Why It Matters (impact / blast radius)

- **Total authz bypass.** If your only protection for `/admin` or `/dashboard` is a middleware redirect, the spoofed header serves the page to an unauthenticated attacker. No login, no session, no CSRF token.
- **Header/security-control stripping.** Middleware that injects CSP, HSTS, or rewrites is also skipped — so the bypass can simultaneously disable security headers (see `11-security-headers-csp`).
- **Silent.** The request looks like a normal 200. Without specific logging you will not see it in standard access logs as anomalous.
- **Self-hosted is worst.** Apps running `next start` or `output: 'standalone'` behind their own proxy are fully exposed. Vercel and Netlify mitigated at their edge by stripping the header, but you should still upgrade — edge mitigation does not protect locally, in CI, or behind other CDNs.

### Where It Appears (affected stacks/components)

- **Any Next.js app with a `middleware.ts` doing auth gating**, on the vulnerable versions below.
- **App Router and Pages Router** both affected — the flaw is in the middleware request handling, not the routing model.
- **Self-hosted deployments** (Docker, `output: standalone`, `next start` behind nginx/Caddy/Cloudflare) carry the highest residual risk.
- **Edge-hosted (Vercel/Netlify)** apps had the exploit blunted at the platform edge, but the underlying framework was still vulnerable until upgraded.

For the *investing* project: the frontend is Next.js 15 on Cloudflare Pages, and `web/middleware.ts` exists to refresh the Supabase session via `@supabase/ssr`. Cloudflare is not Vercel/Netlify, so do not assume automatic edge mitigation — pin a fixed Next.js version (>= 15.2.3) and keep authorization in the data layer (Supabase RLS), not in middleware.

### Key References (OWASP/CWE/CVE IDs)

- **CVE-2025-29927** — `x-middleware-subrequest` auth bypass. CVSS 9.1. CWE-285 Improper Authorization.
- **OWASP Top 10:2021 A01** — Broken Access Control.
- **CWE-285** — Improper Authorization; related **CWE-639** Authorization Bypass Through User-Controlled Key.
- **CVE-2025-57822** — middleware SSRF when `next()` is called without forwarding the request (related middleware footgun; see below).

## Attack Surface & Techniques

### Attack Vectors

1. **Header spoofing (CVE-2025-29927).** Attacker sends a request to a middleware-protected path with a crafted `x-middleware-subrequest` header. Next.js treats the request as an internal subrequest and skips middleware, serving the protected route without ever running the auth check.
2. **"Middleware is my only authz" design flaw.** Even fully patched, relying on middleware alone is fragile: Edge-runtime limitations, race conditions, matcher-config gaps (`config.matcher` typos that fail to match the protected path), and future framework bugs all silently disable the gate.
3. **Matcher misconfiguration.** A `matcher` that excludes `/api` or uses a regex that misses `/admin/*` leaves those paths ungated, with no error.
4. **Middleware SSRF (CVE-2025-57822).** Calling `NextResponse.next()` *without passing the modified request* could forward attacker-controlled headers to the origin, enabling SSRF. Fixed in 14.2.32 / 15.4.7.
5. **Trusting middleware-set headers downstream.** If a Route Handler trusts `x-user-id` injected by middleware, a request that bypasses middleware (or an attacker who can inject that header directly) forges identity.

### Exploit mechanics (CVE-2025-29927)

```bash
# BAD outcome: this request reaches a protected page even though
# middleware was supposed to redirect unauthenticated users to /login.
# The spoofed internal header makes Next.js skip middleware entirely.
curl -i https://victim.example.com/admin/dashboard \
  -H 'x-middleware-subrequest: middleware:middleware:middleware:middleware:middleware'
# -> 200 OK with admin HTML, no auth performed
```

The exact header value shape varies by version (Next.js built a separator-joined chain of middleware module identifiers and checked depth), but the principle is constant: an externally supplied `x-middleware-subrequest` tricked the framework's recursion guard into skipping execution.

### Real-World Examples / CVEs

- **CVE-2025-29927** — the headline bypass. **Affected/fixed versions:**
  - `< 11.1.4` — no fix released (upgrade to a supported major).
  - `12.x` → fixed in **12.3.5**
  - `13.x` → fixed in **13.5.9**
  - `14.x` → fixed in **14.2.25**
  - `15.x` → fixed in **15.2.3**
  - Highest risk: self-hosted `next start` / `output: 'standalone'`. Vercel/Netlify mitigated at their edge.
- **CVE-2025-57822** — middleware SSRF via `next()` without forwarding the request. Fixed **14.2.32 / 15.4.7**.
- **CVE-2024-34351** — Server Actions SSRF via `Host` header on relative redirects (self-hosted). Fixed **14.1.1**. Adjacent middleware/proxy header-trust lesson.

### Threat Model (who, what, severity)

- **Who:** any unauthenticated remote attacker who can send an HTTP request. No credentials, no foothold, no special tooling — just a header. Trivial to weaponize and scan at scale.
- **What:** read/serve protected pages, bypass role checks, strip security headers, in some configs reach internal-only API routes.
- **Severity:** **Critical** (CVSS 9.1). Pre-auth, network-exploitable, low complexity, high confidentiality/integrity impact when middleware is the sole gate.
- **Likelihood:** high for unpatched self-hosted apps; the exploit was widely published immediately after disclosure.

## Mitigations

### Primary Defenses

- [ ] **Upgrade Next.js now** to a fixed version for your major: 12.3.5 / 13.5.9 / 14.2.25 / 15.2.3 (or later). If on `< 11.1.4`, migrate to a supported major.
- [ ] **Never rely on middleware as the only authorization layer.** Enforce authz again at the page/Route Handler and, definitively, in the Data Access Layer (DAL) — the database/RLS boundary.
- [ ] **Strip `x-middleware-subrequest` at your proxy/WAF/CDN** for all inbound external requests as defense in depth (it is never legitimately set by clients).
- [ ] **Verify the session inside Server Components / Route Handlers / Server Actions**, not just in middleware. Treat middleware as UX (redirects), not security.
- [ ] **Push authorization to the data layer** (e.g., Supabase RLS) so a bypassed app-layer check still returns no data. See `28-supabase-rls`.
- [ ] **Audit your `config.matcher`** — confirm every sensitive path is actually matched.
- [ ] **When calling `NextResponse.next()`, pass the request** (`next({ request })`) to avoid the SSRF class (CVE-2025-57822).
- [ ] **Add detection** for inbound `x-middleware-subrequest` headers (alert/log; they signal an exploit attempt).

### Secure Code Patterns

**Do not let middleware be the gate.** Middleware is fine for redirecting users for a better UX, but the real check belongs where the data is accessed.

```typescript
// BAD: middleware is the ONLY thing protecting /dashboard.
// CVE-2025-29927 (or a matcher typo) bypasses this and serves the page.
import { NextResponse, type NextRequest } from 'next/server'
import { createServerClient } from '@supabase/ssr'

export async function middleware(req: NextRequest) {
  const supabase = createServerClient(/* ... */)
  const { data: { user } } = await supabase.auth.getUser()
  if (!user) return NextResponse.redirect(new URL('/login', req.url))
  return NextResponse.next() // page itself does NO auth check -> bypassable
}

export const config = { matcher: ['/dashboard/:path*'] }
```

```typescript
// GOOD: middleware refreshes the session (UX), and a Data Access Layer
// re-verifies auth on every protected page. The DAL is the real gate.

// lib/auth/dal.ts
import 'server-only' // throws if ever imported into a client bundle
import { cache } from 'react'
import { redirect } from 'next/navigation'
import { createServerClient } from '@supabase/ssr'

export const requireUser = cache(async () => {
  const supabase = createServerClient(/* cookies-based, per-request */)
  // getUser() re-validates the JWT with Supabase; do not trust getSession() alone.
  const { data: { user }, error } = await supabase.auth.getUser()
  if (error || !user) redirect('/login')
  return user
})
```

```typescript
// app/dashboard/page.tsx
import { requireUser } from '@/lib/auth/dal'

export default async function DashboardPage() {
  const user = await requireUser() // re-checked at the data layer, not just middleware
  // ...render private investing dashboard for `user`
  return <Dashboard userId={user.id} />
}
```

**Middleware should refresh, not authorize.** The `@supabase/ssr` pattern used in the investing app is correct *as long as* it only refreshes cookies:

```typescript
// GOOD: middleware ONLY refreshes the session token; authorization happens later.
import { type NextRequest } from 'next/server'
import { updateSession } from '@/lib/supabase/middleware'

export async function middleware(req: NextRequest) {
  // updateSession() reads/writes Supabase cookies and returns a response.
  // It does NOT decide access to data — RLS + the DAL do.
  return await updateSession(req)
}

export const config = {
  matcher: ['/((?!_next/static|_next/image|favicon.ico).*)'],
}
```

**Strip the spoofable header at the edge.** On Cloudflare (Pages/Workers) or any reverse proxy, remove the header before it reaches Next.js:

```javascript
// GOOD: Cloudflare Worker / proxy — drop the internal header from external traffic.
export default {
  async fetch(request, env) {
    const headers = new Headers(request.headers)
    headers.delete('x-middleware-subrequest') // never legitimate from a client
    return fetch(new Request(request, { headers }))
  },
}
```

nginx equivalent:

```nginx
# GOOD: nginx in front of self-hosted `next start`
location / {
    proxy_set_header x-middleware-subrequest "";  # clear spoofed header
    proxy_pass http://nextjs_upstream;
}
```

### Defense in Depth

Layer your checks so no single bypass is fatal:

1. **Edge/WAF** — strip `x-middleware-subrequest`; block obvious exploit signatures.
2. **Middleware** — session refresh and *soft* UX redirects only. Assume it can be skipped.
3. **Route/page layer** — `requireUser()` / role checks in every protected Server Component, Route Handler, and Server Action.
4. **Data Access Layer** — centralize all DB reads/writes through functions that take the authenticated user and authorize per resource.
5. **Database (RLS)** — Postgres Row Level Security so even a compromised app layer returns zero rows for unauthorized users. For the investing app: `scan_runs` (anon read only if `is_public=true`), `picks` gated via `scan_runs`, `user_profiles` keyed on `auth.uid() = id`. See `28-supabase-rls`.
6. **Service-role isolation** — the backend Worker uses the Supabase `service_role` key (which bypasses RLS) only behind timing-safe bearer auth; never ship that key or that pattern to the edge/middleware. See `37-api-keys-and-tokens` / `39-secrets-management` family.

The principle: middleware skipped == one layer gone, not all of them.

### Detection & Monitoring

- **Log and alert on inbound `x-middleware-subrequest`.** Legitimate external clients never send it; its presence is an exploit attempt or scanner. Do this at the WAF/proxy where you can see raw headers.
- **Dependency scanning** — `npm audit`, Dependabot/Renovate, or `osv-scanner` to catch Next.js advisories early. Pin and watch the `next` version.
- **Access-pattern anomalies** — unauthenticated 200s on `/admin`/`/dashboard` paths; spikes in requests carrying unusual internal headers.
- **Synthetic check** — a monitoring probe that hits a protected route with the spoofed header and asserts a 401/redirect, not a 200. Run it in CI and post-deploy.

## How to Apply

### Decision Checklist

- Is `next` >= the fixed version for your major (12.3.5 / 13.5.9 / 14.2.25 / 15.2.3)? If not, upgrade before anything else.
- Does any sensitive route depend on middleware *alone* for access control? If yes, add a DAL/page-level check.
- Is authorization enforced at the database (RLS) so an app-layer bypass leaks nothing?
- Does your proxy/WAF strip `x-middleware-subrequest` on external requests?
- Does middleware only *refresh/redirect*, or does it make real authz decisions it shouldn't?
- Do you call `NextResponse.next({ request })` (forwarding the request) to avoid the SSRF class?
- Is there a log/alert when the internal header arrives from outside?

### Common Mistakes

1. **Treating middleware as the authorization boundary.** It is the most common Next.js auth design and exactly what CVE-2025-29927 punishes. Middleware = UX redirects; authz = data layer.
2. **Upgrading but keeping middleware-only authz.** The patch closes one bug; the architectural weakness remains for the next one.
3. **Trusting `getSession()` instead of `getUser()`** in Supabase — `getSession()` reads the cookie without revalidating the JWT. Use `getUser()` for authorization decisions.
4. **Assuming Vercel/Netlify edge mitigation covers you everywhere.** It does not cover self-hosted, local, CI, or other CDNs (including Cloudflare). Patch the framework regardless.
5. **Matcher gaps.** A regex that silently fails to match `/admin` leaves it open with no error. Test the matcher against real protected paths.
6. **Calling `NextResponse.next()` without the request object**, forwarding attacker headers to origin (CVE-2025-57822).
7. **Trusting middleware-injected identity headers** (`x-user-id`) in downstream handlers without re-verifying — forgeable if middleware is skipped or the header is settable upstream.

### Integration with Other Topics

- `11-security-headers-csp` — middleware often sets CSP/HSTS; a skip strips them, so set critical headers at the platform/proxy too.
- `28-supabase-rls` — the real authorization backstop for the investing app; make RLS the layer that survives an app-layer bypass.
- `37-api-keys-and-tokens` / API-auth family — backend Worker bearer auth and timing-safe comparison; keep `service_role` (RLS-bypassing) keys off the edge.
- `43-cloudflare-workers-pages-security` (Cloudflare) — where to strip `x-middleware-subrequest` and run synthetic checks.
- `40-dependency-supply-chain` — scanning/pinning to catch Next.js advisories fast.
- `52-securing-vibecoded-checklist` — quick audit gate to ensure generated middleware isn't the sole authz layer.
- `17-nextjs-server-actions` / `18-nextjs-data-exposure-rsc` — Server Action CSRF/SSRF and the DAL + `server-only` patterns that complement this file.

## Resources

### Essential Reading

- Next.js Blog — "How to Think About Security in Next.js" (Server Components, Actions, taint, DAL guidance).
- Next.js docs — Authentication guide (middleware-as-UX vs. DAL-as-authz).
- OWASP Top 10:2021 — A01 Broken Access Control.
- CWE-285 Improper Authorization; CWE-639 Authorization Bypass Through User-Controlled Key.

### Online Resources

- NVD — https://nvd.nist.gov/vuln/detail/CVE-2025-29927
- GitHub Advisory for CVE-2025-29927 (affected/fixed version matrix and remediation).
- Next.js release notes for 12.3.5 / 13.5.9 / 14.2.25 / 15.2.3.
- Next.js docs — `next.config.js` middleware and matcher reference.

### Practice Exercises

1. **Reproduce safely.** On a throwaway app pinned to a vulnerable `next` version with a middleware-only `/admin` redirect, send the spoofed `x-middleware-subrequest` request and confirm the bypass. Then upgrade and confirm the redirect returns.
2. **Refactor to DAL.** Move an existing middleware auth check into a `requireUser()` DAL function guarded by `server-only`; verify each protected page calls it.
3. **Add RLS backstop.** For a Supabase-backed table, write a policy so that even calling the page without auth returns zero rows; prove it by querying with the anon key.
4. **Edge strip + monitor.** Add a proxy/Worker rule that deletes `x-middleware-subrequest` and logs its presence; write a synthetic test asserting a protected route returns 401/redirect (not 200) when the header is spoofed.
5. **Matcher audit.** Write a test that enumerates your protected paths and asserts each is matched by `config.matcher`.
