# CORS & Network Security

> **Category**: cloud-edge-security · **Stack**: Cloud · **OWASP/CWE**: CWE-346 (Origin Validation Error), CWE-942 (Permissive Cross-domain Policy with Untrusted Domains), CWE-352 (CSRF, adjacent), OWASP A05:2021 (Security Misconfiguration) / A02:2025 (Security Misconfiguration) · **Severity**: High · **Investing-relevance**: The Hono Worker at `api.stockpickers.app` builds its CORS allow-list from env and uses `service_role` for writes — a reflected-Origin bug there would let any site read authenticated Supabase-backed responses on behalf of a logged-in user.

## Profile

### What It Is

The **Same-Origin Policy (SOP)** is the browser's foundational isolation boundary: script on `https://app.example.com` cannot read responses from `https://api.other.com`. **CORS (Cross-Origin Resource Sharing)** is the controlled, server-driven mechanism for *relaxing* SOP — the server decides, via `Access-Control-*` response headers, which foreign origins may read its responses and whether credentials (cookies, `Authorization`, TLS client certs) are allowed.

The critical mental model: **CORS protects the *reader*, not the *resource*.** It does not stop a request from being *sent* (the server still executes it). It controls whether the browser will let the *calling page* read the *response*. Disabling or misconfiguring CORS therefore does not "open a hole" the way a missing auth check does — it removes a browser-enforced read barrier around responses the victim's browser already has access to (because it sent their cookies).

An origin is the triple `(scheme, host, port)`. The browser classifies requests as:

- **Simple requests** — `GET`/`HEAD`/`POST` with only CORS-safelisted headers and a safelisted `Content-Type` (`text/plain`, `application/x-www-form-urlencoded`, `multipart/form-data`). Sent directly; no preflight.
- **Non-simple requests** — anything else (`PUT`/`DELETE`/`PATCH`, custom headers like `Authorization` or `X-Requested-With`, `Content-Type: application/json`). The browser sends a **preflight** `OPTIONS` first and only proceeds if the preflight is approved.

CORS sits alongside the broader topic of **network security**: origin validation, network segmentation, **Private Network Access (PNA)** (the spec, formerly "CORS-RFC1918," that gates public sites from silently probing `localhost`/RFC1918 ranges), and the principle that browser-side controls are necessary but never sufficient.

### Why It Matters (impact / blast radius)

A permissive CORS policy on an authenticated API is a **cross-origin account-takeover primitive**. If `evil.com` can read responses from `api.yourbank.com` while the victim's session cookie or bearer token is attached, the attacker exfiltrates account data, CSRF tokens, balances, API keys, or PII — silently, from any page the victim visits.

The blast radius depends on two toggles:

- **`Access-Control-Allow-Credentials: true`** turns a "data is public anyway" relaxation into a "data behind the victim's auth" disaster. With credentials allowed, the attacker reads *the victim's* authenticated view.
- **A dynamic / reflected `Access-Control-Allow-Origin`** (echoing whatever `Origin` the request carried) means *every* origin is trusted, including the attacker's. Combined with credentials, this is full cross-origin read of authenticated content.

For an edge-deployed app like the investing stack, the Worker holds the Supabase `service_role` key (RLS-bypassing). A CORS misconfig there does not leak the key, but it lets a malicious page read any JSON the Worker returns to an authenticated browser — including data the service role assembled across users.

### Where It Appears (affected stacks/components)

- **API gateways / edge functions** — Cloudflare Workers + Hono `cors()` middleware, API Gateway, Lambda@Edge, nginx `add_header`.
- **Frameworks** — Express `cors`, Flask-CORS, Django `corsheaders`, Spring `@CrossOrigin`, Next.js route handlers / middleware setting headers manually.
- **Object/CDN storage** — S3/R2/GCS bucket CORS configs (often set to `*` "to make it work").
- **Reverse proxies / WAFs** that inject or strip `Access-Control-*` headers.
- **Internal services** reachable from the browser via PNA (dev servers, routers, printers, `localhost` admin panels).
- **WebSockets** — `Sec-WebSocket` handshakes are *not* governed by CORS; they need explicit `Origin` checks (Cross-Site WebSocket Hijacking).

### Key References (OWASP/CWE/CVE IDs)

- **CWE-346** — Origin Validation Error (the precise mapping for reflected / missing Origin checks).
- **CWE-942** — Permissive Cross-domain Security Policy with Untrusted Domains (parents: CWE-183, CWE-863, CWE-923).
- **CWE-352** — CSRF (adjacent; lax CORS can weaken token-based CSRF defenses).
- **OWASP Top 10 2021 A05** — Security Misconfiguration. In the **finalized 2025 release** (published November 2025), Security Misconfiguration moves up to **A02**.
- **PortSwigger Web Security Academy** — CORS labs and methodology.
- **Fetch Standard** (WHATWG) — the normative CORS spec; **Private Network Access** draft for RFC1918 gating.

## Attack Surface & Techniques

### Attack Vectors

1. **Origin reflection + credentials.** Server echoes the request `Origin` into `Access-Control-Allow-Origin` and sets `Allow-Credentials: true`. Any origin is trusted; `evil.com` reads the victim's authenticated responses.
2. **Wildcard with credentials.** `Allow-Origin: *` plus `Allow-Credentials: true`. Browsers *block* this combination — but developers "fix" it by switching to reflection (vector 1), which is worse.
3. **Sloppy allow-list matching.** Validating with `endsWith('example.com')` matches `evil-example.com` and `notexample.com`. `startsWith('https://example.com')` matches `https://example.com.evil.com`. `includes('example.com')` matches `https://example.com.attacker.net`.
4. **Trusting the `null` origin.** Sandboxed iframes, `data:`/`file:` documents, and some redirects send `Origin: null`. Allow-listing `null` lets an attacker forge it via `<iframe sandbox>`.
5. **Subdomain / wildcard trust abuse.** Trusting `*.example.com` (or a CDN bucket origin) when one subdomain has an XSS or is attacker-controlled (dangling DNS, user-content subdomain).
6. **Insecure scheme trust.** Allow-listing `http://` origins enables an active network MITM to inject a trusted origin.
7. **Preflight over-permissiveness.** Returning `Allow-Methods: *` / `Allow-Headers: *` with a long `Access-Control-Max-Age` lets attackers cache broad permission and use unexpected verbs/headers.
8. **Private Network Access abuse.** A public page scanning the victim's `localhost`/`192.168.x.x` (routers, dev servers, Kubernetes dashboards) when PNA is not enforced.
9. **Cross-Site WebSocket Hijacking (CSWSH).** WS handshakes ignore CORS; a server that doesn't validate `Origin` on upgrade can be hijacked cross-site.

### Real-World Examples / CVEs

- **Origin reflection is endemic.** Surveys of major sites have repeatedly found APIs that reflect arbitrary origins with credentials enabled — the canonical "CORS misconfiguration" class documented by PortSwigger and countless bug-bounty writeups (account takeover via reflected `Origin` + `withCredentials`). This is a *configuration* class (CWE-346/942), not a single CVE.
- **CVE-2025-6087** (CVSS 7.8, HIGH) — SSRF via the `/_next/image` optimizer in `@opennextjs/cloudflare` < 1.3.0 and `create-cloudflare` (c3) < 2.49.3; **fixed in 1.3.0 / 2.49.3**. Not CORS per se, but the same "edge endpoint trusts attacker-influenced input to reach internal/foreign hosts" failure mode that good network segmentation and origin/host allow-listing defend against.
- **Cloudflare/Wrangler dev-server advisories (2023)** — GHSA-cfph-4qqh-w828 and GHSA-8c93-4hch-xgxp (arbitrary local file read / path traversal in the dev server). **Miniflare SSRF** — GHSA-fwvg-2739-22v7 (2023). These reinforce that *local* dev surfaces are reachable network targets, exactly what PNA exists to gate.
- **Library default-permissive footguns.** Many `cors` middleware setups default to `origin: true` (reflect any origin). Safe when no credentials/cookies are in play; dangerous the moment auth is added later. The bug ships when someone enables credentials without revisiting the origin policy.

> Do not cite version-specific CVE numbers you are unsure about. For the configuration-class issues above, the correct mapping is the **CWE**, not a fabricated CVE.

### Threat Model (who, what, severity)

- **Who:** Any web attacker who can get a victim to visit a page (malvertising, phishing link, compromised third-party script). No network position required for credentialed-CORS abuse.
- **What:** Reflected/over-broad origin trust → cross-origin read of authenticated responses; PNA gaps → internal network scanning from the browser; CSWSH → real-time data theft.
- **Severity:** **High → Critical** when `Allow-Credentials: true` is combined with dynamic/over-broad origins on an authenticated API. **Low** when the data is genuinely public and credentials are disabled (`*` is fine there).
- **Prerequisite that turns Low into Critical:** auth-bearing cookies *or* a bearer token that the browser auto-attaches, plus a relaxed origin policy.

## Mitigations

### Primary Defenses

- [ ] **Maintain a strict, exact-match origin allow-list** (full origin string incl. scheme and port), sourced from config/env — never reflect arbitrary `Origin`.
- [ ] **Never combine `Access-Control-Allow-Origin: *` with `Allow-Credentials: true`** — and never "work around" the browser block by reflecting the origin instead.
- [ ] **Only enable `Allow-Credentials: true` when you actually need cookies/bearer cross-origin** — and then the origin MUST be a specific value, never `*`, never reflected unchecked.
- [ ] **Reject `Origin: null`** unless you have a deliberate, audited reason (you almost never do).
- [ ] **Allow only `https://` origins**; drop `http://` from any production allow-list.
- [ ] **Scope preflight responses** — return only the methods and headers you support; avoid `Allow-Methods: *` / `Allow-Headers: *`; keep `Access-Control-Max-Age` modest while iterating.
- [ ] **Enforce Private Network Access** — public sites must not reach `localhost`/RFC1918 without the PNA preflight being honored by internal services.
- [ ] **Validate `Origin` on WebSocket upgrades** (CORS does not cover them).
- [ ] **Add `Vary: Origin`** whenever the ACAO header is dynamic, so caches don't serve one origin's permission to another.
- [ ] **Keep CSRF defenses independent of CORS** (SameSite cookies, anti-CSRF tokens) — CORS is not a CSRF control.

### Secure Code Patterns

Exact-match allow-list in a Cloudflare Worker (Hono) — the investing API pattern:

```typescript
// GOOD — strict allow-list from env, exact match, credentials only for known origins
import { Hono } from 'hono'
import { cors } from 'hono/cors'

type Env = { ALLOWED_ORIGINS: string } // e.g. "https://stockpickers.app,https://www.stockpickers.app"

const app = new Hono<{ Bindings: Env }>()

app.use('/api/*', async (c, next) => {
  const allowList = c.env.ALLOWED_ORIGINS.split(',').map((s) => s.trim())
  return cors({
    // hono passes the request Origin; return it ONLY if it's an exact allow-list member, else null
    origin: (origin) => (allowList.includes(origin) ? origin : null),
    allowMethods: ['GET', 'POST', 'OPTIONS'],
    allowHeaders: ['Content-Type', 'Authorization'],
    credentials: true,
    maxAge: 600,
  })(c, next)
})
```

```typescript
// BAD — reflects any origin AND allows credentials => cross-origin account takeover
app.use('/api/*', cors({
  origin: (origin) => origin,        // echoes whatever the attacker sends
  credentials: true,                 // ...with the victim's cookies/bearer attached
}))
```

Origin validation done right vs. the classic substring bug:

```typescript
// BAD — substring checks are bypassable
function isAllowed(origin: string): boolean {
  return origin.endsWith('example.com')        // matches evil-example.com
      || origin.startsWith('https://app.example.com') // matches https://app.example.com.evil.com
      || origin.includes('example.com')        // matches https://example.com.attacker.net
}
```

```typescript
// GOOD — exact match against a frozen Set; parse and compare the full origin
const ALLOWED = new Set([
  'https://stockpickers.app',
  'https://www.stockpickers.app',
])

function isAllowed(origin: string | null): boolean {
  if (!origin) return false            // reject missing / null origin
  try {
    const u = new URL(origin)
    if (u.protocol !== 'https:') return false
    return ALLOWED.has(u.origin)        // u.origin == scheme://host[:port], no path/garbage
  } catch {
    return false
  }
}
```

Next.js route handler (App Router) setting CORS without a library:

```typescript
// GOOD — app/api/data/route.ts: validate origin, set Vary, scope preflight
const ALLOWED = new Set(['https://stockpickers.app'])

function corsHeaders(origin: string | null) {
  const h = new Headers({ Vary: 'Origin' })
  if (origin && ALLOWED.has(origin)) {
    h.set('Access-Control-Allow-Origin', origin)
    h.set('Access-Control-Allow-Credentials', 'true')
  }
  return h
}

export async function OPTIONS(req: Request) {
  const h = corsHeaders(req.headers.get('origin'))
  h.set('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
  h.set('Access-Control-Allow-Headers', 'Content-Type, Authorization')
  h.set('Access-Control-Max-Age', '600')
  return new Response(null, { status: 204, headers: h })
}

export async function GET(req: Request) {
  const h = corsHeaders(req.headers.get('origin'))
  return Response.json({ ok: true }, { headers: h })
}
```

Cloudflare R2 / S3 bucket CORS — scope it, don't `*` it:

```json
// GOOD — bucket CORS limited to known origins and methods (no wildcard for credentialed reads)
[
  {
    "AllowedOrigins": ["https://stockpickers.app"],
    "AllowedMethods": ["GET", "HEAD"],
    "AllowedHeaders": ["Range", "Content-Type"],
    "MaxAgeSeconds": 3600
  }
]
```

### Defense in Depth

- **Auth before CORS.** CORS is the *last* line, not the first. Every endpoint still needs real authentication/authorization; the investing Worker's timing-safe bearer check (`src/services/auth.ts`) and Supabase RLS must hold regardless of any origin policy.
- **SameSite cookies** (`Lax`/`Strict`) and anti-CSRF tokens — independent of CORS, they blunt cross-site request forgery even if CORS is misconfigured.
- **Network segmentation.** Keep internal/admin surfaces off the public internet (private VPC, Cloudflare Tunnel/Access, mTLS), so a CORS or SSRF slip doesn't reach a database or dashboard. Edge runtimes (workerd) have no filesystem, which already shrinks the local attack surface.
- **Egress allow-listing on the server** — restrict outbound fetch targets so an SSRF-style bug (cf. CVE-2025-6087) cannot pivot to internal hosts/metadata endpoints.
- **Security headers** — pair CORS with a strong CSP, `Cross-Origin-Resource-Policy`, and `Cross-Origin-Opener-Policy` (see 11-security-headers-csp).

### Detection & Monitoring

- **Automated CORS scanning** — run a CORS misconfig scanner (or Burp/ZAP active scan) in CI against staging: send forged `Origin` (`evil.com`, `null`, `https://app.example.com.evil.com`, `http://...`) and assert the response does **not** reflect them with credentials.
- **Header assertions in tests** — unit/integration tests that fail the build if `Access-Control-Allow-Origin` ever equals `*` while `Allow-Credentials: true`, or reflects an off-list origin.
- **Log preflight anomalies** — spikes of `OPTIONS` from unexpected origins, or `Origin` values not on the allow-list, can indicate probing.
- **Cloudflare WAF custom rule** — block/log requests whose `Origin` header is present but not in the allow-list at the edge, before they reach the Worker (see 45-waf-ddos-bot).
- **PNA monitoring** — alert on internal services receiving cross-origin preflights from public origins.

## How to Apply

### Decision Checklist

1. **Does this endpoint return data tied to the user's auth (cookies / bearer)?** If yes → credentials are in play → origins MUST be an exact allow-list, `*` is forbidden.
2. **Is the data fully public and credential-free?** If yes → `Access-Control-Allow-Origin: *` with `Allow-Credentials` *absent* is fine and simplest.
3. **Do I need cross-origin cookies at all?** Often you can use a bearer token from a same-origin BFF instead and avoid credentialed CORS entirely.
4. **Where does the allow-list live?** Config/env, reviewed in code review — not hardcoded inline, not derived by string matching.
5. **Am I validating the *full* origin** (scheme+host+port, exact match), and rejecting `null`, `http://`, and substrings?
6. **Is `Vary: Origin` set** wherever ACAO is dynamic?
7. **Is preflight scoped** to real methods/headers, and is `Max-Age` sane?
8. **Are internal/dev surfaces gated by PNA / segmentation**, not just "behind a CORS header"?
9. **Do WebSocket upgrades validate `Origin`** explicitly?

### Common Mistakes

1. **Reflecting the request `Origin` with credentials enabled** — the single most common and most severe CORS bug (CWE-346).
2. **Believing CORS protects the *server*.** It protects the *reading page*; it never stops a request from executing or replaces auth.
3. **Using CORS as a CSRF defense.** Simple requests bypass preflight; SameSite + tokens are the real CSRF controls.
4. **Substring / suffix origin matching** (`endsWith`, `includes`, `startsWith`) — trivially bypassed by `evil-example.com` or `example.com.evil.com`.
5. **Allow-listing `null`** — forgeable from a sandboxed iframe.
6. **Trusting `*.example.com`** when a single subdomain (user content, dangling DNS, XSS) is attacker-controlled.
7. **`Allow-Methods: *` / `Allow-Headers: *` with a huge `Max-Age`** — over-broad and stickily cached.
8. **Bucket/CDN CORS set to `*`** "to make uploads work," then reused for credentialed reads.
9. **Forgetting `Vary: Origin`** — a shared cache serves one origin's `Allow-Origin` to a different origin.
10. **Setting CORS headers but skipping the `OPTIONS` preflight handler** — non-simple requests silently fail or, worse, a permissive catch-all answers them.

### Integration with Other Topics

- **11-security-headers-csp** — CSP, COOP/COEP/CORP complement CORS; together they form the cross-origin isolation posture.
- **16-nextjs-middleware-authz** — `web/middleware.ts` refreshes the Supabase session every request; ensure CORS headers on route handlers don't undermine the auth boundary.
- **28-supabase-rls** — RLS is the real data boundary; a CORS slip on the Worker must not be the only thing standing between origins and `service_role`-assembled data.
- **34-38 (api-auth-security)** — bearer/token auth and timing-safe comparison sit *before* CORS; CORS never substitutes for them.
- **43-cloudflare-workers-pages-security / 44-serverless-edge-security / 45-waf-ddos-bot** — edge isolation, no filesystem, and WAF origin rules back-stop CORS at the platform layer.
- **52-securing-vibecoded-checklist** — "did the generated `cors()` reflect the origin?" is a top checklist item for AI-generated API code.

## Resources

### Essential Reading

- PortSwigger Web Security Academy — **Cross-origin resource sharing (CORS)** topic and labs (origin reflection, `null` origin, broken parsing).
- MDN — **Cross-Origin Resource Sharing (CORS)** and **Same-origin policy** reference.
- WHATWG **Fetch Standard** — the normative CORS algorithm (what each `Access-Control-*` header actually does).
- W3C/WICG **Private Network Access** draft — gating public→private requests.
- OWASP **Cheat Sheet: HTML5 Security / CORS**, and the OWASP Top 10 2021 A05 (Security Misconfiguration).

### Online Resources

- CWE-346 (Origin Validation Error): https://cwe.mitre.org/data/definitions/346.html
- CWE-942 (Permissive Cross-domain Policy): https://cwe.mitre.org/data/definitions/942.html
- PortSwigger CORS: https://portswigger.net/web-security/cors
- OWASP Top 10 2021: https://owasp.org/Top10/2021/ · 2025 (final): https://owasp.org/Top10/2025/
- Cloudflare DDoS/WAF managed rulesets (edge-layer origin filtering): https://developers.cloudflare.com/ddos-protection/managed-rulesets/

### Practice Exercises

1. Stand up a tiny Hono Worker that reflects `Origin` with `credentials: true`, then write a fetch-based PoC page on a different origin that reads an "authenticated" response. Now switch to the exact-match allow-list and confirm the PoC breaks.
2. Write failing tests for the three substring bugs (`endsWith`, `startsWith`, `includes`) and prove the `new URL(origin).origin` exact-match version passes all of them.
3. Add a CI step that fails the build if any response ever returns `Access-Control-Allow-Origin: *` together with `Access-Control-Allow-Credentials: true`.
4. Configure an R2/S3 bucket CORS to a single origin and verify a cross-origin `GET` from a non-listed origin is blocked.
5. Build a WebSocket endpoint, attempt a Cross-Site WebSocket Hijack from a foreign origin, then add `Origin` validation on upgrade and confirm the hijack fails.
