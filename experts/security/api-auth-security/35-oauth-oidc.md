# OAuth 2.x & OpenID Connect

> **Category**: api-auth-security · **Stack**: API · **OWASP/CWE**: OWASP API2:2023 (Broken Authentication), CWE-287, CWE-601 (Open Redirect), CWE-352 (CSRF), CWE-208 · **Severity**: Critical · **Investing-relevance**: Supabase Google OAuth is the only human login; the redirect/state/PKCE handling in the `@supabase/ssr` flow is the trust boundary for the whole web app.

## Profile

### What It Is

OAuth 2.0 is a **delegated authorization** framework: it lets a user grant a client app access to a resource (an API) without sharing their password. OpenID Connect (OIDC) is a thin **authentication** layer on top of OAuth 2.0 that adds the `id_token` (a JWT describing *who* the user is). People constantly conflate the two:

- **OAuth 2.0** issues an **access token** answering *"what may this client do on the user's behalf?"* (authorization). The access token is **for the API**, not for the client to read.
- **OIDC** issues an **id_token** answering *"who logged in?"* (authentication). The id_token is **for the client**.

Using a bare OAuth access token as proof of identity ("login with OAuth") is the original sin that OIDC was created to fix. If you want login, use OIDC and validate the `id_token`.

This file covers the flows, the **authorization code flow with PKCE** (now the only recommended interactive flow), the deprecation of implicit and ROPC, `state`/`nonce`, `redirect_uri` validation, token leakage, scopes/audience, and the public-vs-confidential client distinction.

The modern baseline is **OAuth 2.1** (`draft-ietf-oauth-v2-1`, work in progress as of 2026 — not yet a final RFC) plus the **OAuth 2.0 Security Best Current Practice, RFC 9700**. Together they consolidate RFC 6749/6750, RFC 8252 (native apps), and PKCE (RFC 7636) into one hardened profile.

### Why It Matters (impact / blast radius)

OAuth is the front door for *federated* identity, so a flaw here is account takeover at provider scale:

- **Authorization-code interception / theft** → the attacker exchanges the code for tokens and *becomes the user*. PKCE exists specifically to stop this.
- **Open redirect on `redirect_uri`** → codes and tokens delivered to an attacker-controlled URL. One sloppy redirect match cascades into full ATO.
- **Missing `state`** → login CSRF: the attacker stitches their own authorization response onto your session, silently linking your account to their identity (or vice versa).
- **Missing `nonce`** → id_token replay; a stolen/reused token is accepted as a fresh login.
- **Token leakage** via referrer headers, logs, browser history, or `localStorage` + XSS → silent, persistent access with no human to notice.
- **Audience confusion** → a token minted for service A is accepted by service B (the "confused deputy"). Scopes that are too broad amplify every one of these.

In the investing app, Supabase's Google OAuth is the **only** human-facing login. The session it mints flows through `web/middleware.ts` on every request and ultimately gates RLS via `auth.uid()`. A redirect or PKCE flaw there is not one bug — it is the master key to every user's portfolio.

### Where It Appears (affected stacks/components)

- **Web "Sign in with Google/GitHub/Apple"** flows — the canonical OIDC authorization-code use case. In investing this is `@supabase/ssr` driving Supabase's hosted OAuth.
- **SPAs / browser clients** — *public* clients that cannot keep a secret; PKCE is mandatory, implicit is forbidden.
- **Native / mobile apps** — public clients per RFC 8252; system browser + PKCE + custom-scheme or HTTPS redirect.
- **Backend-for-frontend (BFF)** — a confidential server that holds tokens and exposes only a session cookie to the browser. The recommended pattern for first-party web apps.
- **Machine-to-machine** — `client_credentials` grant (no user); distinct from interactive flows.
- **API gateways / resource servers** — the side that *validates* access tokens (audience, scope, signature, expiry).

### Key References (OWASP/CWE/CVE IDs)

- **OWASP API Security Top 10 2023 — API2:2023 Broken Authentication** (CWE-287). Also touches **API5:2023 BFLA** when scopes map to functions.
- **CWE-287** Improper Authentication · **CWE-601** URL Redirection to Untrusted Site (Open Redirect) · **CWE-352** CSRF (the `state` defense) · **CWE-208** Observable Timing Discrepancy (token comparison) · **CWE-347** Improper Verification of Cryptographic Signature (JWT/id_token validation).
- **RFC 6749** (OAuth 2.0 core), **RFC 6750** (Bearer usage), **RFC 7636** (PKCE), **RFC 8252** (OAuth for native apps), **RFC 9700** (OAuth 2.0 Security BCP, current), **draft-ietf-oauth-v2-1** (OAuth 2.1, in progress).
- **OpenID Connect Core 1.0** (id_token, nonce, claims).

## Attack Surface & Techniques

### Attack Vectors

- **Authorization-code interception** — a malicious app on the same device (or a leaky redirect) grabs the code in transit and redeems it. *Mitigation: PKCE binds the code to the client that started the flow.*
- **Open redirect / `redirect_uri` manipulation** — loose matching (substring, prefix, wildcard, unvalidated query/fragment) lets the attacker steer the code/token to their domain. CWE-601.
- **Login CSRF (missing/unbound `state`)** — attacker initiates a flow with *their* code, tricks the victim's browser into completing the callback, linking accounts or fixating a session. CWE-352.
- **id_token replay (missing `nonce`)** — a captured id_token is replayed; without a per-request `nonce` bound to the session, the client can't tell it's stale.
- **Implicit-grant token leakage** — tokens returned in the URL **fragment** end up in history, referrer headers, and logs. This is *why* implicit is removed in OAuth 2.1.
- **ROPC credential exposure** — the password grant hands the user's actual password to the client, defeating the entire point of delegation. Removed in OAuth 2.1.
- **Token leakage in the browser** — access/refresh tokens in `localStorage` are readable by any XSS; tokens in `Authorization` headers can leak via verbose logs or third-party scripts.
- **Mix-up / IdP confusion** — with multiple IdPs, a response from IdP-A is fed to the client's IdP-B context; the BCP's `iss` response parameter mitigates this.
- **Algorithm confusion / `alg:none`** when validating the id_token JWT (see 36-jwt-security). Pin an `algorithms` allowlist; never trust the header `alg`.
- **Audience/scope confusion** — accepting a token whose `aud` isn't *your* API, or honoring scopes you never granted (privilege escalation, confused deputy).
- **PKCE downgrade** — accepting `plain` instead of `S256`, or skipping `code_challenge` verification on the server.

### Real-World Examples / CVEs

- **CVE-2022-21449 "Psychic Signatures"** — Java **15, 16, 17, 18** accepted an ECDSA signature with `r = s = 0`, i.e. a *blank* signature verified as valid. This forges any ECDSA-signed JWT, including OIDC **id_tokens** and SAML assertions — a complete OAuth/OIDC authentication bypass on affected JVMs. Fixed in Oracle's **April 2022 CPU**. (https://nvd.nist.gov/vuln/detail/CVE-2022-21449)
- **CVE-2015-9235** — npm `jsonwebtoken` **< 4.2.2** verified tokens using the algorithm named in the *attacker-controlled* header, enabling RS256↔HS256 confusion and `alg:none`. If you validate OIDC id_tokens with a vulnerable JWT library, the whole login is forgeable. Fixed in **4.2.2**. (https://github.com/advisories/GHSA-c7hr-j4mj-j2w6)
- **CVE-2023-48223** — npm `fast-jwt` **< 3.3.2** could be bypassed via a `BEGIN RSA PUBLIC KEY` PEM header trick, enabling algorithm confusion. Fixed in **3.3.2**. (https://github.com/advisories/GHSA-c2ff-88x2-x9pg)
- **Open-redirect ATO pattern** — a recurring (and CVE-free, because it's a config defect) class: a provider matches `redirect_uri` by prefix, the attacker registers `https://app.example.com.evil.com/cb` or appends `?next=//evil.com`, and the code is delivered off-domain. This is the single most common OAuth flaw in the wild.

> Do not cite CVE numbers you cannot verify. Low-authority blogs circulated 2026 OAuth/JWT CVE IDs that are **not** in NVD — treat those as unconfirmed and describe the issue class instead.

### Threat Model (who, what, severity)

| Who | What they want | Vector | Severity |
| --- | --- | --- | --- |
| Remote attacker | Hijack login of any user | Open redirect on `redirect_uri` → code theft | Critical |
| Malicious co-installed app | Steal an auth code mid-flow | Code interception (no PKCE) | Critical |
| Web attacker (CSRF) | Link victim into attacker's identity / fixate session | Missing or unbound `state` | High |
| Token thief | Replay a captured id_token | Missing `nonce`, long-lived tokens | High |
| Malicious/compromised client | Use a token at the wrong API | Audience confusion, over-broad scopes | High |
| Network/log observer | Read leaked tokens | Implicit grant in URL fragment, verbose logging | High |

## Mitigations

### Primary Defenses

- [ ] **Use the authorization code flow with PKCE (`S256`) for every interactive client** — public *and* confidential. This is the OAuth 2.1 default; implicit and ROPC are removed.
- [ ] **Never use the implicit grant or the password (ROPC) grant.** If a library or tutorial suggests them, it's outdated.
- [ ] **Validate `redirect_uri` by exact string match** against a pre-registered, full URI (scheme + host + path). No wildcards, no prefix/substring matches, no trusting query/fragment. (Loopback native-app exception: the port may vary.)
- [ ] **Send and verify `state`** — high-entropy, single-use, bound to the user's session — on every authorization request to stop login CSRF.
- [ ] **Send and verify `nonce`** for OIDC — bound to the session and matched against the `id_token`'s `nonce` claim to stop replay.
- [ ] **Validate the id_token as a JWT**: pin an `algorithms` allowlist (never trust header `alg`), verify `iss`, `aud` (must be *your* `client_id`), `exp`, `iat`, `nonce`, and the signature against the IdP's JWKS (`kid`). See 36-jwt-security.
- [ ] **Validate access tokens at the resource server**: signature, `exp`/`nbf`, `iss`, **`aud` = your API**, and required `scope`. Reject tokens minted for another audience.
- [ ] **Request least-privilege scopes**; never ask for write/admin scopes a feature doesn't need.
- [ ] **Keep tokens out of the browser** — prefer a BFF that stores tokens server-side and hands the SPA an `HttpOnly` cookie. If you must store tokens client-side, never `localStorage`; treat XSS as game-over.
- [ ] **Use confidential clients (with a secret) wherever you have a backend.** Public clients (SPA/mobile) rely on PKCE alone — never embed a "secret" in shipped client code; it isn't one.
- [ ] **Constant-time comparison** for `state`, PKCE verifier checks, and any bearer secret (CWE-208).

### Secure Code Patterns

**Authorization code flow with PKCE + `state` (TypeScript, public/SPA or BFF initiator).**

```typescript
// BAD — implicit grant, no PKCE, no state. Tokens land in the URL fragment
// (history/referrer/logs), and there's no CSRF protection on the callback.
const url =
  `https://idp.example.com/authorize?response_type=token` + // implicit — removed in OAuth 2.1
  `&client_id=${clientId}` +
  `&redirect_uri=${redirectUri}` +
  `&scope=openid%20profile%20email%20admin`; // also over-broad
location.assign(url);
```

```typescript
// GOOD — authorization code + PKCE (S256) + state + nonce, least-privilege scopes.
import { randomBytes, createHash } from "node:crypto";

function b64url(buf: Buffer): string {
  return buf.toString("base64url");
}

// 1) Generate per-request secrets and stash them in the user's session (server-side or HttpOnly cookie).
const codeVerifier = b64url(randomBytes(64));                 // PKCE secret, never sent to /authorize
const codeChallenge = b64url(createHash("sha256").update(codeVerifier).digest());
const state = b64url(randomBytes(32));                        // CSRF binding
const nonce = b64url(randomBytes(32));                        // OIDC replay binding
await session.set({ codeVerifier, state, nonce });           // bind to THIS session

// 2) Send the user to the IdP.
const authorize = new URL("https://idp.example.com/authorize");
authorize.search = new URLSearchParams({
  response_type: "code",
  client_id: clientId,
  redirect_uri: registeredRedirectUri,    // must EXACTLY match a pre-registered value
  scope: "openid profile email",          // least privilege; no admin/write you don't need
  state,
  nonce,
  code_challenge: codeChallenge,
  code_challenge_method: "S256",          // never "plain"
}).toString();
// redirect to authorize.toString()
```

**Callback handling — verify `state`, exchange the code with the verifier, validate the id_token.**

```typescript
// GOOD — the callback handler. Every check here is load-bearing.
import { timingSafeEqual } from "node:crypto";

function safeEqual(a: string, b: string): boolean {
  const ba = Buffer.from(a), bb = Buffer.from(b);
  return ba.length === bb.length && timingSafeEqual(ba, bb); // CWE-208
}

export async function handleCallback(req: Request, session: Session): Promise<Response> {
  const u = new URL(req.url);
  const code = u.searchParams.get("code");
  const returnedState = u.searchParams.get("state") ?? "";
  const { codeVerifier, state, nonce } = await session.get();

  // 1) CSRF check: state must match the value we stored for THIS session.
  if (!code || !safeEqual(returnedState, state)) {
    return new Response("Invalid state", { status: 400 });
  }

  // 2) Exchange code for tokens, proving we started the flow via the PKCE verifier.
  const tokenRes = await fetch("https://idp.example.com/token", {
    method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      grant_type: "authorization_code",
      code,
      redirect_uri: registeredRedirectUri,   // must match the authorize request exactly
      client_id: clientId,
      code_verifier: codeVerifier,            // PKCE proof
      // confidential clients also send client_secret here (never in a public SPA)
    }),
  });
  const { id_token, access_token } = await tokenRes.json();

  // 3) Validate the id_token: pinned alg, iss, aud == client_id, exp, and nonce.
  const claims = await verifyIdToken(id_token, {
    issuer: "https://idp.example.com",
    audience: clientId,
    algorithms: ["RS256"],                    // allowlist; never trust header alg
    jwks: idpJwks,
  });
  if (!safeEqual(String(claims.nonce ?? ""), nonce)) {
    return new Response("Invalid nonce", { status: 400 }); // replay defense
  }

  await session.clearOneTimeValues();         // burn state/nonce/verifier
  await session.login(claims.sub);            // create the app session (HttpOnly cookie)
  return Response.redirect("/dashboard", 303);
}
```

**Resource server — validate the access token's audience and scope (Python / FastAPI-style).**

```python
# BAD — accepts any signed JWT, ignores audience and scope. A token minted for
# another service (or with no useful scope) sails right through. Confused deputy.
import jwt
def get_user(token: str):
    return jwt.decode(token, PUBLIC_KEY, algorithms=["RS256"])  # no aud, no scope check
```

```python
# GOOD — verify signature, issuer, audience (THIS API), expiry, and required scope.
import jwt
from jwt import PyJWKClient

JWKS = PyJWKClient("https://idp.example.com/.well-known/jwks.json")

def verify_access_token(token: str, required_scope: str) -> dict:
    signing_key = JWKS.get_signing_key_from_jwt(token).key  # selects by kid
    claims = jwt.decode(
        token,
        signing_key,
        algorithms=["RS256"],                 # pinned allowlist (CWE-347 defense)
        audience="https://api.stockpickers.app",  # must be OUR audience
        issuer="https://idp.example.com",
        options={"require": ["exp", "iat", "aud", "iss"]},
    )
    scopes = set(claims.get("scope", "").split())
    if required_scope not in scopes:
        raise PermissionError("insufficient_scope")  # least privilege
    return claims
```

### Defense in Depth

- **Prefer a BFF for first-party web apps.** Tokens live server-side; the browser only ever holds an `HttpOnly`, `Secure`, `SameSite` cookie. This neutralizes token-stealing XSS, which is the dominant SPA-token risk. (Supabase's `@supabase/ssr` follows this shape — the session is a cookie, not a `localStorage` token.)
- **Short access-token TTL + refresh-token rotation** with reuse detection: revoke the whole token family if a rotated refresh token is replayed.
- **PAR (Pushed Authorization Requests, RFC 9126)** and **`request` JWTs** to integrity-protect authorization parameters where the IdP supports them.
- **Sender-constrained tokens** (DPoP, RFC 9449, or mTLS) so a stolen bearer token is useless without the binding key — strongly recommended by RFC 9700.
- **Strict CORS allow-list** on the resource server (the investing API already drives CORS from env) so a malicious origin can't ride a user's tokens.
- **Edge controls**: Cloudflare WAF / bot management in front of `/authorize` and `/token` callbacks; rate-limit the token endpoint (cross-ref 38-rate-limiting-and-dos).

### Detection & Monitoring

- **Log the auth lifecycle with structure**: authorize start, callback outcome, token exchange result, `state`/`nonce` mismatches, and `redirect_uri` rejections. A spike in `state` failures is an attempted login-CSRF or scanner.
- **Alert on `redirect_uri` and `aud` validation failures** — these are almost always attacks or misconfig, never normal traffic.
- **Watch for token reuse / refresh-replay** (rotation reuse detection) and impossible-travel on the resulting sessions.
- **Track scope grants**; alert when a client suddenly requests broader scopes than its baseline.
- Cross-ref 55-logging-monitoring-detection for the OWASP A09 logging angle.

## How to Apply

### Decision Checklist

1. **Do I need login or API access?** Login → **OIDC**, validate the `id_token`. API access on the user's behalf → OAuth access token, validate `aud`/`scope`. Don't use a bare access token as proof of identity.
2. **What kind of client am I?**
   - **Confidential** (has a backend that can hold a secret) → authorization code + PKCE **+ client secret**. Prefer this; consider a BFF.
   - **Public** (SPA, mobile, desktop) → authorization code + PKCE **only**; there is no real secret. Never ship a "client secret" in browser/app code.
3. **Which flow?** Always **authorization code + PKCE (S256)** for interactive users. **`client_credentials`** for machine-to-machine (no user). Never implicit, never ROPC.
4. **Where do tokens live?** Server-side / BFF cookie by default. If client-side is unavoidable, in memory only — never `localStorage`/`sessionStorage`.
5. **Is `redirect_uri` locked down?** Exactly pre-registered, exact-match validated, HTTPS (loopback exception for native).
6. **Are `state` and `nonce` present, bound to the session, single-use, and verified?**
7. **Does my resource server check `aud` (its own), `scope`, `iss`, `exp`, and a pinned `alg`?**

### Common Mistakes

1. **Using the implicit grant** (still in old SPA tutorials) — tokens leak via the URL fragment; removed in OAuth 2.1.
2. **Using ROPC / password grant** — hands the user's password to the client, defeating delegation; removed in OAuth 2.1.
3. **Skipping PKCE** on a public client because "we have a client secret" — a shipped secret isn't secret.
4. **Loose `redirect_uri` matching** (prefix, wildcard, trusting `?next=`/fragment) → open redirect → code/token theft. The #1 OAuth bug.
5. **Omitting or not verifying `state`** → login CSRF / account linking.
6. **Omitting `nonce`** in OIDC → id_token replay.
7. **Treating an access token as an identity** — it's for the API, not for "who is this user." Use the id_token.
8. **Not checking `aud`** at the resource server → accepting tokens minted for another service (confused deputy).
9. **Over-broad scopes** requested "just in case," widening every breach's blast radius.
10. **Storing tokens in `localStorage`** — any XSS exfiltrates them silently.
11. **Trusting the JWT header `alg`** when validating the id_token — enables `alg:none` and RS256↔HS256 confusion (CVE-2015-9235 class).

### Integration with Other Topics

- `05-authentication-fundamentals` — OAuth/OIDC is the federated authN building block; session-vs-token decisions live there.
- `06-authorization-access-control` — scopes/audience are *authorization*; granting a token isn't the same as allowing an action.
- `09-csrf` — `state` is the OAuth-specific CSRF defense; same root cause, same class of fix.
- `12-session-cookie-security` — the `HttpOnly`/`Secure`/`SameSite` cookie a BFF hands the browser after a successful flow.
- `16-nextjs-middleware-authz` — where `web/middleware.ts` refreshes the Supabase session minted by Google OAuth on every request.
- `28-supabase-rls` — RLS enforces authorization on top of the OAuth-authenticated `auth.uid()`; the `service_role` key bypasses it and must be guarded as a machine credential.
- `37-api-keys-and-tokens` — bearer-token mechanics and the machine-auth (`client_credentials`) side.
- `36-jwt-security` — deep dive on validating the id_token/access-token JWT (alg pinning, `kid`, claims).
- `38-rate-limiting-and-dos` — protect the `/token` and callback endpoints from abuse.
- `52-securing-vibecoded-checklist` — quick gate to catch missing PKCE/`state`/`redirect_uri` checks in generated OAuth code.

## Resources

### Essential Reading

- **OAuth 2.0 Security Best Current Practice (RFC 9700)** — the current, authoritative hardening guide; read this first.
- **OAuth 2.1 draft (`draft-ietf-oauth-v2-1`)** — the consolidated, PKCE-required profile (work in progress; not yet a final RFC).
- **RFC 6749 / RFC 6750** (OAuth core + Bearer), **RFC 7636** (PKCE), **RFC 8252** (native apps), **RFC 9126** (PAR), **RFC 9449** (DPoP).
- **OpenID Connect Core 1.0** — id_token, `nonce`, and claim validation rules.
- **OWASP API Security Top 10 2023 — API2:2023 Broken Authentication.**

### Online Resources

- OAuth 2.0 Security BCP (RFC 9700): https://datatracker.ietf.org/doc/rfc9700/
- OAuth 2.1 draft: https://datatracker.ietf.org/doc/draft-ietf-oauth-v2-1/
- OWASP API Security Top 10 2023: https://owasp.org/API-Security/editions/2023/en/0x11-t10/
- PortSwigger OAuth labs: https://portswigger.net/web-security/oauth · JWT algorithm confusion: https://portswigger.net/web-security/jwt/algorithm-confusion
- oauth.net (flows, grant overview): https://oauth.net/2/
- CVE-2022-21449 (Psychic Signatures): https://nvd.nist.gov/vuln/detail/CVE-2022-21449

### Practice Exercises

1. **Build the flow**: implement authorization code + PKCE (S256) + `state` + `nonce` against a real IdP (Google or a test OIDC provider). Confirm the callback rejects a tampered `state` and a replayed `nonce`.
2. **Break a loose redirect**: stand up a provider that matches `redirect_uri` by prefix, then steal a code via `https://yourapp.example.com.evil.test/cb`. Fix it with exact-match validation and re-test.
3. **Audience check**: mint an access token for service A and confirm service B rejects it on `aud`; then confirm B accepts a correctly-audienced token only with the required scope.
4. **Kill the implicit grant**: take a SPA using the implicit flow, observe the token in the URL fragment and browser history, then migrate it to code + PKCE with tokens held by a BFF cookie.
5. **id_token validation**: write a verifier that pins `algorithms`, checks `iss`/`aud`/`exp`/`nonce`, and rejects `alg:none` and an RS256 token re-signed as HS256 with the public key (CVE-2015-9235 class).
6. **Supabase trace**: follow the investing Google OAuth flow through `@supabase/ssr` and `web/middleware.ts`; identify exactly where `state`/PKCE are handled and where the resulting session cookie is set and refreshed.
