# Cross-Site Request Forgery (CSRF)

> **Category**: web-app-security · **Stack**: Web · **OWASP/CWE**: OWASP A01:2025 Broken Access Control (CSRF is a server-side access-control gap), CWE-352 (Cross-Site Request Forgery), CWE-1275 (Sensitive Cookie with Improper SameSite Attribute) · **Severity**: High · **Investing-relevance**: Any state-changing endpoint authenticated purely by a Supabase session cookie (Next.js Server Actions, future cookie-auth API routes) can be triggered cross-site unless Origin checks and SameSite are correct — a forged POST could mutate a user's profile or trigger expensive scans on their behalf.

## Profile

### What It Is

CSRF tricks a victim's browser into sending a state-changing request to a site where the victim is already authenticated. The attacker never sees the response and never steals the cookie — they just *ride* the ambient credential the browser attaches automatically. A hidden form, an `<img>` tag, a `fetch` from a malicious page: the browser dutifully includes the victim's session cookie (or HTTP Basic auth, or a client TLS cert) on the cross-site request, and the server, seeing a valid session, executes the action.

The root cause is **ambient authority**: cookies are attached by the browser to *every* request to their origin regardless of who initiated it. The server cannot tell, from the cookie alone, whether the request came from your own page or from `evil.com`. CSRF is the gap between "this request carries a valid session" and "the user intended this request."

It only affects **state-changing** operations (POST/PUT/PATCH/DELETE, or badly-designed GETs that mutate state) on endpoints authenticated by something the browser sends automatically. Token-in-header schemes (`Authorization: Bearer ...`) are immune, because the browser does not attach those on its own.

### Why It Matters (impact / blast radius)

A successful CSRF lets an attacker perform any action the victim could, with the victim's privileges: change an email or password (often a full account takeover via the subsequent reset flow), transfer funds, add an OAuth grant, escalate roles, delete data, or — in an investing context — change a user's `is_public` flag, mutate `user_profiles`, or kick off a costly server-side regeneration on their behalf. Because the action runs as the legitimate user, audit logs show the *victim* doing it.

Blast radius is bounded by the most powerful state-changing endpoint reachable with a cookie. The classic worst case is **login CSRF** (forcing the victim into the attacker's account so the victim's data flows to the attacker) and **CSRF-to-XSS chains** where a forged settings change plants a stored payload. CSRF is also a frequent privilege-escalation primitive against admin panels.

### Where It Appears (affected stacks/components)

- **Cookie-session web apps**: any form POST or `fetch` that relies on a session cookie for auth and lacks an anti-CSRF token or strict origin check.
- **Cookie-authenticated APIs**: REST/JSON endpoints that accept a session cookie. These feel "API-like" but are exactly as vulnerable as a form — the browser still attaches the cookie cross-site.
- **Next.js App Router**: Server Actions and Route Handlers that read the Supabase session cookie via `@supabase/ssr`. (Server Actions ship built-in Origin/Host checks — see below — but custom Route Handlers do not.)
- **GET endpoints that change state** (`/account/delete?id=5`): triggerable with a bare `<img src>`, bypassing even SameSite=Lax in the top-level-navigation case.
- **Subdomain and sibling-site setups**: `SameSite` is *site*-scoped, not *origin*-scoped, so `app.example.com` and `evil.example.com` are same-site; a compromised sibling subdomain can issue same-site requests.
- **Legacy `SameSite=None` cross-site cookies** (embeds, SSO, third-party widgets) that must opt out of SameSite protection and therefore need token-based CSRF defense.

## Attack Surface & Techniques

### Attack Vectors

- **Auto-submitting form POST**: a hidden `<form action="https://victim.app/api/profile" method="POST">` with JS `form.submit()` on page load. Works for `application/x-www-form-urlencoded`, `multipart/form-data`, and `text/plain` bodies — the three "simple" content types that do not trigger a CORS preflight.
- **GET-based CSRF**: `<img src="https://victim.app/account/delete?id=5">`. No JS needed; fires on any page the victim visits.
- **`fetch`/XHR with `credentials: 'include'`**: limited by CORS for non-simple requests (a preflight blocks the actual call unless the server opts in), but `simple` requests still go through and the response being unreadable doesn't matter — the side effect already happened.
- **Login CSRF**: force the victim to log into the *attacker's* account so the victim unknowingly populates attacker-controlled state (saved searches, payment methods, portfolio entries).
- **Method override abuse**: endpoints honoring `_method=DELETE` or `X-HTTP-Method-Override` let a simple POST masquerade as a DELETE.
- **SameSite bypasses**: top-level navigations (a link/form the victim clicks, or a window the attacker opens) send `Lax` cookies, so `Lax` does **not** protect state-changing **GET** navigations; and the ~2-minute "Lax+POST" grace window historically let very-recently-set cookies ride cross-site POSTs.
- **Subdomain/sibling-origin abuse**: an XSS or takeover on any same-site subdomain renders SameSite moot for that family.

### Real-World Examples / CVEs

- **CWE-352** is the canonical weakness ID; CSRF has produced thousands of CVEs across routers, CMS plugins (WordPress especially), admin dashboards, and IoT devices. The pattern is always the same: a state-changing endpoint authenticated by a cookie with no token and no origin check.
- **Next.js Server Actions Origin/Host case-sensitivity issue**: the built-in CSRF check normalizes the `Origin` via the URL API (lowercased) but compares against the raw `Host`/`x-forwarded-host` header, which can preserve case — producing *false-positive blocks* of legitimate same-origin requests when hostname case differs. This is a reliability bug, not a bypass, but it illustrates that origin-comparison logic is subtle and must be tested. (See the upstream reproduction repo in Resources.)
- **Historic high-impact CSRF**: the 2008 Gmail filter-injection CSRF and the YouTube/ING/Netflix CSRF disclosures of that era drove browsers and frameworks toward today's token + SameSite defaults. They remain the textbook account-takeover demonstrations.

> Note: Because CSRF CVEs are overwhelmingly product-and-version specific (a given plugin/firmware build), this file cites the *weakness class* (CWE-352) rather than inventing version-pinned IDs. If you need a concrete advisory, verify affected/fixed versions against the vendor and the CVE database before acting.

### Threat Model (who, what, severity)

- **Who**: any attacker who can get the victim to load attacker-controlled HTML — a malicious site, a forum post, an HTML email, a compromised ad, or a same-site subdomain they control. They do **not** need to read responses or steal the cookie.
- **What they want**: account takeover (email/password change), unauthorized state changes (settings, roles, financial actions), login CSRF to capture the victim's data, and CSRF-to-stored-XSS chains.
- **Severity**: **High** for any sensitive state-changing endpoint. Modern SameSite=Lax defaults blunt the easiest cross-site POST attacks in Chromium browsers, which is why CSRF dropped from a standalone Top 10 slot — but it is **not** eliminated: GET-based state changes, `SameSite=None` cookies, sibling subdomains, non-Chromium browsers that don't default to Lax (Firefox, Safari), and any cookie not explicitly set to Lax/Strict all remain exploitable. Defense in depth (token *and* origin check *and* SameSite) is still the standard.

## Mitigations

### Primary Defenses

- [ ] **Prefer non-cookie auth for APIs.** If your API authenticates with an `Authorization: Bearer <token>` header that the client sets explicitly (not a cookie), CSRF does not apply — the browser never attaches it cross-site. The investing Hono API uses bearer tokens for this reason.
- [ ] **Set `SameSite` explicitly on every cookie.** Use `SameSite=Lax` for session cookies (sends on top-level navigation, blocks cross-site subrequests), `SameSite=Strict` for the most sensitive (never sent cross-site, even on click-through), and only `SameSite=None; Secure` when a cookie genuinely must cross sites. Never rely on the browser default — Firefox and Safari do **not** default to Lax.
- [ ] **Use a synchronizer (anti-CSRF) token for cookie-authenticated state changes.** A per-session (or per-request) cryptographically random token, stored server-side and required in a header or hidden field on every mutating request. The attacker's cross-site page cannot read it (same-origin policy), so it cannot forge a valid request.
- [ ] **Validate `Origin` (and fall back to `Referer`) on state-changing requests.** Reject any POST/PUT/PATCH/DELETE whose `Origin` is not an allowlisted same-site origin. Browsers send `Origin` on all cross-origin requests and on all POSTs; this is cheap and effective.
- [ ] **Never mutate state on GET.** Keep all side effects behind POST/PUT/PATCH/DELETE so SameSite and method-based protections actually apply.
- [ ] **Use the framework's built-in protection.** Next.js Server Actions auto-compare `Origin` vs `Host`/`x-forwarded-host`; Django/Rails/Laravel ship synchronizer tokens. Don't hand-roll what the framework already verifies — but do verify it's enabled on every mutating path (custom Route Handlers are *not* covered by Server Action protections).

### Secure Code Patterns

**Cookie attributes — set SameSite and Secure explicitly.**

```ts
// BAD: no SameSite, no Secure — relies on per-browser defaults (Firefox/Safari default to None)
res.headers.append(
  "Set-Cookie",
  `session=${token}; HttpOnly; Path=/`, // sent cross-site in non-Chromium browsers
);
```

```ts
// GOOD: explicit SameSite=Lax + Secure + HttpOnly on every session cookie
res.headers.append(
  "Set-Cookie",
  `session=${token}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=3600`,
);
```

**Origin check for cookie-authenticated mutations (Next.js Route Handler / Hono).**

```ts
// BAD: a cookie-authenticated POST with no origin or token check is forgeable cross-site
export async function POST(req: Request) {
  const user = await getUserFromSessionCookie(req); // ambient cookie auth
  await db.profile.update({ where: { id: user.id }, data: await req.json() });
  return Response.json({ ok: true });
}
```

```ts
// GOOD: reject mutations whose Origin is not a known same-site origin
const ALLOWED_ORIGINS = new Set([
  "https://stockpickers.app",
  "https://www.stockpickers.app",
]);

export async function POST(req: Request) {
  const origin = req.headers.get("origin");
  // Browsers send Origin on all cross-origin requests and on all POSTs.
  if (!origin || !ALLOWED_ORIGINS.has(origin)) {
    return new Response("Forbidden: bad origin", { status: 403 });
  }
  const user = await getUserFromSessionCookie(req);
  await db.profile.update({ where: { id: user.id }, data: await req.json() });
  return Response.json({ ok: true });
}
```

**Double-submit cookie pattern (stateless; for when you can't store per-session tokens server-side).**

```ts
// GOOD: issue a random token in a readable cookie AND require it echoed in a header.
// The attacker's cross-site page cannot read the cookie (different origin) to set the header.
import { randomBytes, timingSafeEqual } from "node:crypto";

function issueCsrfToken(res: Response) {
  const token = randomBytes(32).toString("base64url");
  // Not HttpOnly: the SAME-ORIGIN client JS must read it to echo it back.
  res.headers.append(
    "Set-Cookie",
    `csrf=${token}; Secure; SameSite=Lax; Path=/; Max-Age=3600`,
  );
  return token;
}

function verifyDoubleSubmit(req: Request): boolean {
  const cookie = parseCookie(req.headers.get("cookie"))["csrf"] ?? "";
  const header = req.headers.get("x-csrf-token") ?? "";
  const a = Buffer.from(cookie);
  const b = Buffer.from(header);
  return a.length > 0 && a.length === b.length && timingSafeEqual(a, b);
}
```

> Hardening note: plain double-submit is forgeable if an attacker can set cookies on a sibling subdomain. Prefer the **signed/HMAC double-submit** variant — bind the token to the session with an HMAC the server verifies — or use a server-side synchronizer token when you have session storage. Always pair with an `Origin` check and a `__Host-` cookie prefix (`__Host-csrf=...; Secure; Path=/`) to lock the cookie to the exact host.

**Python — synchronizer token (framework-managed is best; manual shown for clarity).**

```python
# BAD: a state-changing Flask route with cookie auth and no CSRF token
@app.post("/profile")
def update_profile():
    user = current_user_from_cookie()      # ambient session cookie
    user.bio = request.form["bio"]         # forgeable cross-site
    db.session.commit()
    return "ok"
```

```python
# GOOD: rely on Flask-WTF / framework CSRF (per-session token, checked automatically)
# and add an explicit Origin allowlist as defense in depth.
from urllib.parse import urlparse

ALLOWED_HOSTS = {"app.example.com"}

@app.post("/profile")
def update_profile():
    origin = request.headers.get("Origin", "")
    if not origin or urlparse(origin).hostname not in ALLOWED_HOSTS:
        abort(403)
    # CSRFProtect(app) has already validated the synchronizer token on this POST.
    user = current_user_from_cookie()
    user.bio = request.form["bio"]
    db.session.commit()
    return "ok"
```

### Defense in Depth

- **SameSite + token + origin check, together.** No single control covers every case: SameSite has navigation/grace-window/sibling-subdomain gaps, tokens can leak via XSS or be misissued, origin headers can be absent on edge cases. Layer all three for sensitive endpoints.
- **`__Host-` cookie prefix** locks a cookie to a single host with `Secure` and `Path=/` and forbids a `Domain` attribute — it stops a sibling subdomain from overwriting your session or CSRF cookie. Use it for both session and double-submit cookies.
- **Keep cookies `HttpOnly`** so XSS can't read the session — relevant because an XSS bypasses *all* CSRF defenses by running on your own origin. See `08-xss` and `11-security-headers-csp`.
- **CORS is not CSRF defense.** A restrictive CORS policy stops attackers *reading* responses; it does not stop the request's *side effect* for simple requests. Never treat CORS allowlisting as a CSRF control.
- **Re-authenticate or step-up for the most dangerous actions** (password/email change, fund transfer): require the current password or a fresh auth, so a forged request alone is insufficient.
- **Short session lifetimes and rotation** shrink the window in which a forged request lands on a live session.

### Detection & Monitoring

- **Log and alert on rejected origins**: a spike in 403s from `Origin`/`Referer` mismatches or missing/invalid CSRF tokens is a live attack signature. See `55-logging-monitoring-detection`.
- **Alert on state changes lacking the expected token/origin** on legacy endpoints during migration — catches paths you forgot to protect.
- **Watch referer/origin anomalies**: sensitive mutations whose `Referer` is an external domain warrant investigation.
- **Static analysis**: lint for state-changing handlers that read a session cookie but have no token/origin check; flag any `GET` route with a side effect.
- **DAST / pentest**: OWASP ZAP and Burp both have CSRF scanners; verify every mutating endpoint rejects a forged cross-site request before release.

## How to Apply

### Decision Checklist

1. Does this endpoint **change state**, and is it authenticated by something the **browser sends automatically** (cookie, Basic auth, client cert)? If both yes, it needs CSRF defense. If auth is a client-set `Authorization` header, it does not.
2. Could I authenticate this API with a **bearer token in a header** instead of a cookie? If so, the whole class disappears.
3. Is `SameSite` set **explicitly** on every cookie (Lax for sessions, Strict for the most sensitive, None+Secure only when truly cross-site)?
4. For cookie-auth mutations: is there a **synchronizer token** (stateful) or **signed double-submit** (stateless), **plus** an `Origin` allowlist check?
5. Are all side effects behind **non-GET** methods?
6. Are session and CSRF cookies using the **`__Host-` prefix** to defend against sibling-subdomain attacks?
7. For Next.js: are mutations done via **Server Actions** (built-in Origin/Host check) or custom **Route Handlers** (must add the check yourself)? Is `allowedOrigins` configured correctly behind your proxy/edge?

### Common Mistakes

1. **Relying on the browser's SameSite default.** Only Chromium browsers default unset cookies to `Lax`; Firefox and Safari do not. Always set `SameSite` explicitly.
2. **Treating SameSite=Lax as complete protection.** Lax cookies still ride top-level cross-site **navigations**, so a state-changing GET (or a clicked link/form) is exploitable. Never mutate on GET, and use Strict or a token for the riskiest actions.
3. **Assuming CORS blocks CSRF.** CORS gates *reading* the response, not the *side effect* of simple requests. CSRF and CORS solve different problems.
4. **Plain (unsigned) double-submit on a multi-subdomain site.** A sibling subdomain can set the CSRF cookie; use HMAC-signed double-submit or server-side synchronizer tokens, plus `__Host-` prefixing.
5. **Protecting Server Actions but forgetting Route Handlers.** Next.js's built-in CSRF check covers Server Actions, not arbitrary `app/api/**/route.ts` handlers that read the session cookie — those need their own origin/token check.
6. **Putting the CSRF token in a query string or URL.** It leaks via Referer, logs, and history. Send it in a header or hidden form field.
7. **Forgetting that XSS defeats CSRF defenses entirely.** A script on your origin can read tokens and forge requests at will; fixing XSS (`08-xss`) is a prerequisite, not an alternative.
8. **No `Origin`/`Referer` fallback handling.** If you check `Origin` but silently allow requests with a missing `Origin`, attackers will simply strip it where they can.

### Integration with Other Topics

- `08-xss` — XSS runs on your origin and bypasses every CSRF control; fix it first, keep session cookies `HttpOnly`.
- `11-security-headers-csp` — `__Host-`/`Secure` cookie hardening and security headers complement CSRF tokens.
- `17-nextjs-server-actions` — Server Actions' built-in Origin/Host CSRF check, `serverActions.allowedOrigins`, and the edge-proxy header caveats.
- `16-nextjs-middleware-authz` — `web/middleware.ts` refreshes the Supabase session each request; ensure mutating Route Handlers add origin/token checks the middleware does not.
- `28-supabase-rls` — RLS limits *what* a forged request can touch, but a CSRF against a logged-in user runs as that user, so RLS won't stop the action itself.
- `37-api-keys-and-tokens` — bearer-token auth (the investing Hono API) is the cleanest way to be CSRF-immune by construction.
- `52-securing-vibecoded-checklist` — AI-generated handlers routinely ship cookie-auth mutations with no origin/token check; review every generated state-changing route.

## Resources

### Essential Reading

- OWASP Top 10:2025 — A01 Broken Access Control: https://owasp.org/Top10/2025/
- OWASP Cross-Site Request Forgery Prevention Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html
- OWASP SameSite community page: https://owasp.org/www-community/SameSite

### Online Resources

- CWE-352 (Cross-Site Request Forgery): https://cwe.mitre.org/data/definitions/352.html
- MDN Set-Cookie (SameSite attribute): https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie
- web.dev — SameSite cookies explained: https://web.dev/articles/samesite-cookies-explained
- PortSwigger Web Security Academy — CSRF: https://portswigger.net/web-security/csrf
- Next.js — How to Think About Security (Server Actions CSRF): https://nextjs.org/blog/security-nextjs-server-components-actions
- Next.js Server Actions Origin/Host case-sensitivity reproduction: https://github.com/geeknik/nextjs-csrf-case-sensitivity-repro

### Practice Exercises

1. Build a cookie-session app with a `POST /profile` endpoint and no defenses, then host an auto-submitting cross-site form that changes the victim's bio. Confirm the attack, then add an `Origin` check and confirm it's blocked.
2. Set a session cookie three ways (no SameSite, `SameSite=Lax`, `SameSite=Strict`) and observe in DevTools which is sent on a cross-site form POST vs a clicked top-level link. Note where Lax still rides.
3. Implement a signed (HMAC) double-submit cookie token end to end, then try to forge a request from a "sibling subdomain" and verify the signed binding defeats it.
4. In a local Next.js App Router app, invoke a Server Action from a cross-origin page and observe the built-in Origin/Host rejection; then write a custom Route Handler with cookie auth and show it is *not* protected until you add a check.
5. Audit one real state-changing path in the investing web app: list every mutating Route Handler / Server Action, and verify each has either bearer-token auth or an explicit origin/token check plus correct SameSite cookies.
