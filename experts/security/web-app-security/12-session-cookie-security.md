# Session & Cookie Security

> **Category**: web-app-security · **Stack**: Web · **OWASP/CWE**: OWASP Top 10:2025 A07 Authentication Failures · CWE-384 (Session Fixation), CWE-613 (Insufficient Session Expiration), CWE-614 (Sensitive Cookie Without Secure), CWE-1004 (Sensitive Cookie Without HttpOnly), CWE-1275 (Insufficient SameSite) · **Severity**: High · **Investing-relevance**: A leaked or non-expiring Supabase session cookie hands an attacker the authenticated user's portfolio, watchlists, and any `user_profiles` row keyed on `auth.uid()`; a fixated session lets a phisher pin a known token before the victim signs in with Google.

## Profile

### What It Is

Session management is how a stateless HTTP request carries proof of an authenticated identity across calls. In web apps that proof is almost always a **cookie** — either a server-side session identifier or a self-contained token (JWT). Session & cookie security is the discipline of issuing, transporting, storing, and destroying that proof so it cannot be stolen, guessed, replayed, fixed, or outlived.

The threat model splits into two layers:

- **Transport & storage of the credential** — controlled by cookie attributes (`HttpOnly`, `Secure`, `SameSite`, `Path`, `Domain`, the `__Host-`/`__Secure-` prefixes) and by the decision of *where* a token lives (cookie vs `localStorage` vs in-memory).
- **Lifecycle of the session** — generation entropy, rotation on privilege change, idle vs absolute timeout, and a logout that actually invalidates server-side state.

A correct cookie flag set is necessary but not sufficient: a cookie that is perfectly `HttpOnly; Secure; SameSite=Lax` is still dangerous if the session it names never expires, is never rotated after login, or can be set by the attacker (fixation).

### Why It Matters (impact / blast radius)

A stolen or forged session is **authentication bypass without a password**. The attacker becomes the user — no credential prompt, no MFA challenge (MFA is usually only at login). Concretely:

- **Full account takeover** — read/write everything the victim can, including changing email/password to lock the user out.
- **Privilege escalation via fixation** — pin a session identifier the victim then authenticates, and you inherit their elevated session.
- **Persistence** — absent absolute timeouts and server-side revocation, a token captured once may work for weeks or until the signing key rotates.
- **CSRF reach** — a cookie auto-attached to cross-site requests (missing `SameSite`) lets a malicious page act as the user.
- **XSS amplification** — tokens in `localStorage` are readable by any script on the origin; one XSS sink exfiltrates them. `HttpOnly` cookies are not script-readable, which is why storage choice is a security decision, not a convenience one.

For the investing app, the Supabase access/refresh tokens *are* the keys to the user's data. Because `middleware.ts` refreshes the session on every request, the cookie set must be hardened or every request becomes a leak surface.

### Where It Appears (affected stacks/components)

- The `Set-Cookie` response header on login, token refresh, and any session-issuing endpoint.
- Auth middleware that reads/writes session cookies on every request (`@supabase/ssr`, `web/middleware.ts`).
- SPA token handling: where the framework persists the JWT (cookie via `@supabase/ssr` vs `localStorage` via the legacy `@supabase/supabase-js` browser default).
- Reverse proxies / edge (Cloudflare Pages + Workers) that may strip, add, or rewrite cookie attributes.
- Logout handlers, "remember me" flows, and session-timeout logic.
- OAuth callback handlers (Google sign-in) — the moment a pre-auth session must be regenerated.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10:2025 A07** — Authentication Failures (session management lives here).
- **CWE-384** — Session Fixation.
- **CWE-613** — Insufficient Session Expiration.
- **CWE-614** — Sensitive Cookie in HTTPS Session Without Secure Attribute.
- **CWE-1004** — Sensitive Cookie Without HttpOnly Flag.
- **CWE-1275** — Sensitive Cookie with Improper SameSite Attribute.
- OWASP Session Management Cheat Sheet; MDN `Set-Cookie` reference; RFC 6265bis (cookie prefixes, `SameSite`).

## Attack Surface & Techniques

### Attack Vectors

- **Cookie theft via XSS** — script reads a non-`HttpOnly` cookie or a `localStorage` token and beacons it out. The single most common token-exfiltration path in SPAs.
- **Network interception** — a cookie without `Secure` is sent over plaintext HTTP (e.g., a forced downgrade or a stray `http://` subresource), exposing it to a network attacker.
- **CSRF** — a cookie without `SameSite` (or with `SameSite=None`) is auto-attached to attacker-initiated cross-site requests; combined with a state-changing endpoint, the attacker acts as the user.
- **Session fixation** — attacker obtains a valid pre-auth session id, plants it in the victim's browser (URL param, a writable cookie, an open `Set-Cookie` via meta-injection), and waits for the victim to authenticate *into that same id*. If the server does not rotate the id at login, the attacker's copy is now authenticated.
- **Cookie scoping abuse** — an overly broad `Domain=.example.com` shares the session with every subdomain; a vulnerable or attacker-controlled subdomain (`evil.example.com`) can then read or set it. A loose `Path` similarly widens exposure.
- **Token replay / no expiration** — a captured token works indefinitely because there is no absolute timeout and no server-side revocation on logout.
- **Subdomain cookie injection ("cookie tossing")** — a sibling subdomain sets a cookie on the parent domain that shadows the legitimate one; defeated by the `__Host-` prefix, which forbids `Domain` and pins `Path=/`.

### Real-World Examples / CVEs

- **Session fixation (CWE-384) in OAuth/SSO flows** — a recurring class where the pre-authentication session is not regenerated at the callback. The fix is always the same: issue a brand-new session identifier the instant the principal's privilege level changes.
- **`SameSite` default shift (Chrome 80, Feb 2020)** — Chromium-based browsers (Chrome, Edge, Opera) now treat a cookie with no `SameSite` attribute as `SameSite=Lax`, and require `SameSite=None; Secure` for any cross-site cookie. This silently broke cross-site embeds and is the reason you must set `SameSite` *explicitly*: Firefox and Safari do **not** enforce Lax-by-default (Safari applies ITP/partitioning instead), so relying on the browser default yields inconsistent, unsafe behavior across browsers.
- **`localStorage` token theft via XSS** — countless real breaches stem from storing JWTs in `localStorage`; any injected script reads them. No CVE is needed to make the point: this is an architectural choice, not a library bug. (Note: I am not citing a specific numbered CVE here because the failure is design-level, not a single product defect.)

I am deliberately not attaching invented CVE numbers to the generic session-management classes above. Where a precise, verified identifier is not at hand, the issue class (CWE) is the actionable reference.

### Threat Model (who, what, severity)

| Who | Capability | What they achieve | Severity |
| --- | --- | --- | --- |
| Network attacker (shared Wi-Fi, MITM) | Observe/modify HTTP | Steal a non-`Secure` cookie | High |
| Web attacker (controls a page the victim visits) | Serve HTML/JS, issue cross-site requests | CSRF on missing-`SameSite` cookies; fixation via planted id | High |
| XSS-capable attacker (one injection on the origin) | Run script in your origin | Exfiltrate `localStorage` tokens / non-`HttpOnly` cookies | Critical |
| Malicious/compromised subdomain | Set cookies on parent domain | Cookie tossing / read of `Domain`-scoped session | High |
| Insider / log reader | Read server/proxy logs | Replay a token that lacks absolute timeout & revocation | Medium-High |

## Mitigations

### Primary Defenses

- [ ] Set every session cookie `HttpOnly; Secure; SameSite=Lax` (or `Strict` for pure same-site apps) — and set `SameSite` **explicitly**, never rely on browser defaults.
- [ ] Use the **`__Host-`** prefix for the primary session cookie: forces `Secure`, forbids `Domain`, and pins `Path=/`, defeating subdomain cookie injection.
- [ ] **Regenerate the session identifier on every privilege change** (login, OAuth callback, step-up, role change) to kill fixation.
- [ ] Enforce **both** an idle timeout (sliding, e.g. 15-30 min) **and** an absolute timeout (hard cap, e.g. 8-24 h) — the access token short, the refresh token bounded.
- [ ] Make logout **server-side**: revoke/delete the session record (or refresh token), then clear the cookie with an expired `Set-Cookie`.
- [ ] Scope cookies tightly: smallest viable `Path`, **no broad `Domain`** unless cross-subdomain sharing is a hard requirement.
- [ ] Generate session identifiers from a CSPRNG with ≥128 bits of entropy (frameworks do this — never hand-roll).
- [ ] Prefer **`HttpOnly` cookies over `localStorage`** for token storage; if you must use a token in JS, keep it in memory only.

### Secure Code Patterns

**Cookie flags — get every attribute right (Next.js Route Handler / Hono on Workers).**

```typescript
// BAD: token readable by JS, sent over HTTP, attached cross-site, scoped to all subdomains
res.headers.append(
  'Set-Cookie',
  `session=${token}; Path=/; Domain=.stockpickers.app` // no HttpOnly/Secure/SameSite
);
```

```typescript
// GOOD: __Host- prefix => Secure required, Domain forbidden, Path pinned to '/'
// HttpOnly blocks XSS reads; SameSite=Lax blocks CSRF on top-level cross-site POSTs.
const cookie = [
  `__Host-session=${token}`,
  'HttpOnly',
  'Secure',
  'SameSite=Lax',
  'Path=/',
  `Max-Age=${60 * 30}`, // 30-min idle window; refresh rotates it
].join('; ');
res.headers.append('Set-Cookie', cookie);
```

**Next.js App Router via `next/headers` (`@supabase/ssr` sets these for you — verify, don't assume).**

```typescript
// GOOD: explicit, hardened cookie options on every set
import { cookies } from 'next/headers';

(await cookies()).set('__Host-session', token, {
  httpOnly: true,
  secure: true,
  sameSite: 'lax',
  path: '/',
  maxAge: 60 * 30,
  // no `domain` — required for the __Host- prefix to be honored
});
```

**Session fixation — regenerate at the OAuth callback.**

```typescript
// BAD: reuse whatever session id the browser arrived with after Google sign-in
async function onAuthCallback(req: Request) {
  const sess = await loadSession(req); // same id as the pre-auth visit
  sess.userId = await exchangeCodeForUser(req);
  await saveSession(sess); // attacker who planted this id is now logged in
}
```

```typescript
// GOOD: mint a fresh id the instant privilege changes; discard the old one
async function onAuthCallback(req: Request) {
  const userId = await exchangeCodeForUser(req);
  const oldId = getSessionId(req);
  if (oldId) await destroySession(oldId);        // invalidate the pre-auth id
  // 128 bits of CSPRNG entropy (note: crypto.randomUUID() yields a UUIDv4 with
  // only 122 random bits — short of the 128-bit threshold above; use raw bytes)
  const newId = crypto.randomBytes(16).toString('base64url'); // 16 bytes = 128 bits
  await createSession(newId, { userId, createdAt: Date.now(), lastSeen: Date.now() });
  return setSessionCookie(newId);                // brand-new __Host- cookie
}
```

**Idle + absolute timeout enforced server-side.**

```typescript
// GOOD: reject on either window; renew lastSeen only inside both bounds
const IDLE_MS = 30 * 60 * 1000;          // 30 min sliding
const ABSOLUTE_MS = 12 * 60 * 60 * 1000; // 12 h hard cap

function validateSession(s: { createdAt: number; lastSeen: number }) {
  const now = Date.now();
  if (now - s.createdAt > ABSOLUTE_MS) return 'expired-absolute';
  if (now - s.lastSeen   > IDLE_MS)     return 'expired-idle';
  s.lastSeen = now; // slide the idle window forward
  return 'ok';
}
```

**Secure logout — revoke then clear.**

```typescript
// BAD: only clears the cookie; the server-side session (or refresh token) still works
function logout(res: Response) {
  res.headers.append('Set-Cookie', '__Host-session=; Path=/; Max-Age=0; Secure');
}
```

```typescript
// GOOD: revoke server-side state first, then expire the cookie with matching attributes
async function logout(req: Request, res: Response) {
  const id = getSessionId(req);
  if (id) await destroySession(id);           // delete record / revoke refresh token
  res.headers.append(
    'Set-Cookie',
    '__Host-session=; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=0'
  );
  // For Supabase: call supabase.auth.signOut() so the refresh token is revoked too.
}
```

### Defense in Depth

- **`HttpOnly` + CSP + Trusted Types** together: even if XSS slips through, an `HttpOnly` cookie is unreadable, and CSP (see `11-security-headers-csp`) limits exfiltration channels.
- **Anti-CSRF tokens** layered on top of `SameSite` for state-changing requests — `SameSite=Lax` still permits top-level GET navigations and is not a complete CSRF defense (see `09-csrf`).
- **Token binding / device pinning** — bind a session to a coarse fingerprint (User-Agent class, IP `/24`) and re-authenticate on a hard mismatch; balance against false positives for mobile users.
- **Short-lived access tokens + rotating refresh tokens** — minimize the value of any single stolen access token; rotate the refresh token on each use and detect reuse (a replayed old refresh token => revoke the whole family).
- **Cookie prefixes everywhere** — `__Host-` for the session, `__Secure-` for anything that legitimately needs `Domain` scope.
- **HSTS** so the browser never even attempts HTTP, closing the `Secure`-bypass-via-downgrade gap.

### Detection & Monitoring

- Log and alert on **session anomalies**: same session id from many IPs/ASNs, rapid geo-velocity, concurrent use from different device classes.
- Alert when a **revoked or expired** session id is presented (indicates replay or a leaked token).
- Monitor for **refresh-token reuse** (a token already rotated is presented again) — high-signal indicator of theft.
- Track logout-without-revocation and missing-flag regressions via response-header scanning in CI (assert `Set-Cookie` carries `HttpOnly; Secure; SameSite`).
- In the investing edge stack, surface these via Cloudflare Workers logs / analytics and the API's auth layer (see `55-logging-monitoring-detection`).

## How to Apply

### Decision Checklist

- **Where does the token live?** Server-rendered or SSR app => `HttpOnly` cookie. Pure client SPA that must read the token in JS => keep it **in memory**, never `localStorage`. Default to cookies.
- **Same-site only, or cross-site embeds needed?** Same-site => `SameSite=Strict` or `Lax`. Cross-site (third-party iframe, separate API origin in a different site) => `SameSite=None; Secure` *plus* CSRF tokens.
- **Subdomains share the session?** No (the common case) => `__Host-` prefix, no `Domain`. Yes => `__Secure-` prefix with an explicit, minimal `Domain`.
- **What are the two timeouts?** Pick an idle window (UX-driven, 15-30 min for sensitive apps) and an absolute cap (security-driven, hours not weeks). Write both down and enforce both server-side.
- **Does logout revoke server-side?** If you only clear the cookie, it is not a real logout. Revoke the record / refresh token.
- **Is the id regenerated on login and step-up?** If not, you have a fixation bug.

### Common Mistakes

1. **Relying on the browser's `SameSite` default.** Only Chromium enforces Lax-by-default; Firefox/Safari differ. Always set `SameSite` explicitly.
2. **Storing JWTs in `localStorage` "because the SDK does."** One XSS reads everything. Use `@supabase/ssr` (cookie-based) for the web app, not the `localStorage` browser default.
3. **Setting `SameSite=None` without `Secure`.** Browsers reject it, and you have effectively disabled CSRF protection. `None` *requires* `Secure`.
4. **Broad `Domain=.example.com`.** Shares the session with every subdomain, including future or compromised ones. Drop `Domain`; use `__Host-`.
5. **No session regeneration after OAuth login.** The pre-auth id survives the privilege change — textbook fixation.
6. **Logout that only deletes the cookie.** The server session or refresh token still validates. Revoke server-side, then expire the cookie.
7. **Idle timeout only, no absolute cap (or vice versa).** A sliding window alone lets an active stolen session live forever; an absolute cap alone is poor UX. Use both.
8. **Mismatched clear attributes on logout.** A `Set-Cookie` deletion must repeat `Path`/`Domain`/prefix or the browser keeps the old cookie.
9. **Putting secrets or PII in the cookie value.** Cookies are not encrypted at rest in the browser; keep them to opaque ids or signed/encrypted tokens only.

### Integration with Other Topics

- **`09-csrf`** — `SameSite` is shared machinery; anti-CSRF tokens complement, not replace, cookie flags.
- **`08-xss`** — XSS is the primary token-theft vector; `HttpOnly` and storage choice are the direct counter.
- **`11-security-headers-csp`** — CSP/Trusted Types reduce the XSS blast radius that would otherwise steal sessions.
- **`16-nextjs-middleware-authz`** — `middleware.ts` is where session cookies are refreshed and validated on every request; harden the flags there.
- **`36-jwt-security`** / **`35-oauth-oidc`** — token lifetime, rotation, and the OAuth callback regeneration point.
- **`28-supabase-rls`** — the session ultimately resolves to `auth.uid()`; a stolen session bypasses RLS by *being* the user.
- **`52-securing-vibecoded-checklist`** — quick audit of cookie flags and logout behavior in AI-generated code.

## Resources

### Essential Reading

- OWASP Session Management Cheat Sheet — the canonical checklist for id generation, timeouts, and cookie attributes.
- OWASP Top 10:2025 A07 Authentication Failures.
- MDN `Set-Cookie` reference — authoritative attribute semantics and the `__Host-`/`__Secure-` prefixes.
- RFC 6265bis — cookie prefixes and the `SameSite` attribute specification.

### Online Resources

- https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie
- https://owasp.org/Top10/2025/
- https://cwe.mitre.org/data/definitions/384.html (also /613, /614, /1004, /1275)
- https://web.dev/articles/samesite-cookies-explained

### Practice Exercises

1. **Flag audit.** Curl your login endpoint and inspect `Set-Cookie`. Confirm `HttpOnly; Secure; SameSite` and the `__Host-` prefix. Add a CI test that fails the build if any are missing.
2. **Fixation repro.** Capture the pre-auth session id, complete an OAuth login, and verify the id **changes**. If it does not, you have CWE-384.
3. **Timeout proof.** Authenticate, idle past the idle window, and confirm rejection; separately, stay active past the absolute cap and confirm hard expiry.
4. **Logout revocation.** Log out, then replay the old cookie/refresh token against a protected endpoint. It must fail — if it succeeds, your logout only cleared the cookie.
5. **Storage swap.** In a test SPA, move a token from `localStorage` to an `HttpOnly` cookie and demonstrate that a simulated XSS payload can read the former but not the latter.
