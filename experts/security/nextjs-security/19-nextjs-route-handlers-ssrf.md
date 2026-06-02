# Next.js Route Handlers, SSRF & Open Redirect

> **Category**: nextjs-security · **Stack**: Next.js · **OWASP/CWE**: OWASP A01 (Broken Access Control), A10:2021 SSRF · CWE-918 (SSRF), CWE-601 (Open Redirect), CWE-285 (Improper Authorization) · **Severity**: High · **Investing-relevance**: Route handlers that proxy external market-data APIs or follow user-supplied URLs can be abused to reach internal services (Cloudflare metadata, Supabase, the Hono worker) or leak the `service_role` key path.

## Profile

### What It Is

A **Route Handler** (`app/api/**/route.ts` in the App Router) is a server-side HTTP endpoint. It runs with full server privileges: it can read secrets, call `fetch` to arbitrary hosts, and read/write your database. Three classic flaws cluster here:

- **Broken authorization** — the handler trusts middleware or a header instead of re-checking identity and entitlements at the data layer.
- **Server-Side Request Forgery (SSRF)** — the handler does `fetch(userControlledUrl)` (or passes a user URL to `next/image`), letting an attacker make your server issue requests to internal hosts.
- **Open Redirect** — the handler returns `NextResponse.redirect(userControlledUrl)` to an attacker-chosen external site, enabling phishing and OAuth token theft.

These are distinct bugs but they co-occur because route handlers are where untrusted input meets privileged server actions.

### Why It Matters (impact / blast radius)

- **SSRF on edge/cloud** is high impact: a server-side `fetch` can hit cloud metadata endpoints, internal-only services, or `localhost` admin panels the public can't reach. On platforms with link-local metadata this can mean credential theft and full account takeover. On Cloudflare Workers/Pages the classic `169.254.169.254` metadata vector is not present, but internal Worker-to-Worker, Supabase, and private-network reachability still make SSRF dangerous.
- **Open redirect** turns your trusted domain into a phishing springboard and is a frequent ingredient in **OAuth/OIDC token theft** (attacker registers a `redirect_uri` that bounces through your open redirect).
- **Broken authz** in a handler exposes data or actions directly. If middleware was your only gate, a single bypass (see CVE-2025-29927) exposes every route.

### Where It Appears (affected stacks/components)

- `app/api/**/route.ts` handlers that `fetch` a URL derived from query/body/headers (webhooks, link previews, avatar/image proxies, "import from URL", server-side OAuth callbacks).
- **`next/image` optimization** (`/_next/image?url=...`) — the optimizer fetches the `url` server-side; weak `remotePatterns` turns it into an SSRF/abuse vector.
- Redirect helpers (`redirect()`, `NextResponse.redirect()`) fed by `?next=`, `?returnTo=`, `?callbackUrl=`.
- **Server Actions** that perform relative redirects (SSRF via `Host` header on self-hosted — CVE-2024-34351).
- CORS configuration in route handlers (manually setting `Access-Control-Allow-Origin`).

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10:2021** A01 Broken Access Control, A10 SSRF, A05 Security Misconfiguration. **OWASP Top 10:2025 (finalized)** folds SSRF into A01 Broken Access Control.
- **CWE-918** SSRF, **CWE-601** Open Redirect, **CWE-285** Improper Authorization, **CWE-352** CSRF (CORS misconfig adjacency).
- CVEs: **CVE-2025-29927** (middleware authz bypass), **CVE-2024-34351** (Server Actions SSRF), **CVE-2025-57822** (middleware SSRF).

## Attack Surface & Techniques

### Attack Vectors

1. **Direct SSRF via fetch** — `GET /api/preview?url=http://169.254.169.254/...` or `?url=http://localhost:8787/admin`. The server fetches and returns/acts on the response.
2. **Redirect-based SSRF bypass** — attacker supplies an allow-listed host that 30x-redirects to an internal target; naive validation checks only the first URL.
3. **DNS rebinding / TOCTOU** — validation resolves a hostname to a public IP, then `fetch` re-resolves to `127.0.0.1`. Validate at connect time, not just parse time.
4. **`next/image` abuse** — overly broad `remotePatterns` (e.g. `hostname: '**'`) lets attackers proxy arbitrary URLs through `/_next/image`, causing SSRF-style fetches and bandwidth/cost abuse.
5. **Open redirect** — `GET /login?next=https://evil.tld` followed by `redirect(next)`; or protocol-relative `//evil.tld`, backslash tricks `https:/\evil.tld`, and `\/\/evil.tld`.
6. **Authz bypass** — relying on middleware alone; spoofing `x-middleware-subrequest` (CVE-2025-29927) skips middleware entirely.
7. **CORS misconfiguration** — reflecting the `Origin` header into `Access-Control-Allow-Origin` together with `Access-Control-Allow-Credentials: true`, exposing authenticated responses to any site.

### Real-World Examples / CVEs

- **CVE-2025-29927** — Authorization bypass via a spoofed internal `x-middleware-subrequest` header that makes Next.js skip middleware entirely (CVSS 9.1, CWE-285). **Fixed: 12.3.5 / 13.5.9 / 14.2.25 / 15.2.3** (`<11.1.4` has no fix). Risk is highest for self-hosted `next start` / `output: standalone`; Vercel and Netlify mitigated at their edge. Lesson: never make middleware your sole authz gate.
- **CVE-2024-34351** — Server Actions SSRF via the `Host` header on relative redirects, self-hosted only (CVSS 7.5, CWE-918). **Fixed: 14.1.1.**
- **CVE-2025-57822** — Middleware SSRF when `next()` is called without passing the request, so user-controlled headers get forwarded upstream (CWE-918). **Fixed: 14.2.32 / 15.4.7.** Always pass the request: `NextResponse.next({ request })`.

### Threat Model (who, what, severity)

- **Who**: unauthenticated internet attackers (open redirect, public route SSRF), low-priv authenticated users (authz escalation), and automated scanners probing `/_next/image` and `/api/*`.
- **What**: reach internal/cloud services, exfiltrate secrets or internal responses, phish via your domain, steal OAuth tokens, or read/modify data behind a broken authz check.
- **Severity**: **High to Critical**. SSRF to a metadata/credential endpoint or an authz bypass on a write endpoint is Critical; open redirect alone is Medium but commonly chains into account takeover.

## Mitigations

### Primary Defenses

- [ ] **Re-check authz inside every route handler** at the Data Access Layer — never rely on middleware alone (CVE-2025-29927). Verify the session and the specific resource entitlement.
- [ ] **Never `fetch` a raw user-supplied URL.** Use an **allow-list of exact hostnames** (not substring/suffix matches), require `https:`, and reject everything else by default.
- [ ] **Block internal targets**: reject `localhost`, `127.0.0.0/8`, `169.254.0.0/16`, `10/8`, `172.16/12`, `192.168/16`, `::1`, `fc00::/7`, and `*.internal`. Validate the **resolved IP**, not just the hostname.
- [ ] **Disable redirect following** on server-side fetch for untrusted URLs (`redirect: 'manual'`) or re-validate each hop to defeat redirect-based SSRF.
- [ ] **Validate redirects** with a path/host allow-list. Prefer **relative, internal-only** redirect targets (must start with a single `/`, not `//` or `/\`).
- [ ] **Harden `next/image` `remotePatterns`** to specific hostnames and protocols; never use `hostname: '**'` in production.
- [ ] **Lock down CORS**: explicit origin allow-list, never reflect `Origin` while allowing credentials, never use `*` with credentials.
- [ ] **Upgrade Next.js** to a patched release (≥ 15.2.3 / 14.2.25 line, and ≥ 14.2.32 / 15.4.7 for CVE-2025-57822) and strip `x-middleware-subrequest` at your proxy/WAF.

### Secure Code Patterns

**Authorization in the handler (not just middleware):**

```typescript
// BAD: handler assumes middleware already authenticated/authorized the request.
// A middleware bypass (CVE-2025-29927) or a missing matcher exposes this directly.
export async function GET(req: Request) {
  const userId = req.headers.get('x-user-id'); // attacker-controllable
  const scan = await db.scanRuns.findById(getId(req));
  return Response.json(scan);
}
```

```typescript
// GOOD: re-verify the session and the specific entitlement at the data layer.
import { createClient } from '@/lib/supabase/server';

export async function GET(req: Request, { params }: { params: { id: string } }) {
  const supabase = await createClient();
  const { data: { user } } = await supabase.auth.getUser(); // verifies the JWT
  if (!user) return new Response('Unauthorized', { status: 401 });

  // RLS still applies; this query is also scoped to what the user may read.
  const { data, error } = await supabase
    .from('scan_runs')
    .select('*')
    .eq('id', params.id)
    .maybeSingle();

  if (error || !data) return new Response('Not found', { status: 404 });
  return Response.json(data);
}
```

**SSRF-safe server-side fetch:**

```typescript
// BAD: proxies whatever URL the caller supplies — classic SSRF.
export async function GET(req: Request) {
  const url = new URL(req.url).searchParams.get('url')!;
  const upstream = await fetch(url);                 // can hit internal hosts
  return new Response(await upstream.text());
}
```

```typescript
// GOOD: allow-list exact hosts, force https, block private IPs, no redirects.
import { lookup } from 'node:dns/promises';
import { isIP } from 'node:net';

const ALLOWED_HOSTS = new Set(['api.stockpickers.app', 'data.sec.gov']);

function isPrivateIp(ip: string): boolean {
  if (ip === '::1' || ip.startsWith('fc') || ip.startsWith('fd')) return true;
  const o = ip.split('.').map(Number);
  if (o.length !== 4) return false;
  return (
    o[0] === 10 ||
    o[0] === 127 ||
    (o[0] === 169 && o[1] === 254) ||                // link-local / metadata
    (o[0] === 172 && o[1] >= 16 && o[1] <= 31) ||
    (o[0] === 192 && o[1] === 168) ||
    o[0] === 0
  );
}

export async function GET(req: Request) {
  const raw = new URL(req.url).searchParams.get('url');
  if (!raw) return new Response('Missing url', { status: 400 });

  let target: URL;
  try { target = new URL(raw); } catch { return new Response('Bad url', { status: 400 }); }

  if (target.protocol !== 'https:') return new Response('https only', { status: 400 });
  if (!ALLOWED_HOSTS.has(target.hostname)) return new Response('Host not allowed', { status: 403 });

  // Validate the *resolved* IP (defeats DNS-based bypass for non-allowlisted records).
  const host = target.hostname;
  const resolved = isIP(host) ? host : (await lookup(host)).address;
  if (isPrivateIp(resolved)) return new Response('Blocked target', { status: 403 });

  const upstream = await fetch(target, {
    redirect: 'manual',                              // do not auto-follow into internal hosts
    signal: AbortSignal.timeout(5000),
    headers: { accept: 'application/json' },         // do NOT forward client headers/cookies
  });
  return new Response(await upstream.text(), {
    status: upstream.status,
    headers: { 'content-type': upstream.headers.get('content-type') ?? 'text/plain' },
  });
}
```

> On Cloudflare Workers (the `investing` edge runtime), `node:dns` is unavailable. There, rely on a strict hostname allow-list plus `redirect: 'manual'`, and let the platform's network policy / per-Worker bindings restrict reachability. Treat any URL you cannot pin to a known host as untrusted.

**Open-redirect-safe redirect:**

```typescript
// BAD: bounces the user wherever ?next points.
import { NextResponse } from 'next/server';
export function GET(req: Request) {
  const next = new URL(req.url).searchParams.get('next') ?? '/';
  return NextResponse.redirect(next);               // ?next=https://evil.tld
}
```

```typescript
// GOOD: only allow internal, single-leading-slash paths.
import { NextResponse } from 'next/server';

function safePath(input: string | null): string {
  const fallback = '/dashboard';
  if (!input) return fallback;
  // Reject protocol-relative (//host), backslash tricks (/\host), and absolute URLs.
  if (!input.startsWith('/') || input.startsWith('//') || input.startsWith('/\\')) return fallback;
  return input;
}

export function GET(req: Request) {
  const url = new URL(req.url);
  const dest = safePath(url.searchParams.get('next'));
  return NextResponse.redirect(new URL(dest, url.origin)); // resolved against our own origin
}
```

**`next/image` remotePatterns hardening:**

```typescript
// BAD: wide-open optimizer — SSRF + bandwidth/cost abuse via /_next/image?url=...
// next.config.ts
const config = {
  images: { remotePatterns: [{ protocol: 'https', hostname: '**' }] }, // never do this
};
```

```typescript
// GOOD: pin to exact hostnames (and paths) you actually serve images from.
// next.config.ts
const config = {
  images: {
    remotePatterns: [
      { protocol: 'https', hostname: 'cdn.stockpickers.app', pathname: '/assets/**' },
      { protocol: 'https', hostname: 'lh3.googleusercontent.com' }, // Google avatar
    ],
  },
};
```

**CORS in a route handler:**

```typescript
// BAD: reflects Origin AND allows credentials — any site can read authed responses.
export function GET(req: Request) {
  const origin = req.headers.get('origin') ?? '*';
  return Response.json(data, {
    headers: {
      'Access-Control-Allow-Origin': origin,
      'Access-Control-Allow-Credentials': 'true',
    },
  });
}
```

```typescript
// GOOD: explicit allow-list; reflect only known origins; no wildcard with credentials.
const ALLOWED_ORIGINS = new Set([
  'https://stockpickers.app',
  'https://www.stockpickers.app',
]);

export function GET(req: Request) {
  const origin = req.headers.get('origin');
  const headers = new Headers({ 'content-type': 'application/json', vary: 'Origin' });
  if (origin && ALLOWED_ORIGINS.has(origin)) {
    headers.set('Access-Control-Allow-Origin', origin);
    headers.set('Access-Control-Allow-Credentials', 'true');
  }
  return new Response(JSON.stringify(data), { headers });
}
```

### Defense in Depth

- **React Taint API** (`experimental_taintObjectReference`, `experimental_taintUniqueValue` from `'react'`, enabled via `experimental.taint: true`) to mark secrets/internal objects so they can't slip into responses. Defensive only — not a substitute for allow-listing.
- **Egress controls**: where the platform supports it, restrict outbound network from the function (per-binding service bindings on Workers, VPC/egress firewall elsewhere) so even an SSRF can't reach internal subnets.
- **Strip `x-middleware-subrequest`** and other internal headers at the proxy/WAF.
- **Server Actions origin check** (`serverActions.allowedOrigins`) stays at same-origin by default; widen deliberately, not reflexively.
- **Timeouts and response-size caps** on every server-side fetch to bound SSRF/DoS impact.

### Detection & Monitoring

- Log every outbound `fetch` target host from route handlers; alert on requests to private IP ranges, `*.internal`, or non-allow-listed hosts.
- Monitor `/_next/image` for high-cardinality `url` values and traffic to unexpected upstreams.
- Track 30x responses from `/api/*` redirect endpoints whose `Location` is an external host.
- Add **integration tests** that assert internal/private URLs are rejected and that redirects to external origins fall back to a safe path (negative tests, not just happy path).
- Keep a Next.js version check in CI to fail the build below patched releases.

## How to Apply

### Decision Checklist

- Does this handler perform a privileged action or return non-public data? → **Re-verify session + entitlement here**, regardless of middleware.
- Does it `fetch` a URL that any user input can influence (query, body, header, webhook payload)? → **Allow-list host + protocol, block private IPs, `redirect: 'manual'`, timeout.**
- Does it redirect using user input? → **Force relative, single-leading-slash internal paths.**
- Do you load remote images? → **Pin `remotePatterns` to exact hostnames.**
- Do you set CORS headers manually? → **Explicit origin allow-list; never `*` + credentials; add `Vary: Origin`.**
- Self-hosting `next start` / `output: standalone`? → **Confirm you're on a patched version and stripping `x-middleware-subrequest`.**

### Common Mistakes

1. **Treating middleware as authorization.** Middleware is for routing/redirects; do real authz in the handler/DAL.
2. **Suffix/substring host checks** (`url.includes('stockpickers.app')`) — bypassed by `stockpickers.app.evil.tld`. Compare exact hostnames.
3. **Validating the parsed URL but following redirects** — the allow-listed host 302s to `localhost`. Use `redirect: 'manual'`.
4. **Forwarding client headers/cookies** to the upstream in a proxy handler, leaking session tokens or enabling SSRF with the user's auth.
5. **Allowing `//evil.tld` or `/\evil.tld`** through a redirect because the check was only `startsWith('/')`.
6. **`hostname: '**'` in `remotePatterns`** "to make images work" — turns the optimizer into an open proxy.
7. **Reflecting `Origin` into `Access-Control-Allow-Origin` with credentials**, defeating the same-origin policy for authenticated data.
8. **Putting secrets in `NEXT_PUBLIC_*`** referenced from a handler — those are inlined into the client bundle; use `server-only` modules instead.

### Integration with Other Topics

- **15-nextjs-threat-model** — where this fits in the Next.js threat model.
- **16-nextjs-middleware-authz** — why middleware alone is insufficient (CVE-2025-29927) and how the DAL pattern complements handlers.
- **17-nextjs-server-actions** — Server Actions CSRF/SSRF (CVE-2024-34351) and `allowedOrigins`.
- **18-nextjs-data-exposure** — `NEXT_PUBLIC_*` leakage, `server-only`, and the Taint API.
- **11-security-headers-csp** — CSP/`frame-ancestors` reduce the payoff of an open redirect/clickjacking chain.
- **46-cors-and-network / 09-csrf** — canonical CORS and CSRF patterns reused by route handlers.
- **34-owasp-api-top-10** — API-specific risk taxonomy (broken authz, SSRF) that route handlers must address.
- **28-supabase-rls** — RLS as the backstop when a handler query is reached via broken authz; never bypass it with `service_role` in user-facing handlers.
- **43-cloudflare-edge-security** — egress/network controls and metadata-endpoint considerations on Workers/Pages.
- **52-securing-vibecoded-checklist** — quick audit pass for AI-generated route handlers.

## Resources

### Essential Reading

- OWASP Top 10:2021 A10 SSRF and the SSRF Prevention Cheat Sheet.
- OWASP Unvalidated Redirects and Forwards Cheat Sheet (open redirect).
- Next.js security guide: "How to Think About Security in Next.js" (Server Components & Actions).
- Next.js docs: Route Handlers, `next.config` `images.remotePatterns`, and the Taint config reference.

### Online Resources

- https://nvd.nist.gov/vuln/detail/CVE-2025-29927
- https://github.com/advisories/GHSA-fr5h-rqp8-mj6g (CVE-2024-34351)
- https://nextjs.org/blog/security-nextjs-server-components-actions
- https://nextjs.org/docs/app/api-reference/config/next-config-js/taint
- https://owasp.org/Top10/2025/ (finalized; SSRF consolidated into A01)

### Practice Exercises

1. Build a `GET /api/preview` handler, then write tests proving `?url=http://169.254.169.254/`, `?url=http://localhost`, and an allow-listed host that 302-redirects to `localhost` are all rejected.
2. Implement a `safePath` redirect helper and fuzz it with `//evil.tld`, `/\evil.tld`, `https:/\evil.tld`, and `%2f%2fevil.tld` — confirm each falls back to a safe internal path.
3. Tighten a deliberately wide `remotePatterns: [{ hostname: '**' }]` down to exact hosts and verify `/_next/image` rejects an off-list URL with a 400.
4. Add a route handler that returns user data, then write a failing test asserting it returns 401 when called without a valid Supabase session — fix it by adding `auth.getUser()` checks.
5. Audit a CORS handler: prove that an unknown `Origin` receives no `Access-Control-Allow-Origin` and that credentials are never paired with `*`.
