# JWT Security

> **Category**: api-auth-security · **Stack**: API · **OWASP/CWE**: OWASP API2:2023 Broken Authentication · CWE-287 (Improper Authentication) · CWE-347 (Improper Verification of Cryptographic Signature) · CWE-345 (Insufficient Verification of Data Authenticity) · **Severity**: Critical · **Investing-relevance**: Supabase issues JWT access tokens for OAuth sessions; the api.stockpickers.app Worker uses static bearer secrets today, but any move to user-scoped JWT verification at the edge must pin algorithms and validate `iss`/`aud`/`exp` against Supabase's JWKS.

## Profile

### What It Is

A JSON Web Token (JWT, RFC 7519) is a signed — and optionally encrypted — bundle of claims passed between parties. The signed form (a JWS, RFC 7515) is by far the most common and is three Base64URL segments joined by dots:

```
header.payload.signature
eyJhbGciOiJSUzI1NiIsImtpZCI6ImFiYyJ9.eyJzdWIiOiJ1XzEyMyIsImV4cCI6MTcyMH0.<sig>
```

- **Header** — `{ "alg": "RS256", "kid": "abc", "typ": "JWT" }`. `alg` names the signature algorithm; `kid` selects the verification key.
- **Payload** — the claims: registered ones (`iss`, `sub`, `aud`, `exp`, `nbf`, `iat`, `jti`) plus app-specific ones (roles, tenant, scopes).
- **Signature** — keyed hash (HMAC for `HS*`) or asymmetric signature (RSA/ECDSA/EdDSA for `RS*`/`ES*`/`EdDSA`) over `base64url(header) + "." + base64url(payload)`.

The two crucial facts: **the payload is signed, not encrypted** — anyone can read it by Base64-decoding — and **the only thing standing between an attacker and a forged token is correct signature verification on your side**. Almost every serious JWT incident is a verification flaw, not a crypto-primitive break.

### Why It Matters (impact / blast radius)

A JWT is a bearer credential: whoever holds a valid one *is* the user, for as long as it lives. Get verification wrong and the consequences are total:

- **Identity forgery.** `alg=none` or RS/HS algorithm confusion lets an attacker mint a token claiming `sub` = any user (or `role: admin`) and have your server accept it. This is full authentication bypass — API2:2023 Broken Authentication.
- **No natural revocation.** Unlike a session row you can delete, a stateless JWT is valid until `exp`. A leaked long-lived token is a standing backdoor; a stolen signing key forges *every* identity until you rotate.
- **Privilege escalation via claims.** If you trust an `is_admin` or `tenant_id` claim that the user could influence at issuance, you get vertical/horizontal escalation (adjacent to CWE-639 BOLA/IDOR).
- **Blast radius scales with sharing.** A microservice fleet that all trusts the same JWT means one verification bug exposes the whole mesh.

### Where It Appears (affected stacks/components)

- **API gateways and backends** verifying `Authorization: Bearer <jwt>` on every request.
- **OAuth 2.0 / OIDC**: access tokens (often JWT) and ID tokens (always JWT) from identity providers.
- **Supabase / Auth0 / Cognito / Clerk / Firebase**: all issue JWTs; Supabase access tokens are JWTs signed with a project secret (legacy HS256) or, increasingly, asymmetric keys exposed via a JWKS endpoint.
- **Service-to-service auth** in microservices and edge functions (Cloudflare Workers, Lambda@Edge).
- **Any library doing `jwt.verify` / `jwt.decode`** — Node `jsonwebtoken`/`jose`/`fast-jwt`, Python `PyJWT`/`python-jose`, Go `golang-jwt`, Java `nimbus-jose-jwt`.

For the *investing* project: Supabase Google OAuth produces JWT access/refresh tokens that `@supabase/ssr` stores in cookies and `web/middleware.ts` refreshes per request. The backend Worker currently authenticates internal callers with static bearer secrets (`FULLSCAN_SECRET`, `GEOMONITOR_TOKEN`) rather than user JWTs — but if it ever verifies Supabase user JWTs to scope writes, every rule in this file applies, and it must verify against Supabase's published keys, never the `service_role` key.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP API2:2023** — Broken Authentication (CWE-287).
- **CWE-347** — Improper Verification of Cryptographic Signature (algorithm confusion, `alg=none`).
- **CWE-287** — Improper Authentication.
- **CWE-345** — Insufficient Verification of Data Authenticity (accepting unverified or under-validated tokens).
- **CVE-2015-9235** — `jsonwebtoken` < 4.2.2 (header `alg` trusted by default; RS/HS confusion). GHSA-c7hr-j4mj-j2w6.
- **CVE-2023-48223** — `fast-jwt` < 3.3.2 (`BEGIN RSA PUBLIC KEY` PEM header bypass enabling RS/HS confusion). GHSA-c2ff-88x2-x9pg.
- **CVE-2022-21449** — "Psychic Signatures," Java 15–18 ECDSA accepts `r=s=0`; forges ES256-signed JWTs. Fixed in Oracle April 2022 CPU.

## Attack Surface & Techniques

### Attack Vectors

1. **`alg=none` (unsigned token).** Attacker rewrites the header to `{"alg":"none"}` and drops the signature segment. A verifier that honors the header-declared algorithm accepts the unsigned token, so any claims are trusted. Variants use case (`None`, `NoNE`) or a trailing dot to dodge naive string checks.
2. **RS256 ↔ HS256 algorithm confusion.** The server expects RS256 and holds an RSA *public* key (which is public). The attacker changes the header to `HS256` and signs the token using that public key *as the HMAC secret*. A verifier that picks the algorithm from the header will HMAC-verify with the public key and accept the forgery. PortSwigger's lab is the canonical demo.
3. **Weak / brute-forced HMAC secret.** `HS256` with a short, guessable, or dictionary secret (`secret`, `changeme`, a default) can be cracked offline with `hashcat`/`jwt_tool`, then used to mint arbitrary tokens.
4. **`kid` injection.** The `kid` header chooses a key. If you build a file path or SQL lookup from `kid` without validation, you get path traversal (`kid: ../../dev/null` → empty key → forgeable) or SQL injection that returns an attacker-known key.
5. **`jku` / `x5u` header trust.** If the verifier fetches a key set from a URL in the token header, an attacker points it at a server they control and supplies their own public key. Never trust header-supplied key locations.
6. **Missing claim validation.** Accepting expired tokens (no `exp` check), tokens not yet valid (no `nbf`), tokens for another audience/service (no `aud`), or tokens from an untrusted issuer (no `iss`) — each enables replay or cross-service token reuse.
7. **ECDSA `r=s=0` (Psychic Signatures, CVE-2022-21449).** A flawed implementation accepts a signature of all zeros, forging any ES256 token without a key.
8. **Token theft via XSS / logging.** A JWT in `localStorage` is readable by any injected script (CWE-79 leads here); JWTs logged in plaintext or sent as URL query params leak into logs, proxies, and Referer headers.

### Real-World Examples / CVEs

- **CVE-2015-9235** — npm `jsonwebtoken` **< 4.2.2** allowed the verifier to accept the algorithm declared in the token header by default, enabling RS→HS confusion and `alg=none`. Fixed by requiring an explicit `algorithms` allowlist. (GHSA-c7hr-j4mj-j2w6.)
- **CVE-2023-48223** — npm `fast-jwt` **< 3.3.2**: a token presenting a PEM `BEGIN RSA PUBLIC KEY` header could bypass the algorithm check and trigger RS/HS confusion. Fixed in **3.3.2**. (GHSA-c2ff-88x2-x9pg.)
- **CVE-2022-21449 ("Psychic Signatures")** — the JDK's ECDSA verification in **Java 15, 16, 17, and 18** accepted signatures where both `r` and `s` are zero, so an empty/zero signature validated against any key. This forges ES256/ES384/ES512 JWTs (and SAML/OIDC assertions) with no private key. Fixed in Oracle's **April 2022 CPU**; upgrade the JRE.
- **CVE-2026-22817** — Hono's JWK/JWKS verify middleware fell back to the **unverified** JWT header's `alg` when the selected JWK omitted its (optional) `alg` field, enabling RS→HS algorithm confusion and token forgery / auth bypass. Fixed in **Hono ≥ 4.11.4**, which requires `alg` to be specified explicitly. (GHSA-f67f-6cw9-8mq4; published Jan 2026.) Treat aggregator-blog write-ups with caution and confirm version ranges against NVD/GitHub Advisories before acting.

### Threat Model (who, what, severity)

- **Who:** any remote, unauthenticated attacker who can submit a token — plus insiders or supply-chain actors who can reach signing keys. No special access is needed for `alg=none`/confusion: a browser and the public key (when asymmetric) suffice.
- **What:** forge tokens for arbitrary identities/roles → full authentication bypass and privilege escalation; replay stolen or expired tokens; reuse a token minted for service A against service B.
- **Severity:** **Critical**. These are pre-auth, network-exploitable, low-complexity flaws with high confidentiality and integrity impact. A signing-key compromise is catastrophic and slow to recover from (rotate keys, invalidate everything).
- **Likelihood:** high where libraries are outdated or verify calls omit an `algorithms` allowlist; moderate elsewhere. Algorithm-confusion scanners and `jwt_tool` make exploitation cheap and automatable.

## Mitigations

### Primary Defenses

- [ ] **Pin an explicit `algorithms` allowlist on every verify call** (e.g. `['RS256']`). Never let the token header choose the algorithm.
- [ ] **Reject `alg=none` and empty signatures** — case-insensitively (`none`, `None`, `NoNE`). The allowlist above does this implicitly; do not special-case it back in.
- [ ] **Use one algorithm family per key.** If you verify with an RSA public key, only `RS*`/`PS*` are valid — never HMAC. Keep HMAC secrets and RSA keys in separate code paths.
- [ ] **Validate every claim:** `exp` (not expired), `nbf`/`iat` (not future, allow small clock skew ~30–60 s), `iss` (trusted issuer), `aud` (this service), and `sub`. Reject on any failure.
- [ ] **Resolve `kid` only against a trusted, pre-fetched key set (JWKS).** Never use `kid`, `jku`, or `x5u` to load keys from attacker-controllable locations.
- [ ] **Prefer asymmetric signing (RS256/ES256/EdDSA)** so verifiers hold only public keys. If you must use HMAC, use a high-entropy secret (≥ 256 bits, random) and never expose it.
- [ ] **Keep access tokens short-lived** (5–15 min) and pair them with rotating refresh tokens (reuse detection). This bounds the damage of a leak.
- [ ] **Store tokens safely:** browser sessions in `HttpOnly`, `Secure`, `SameSite` cookies — not `localStorage`. Never put JWTs in URLs.
- [ ] **Keep JWT libraries patched** and scanned (Dependabot/Renovate, `npm audit`, `osv-scanner`).

### Secure Code Patterns

**Node / TypeScript — verifying an asymmetric JWT against a JWKS (e.g. an OIDC/Supabase issuer):**

```typescript
// BAD: trusts the algorithm declared in the token header, and skips claim checks.
// An attacker can send alg=none, or HS256-sign with the RSA public key (RS/HS confusion).
import jwt from 'jsonwebtoken'

function verifyBad(token: string, key: string) {
  // No `algorithms` allowlist -> header chooses the alg. CVE-2015-9235 class.
  return jwt.verify(token, key) // also: no audience/issuer/exp validation
}
```

```typescript
// GOOD: pin algorithms, resolve keys from a trusted JWKS by `kid`,
// and validate issuer / audience / expiry. Uses `jose` (actively maintained).
import { createRemoteJWKSet, jwtVerify } from 'jose'

const ISSUER = 'https://<project>.supabase.co/auth/v1'
const AUDIENCE = 'authenticated'
// Fetched + cached from the issuer's published keys. `kid` selects a key
// only from THIS set — never from a header-supplied URL.
const JWKS = createRemoteJWKSet(new URL(`${ISSUER}/.well-known/jwks.json`))

export async function verifyAccessToken(token: string) {
  const { payload } = await jwtVerify(token, JWKS, {
    algorithms: ['RS256', 'ES256'], // allowlist: rejects `none` and HMAC confusion
    issuer: ISSUER,                 // checks `iss`
    audience: AUDIENCE,             // checks `aud`
    clockTolerance: 30,             // seconds of skew; `exp`/`nbf` enforced by jose
  })
  return payload // safe to read claims AFTER verification
}
```

**Symmetric (HS256) verification — only when you also issue the token and control the secret:**

```typescript
// GOOD: HS256 with a strong secret and a pinned algorithm. The secret must be
// random, >= 256 bits, and never shipped to a verifier that also holds a public key.
import { jwtVerify } from 'jose'

const secret = new TextEncoder().encode(process.env.JWT_HS256_SECRET!) // 32+ random bytes

export async function verifyHs(token: string) {
  const { payload } = await jwtVerify(token, secret, {
    algorithms: ['HS256'],     // ONLY HS256 — no asymmetric algs on this path
    issuer: 'investing-api',
    audience: 'investing-clients',
  })
  return payload
}
```

**Python — `PyJWT` with an explicit allowlist and claim validation:**

```python
# BAD: decode without verifying, or verify without pinning algorithms.
import jwt
def read_token_bad(token: str):
    # No signature check at all -> attacker controls every claim.
    return jwt.decode(token, options={"verify_signature": False})
```

```python
# GOOD: pin algorithms; require and validate iss/aud/exp.
import jwt
from jwt import PyJWKClient

JWKS = PyJWKClient("https://<project>.supabase.co/auth/v1/.well-known/jwks.json")

def verify_token(token: str) -> dict:
    signing_key = JWKS.get_signing_key_from_jwt(token).key  # kid resolved from trusted JWKS
    return jwt.decode(
        token,
        signing_key,
        algorithms=["RS256", "ES256"],          # never accept the header's alg blindly
        audience="authenticated",
        issuer="https://<project>.supabase.co/auth/v1",
        options={"require": ["exp", "iat", "aud", "iss", "sub"]},
        leeway=30,                                # clock-skew tolerance
    )
```

### Defense in Depth

JWT verification is one layer; never let it be the only one.

1. **Asymmetric keys + JWKS rotation.** Issuers sign with a private key; verifiers fetch public keys from a JWKS and honor key rotation via `kid`. A leaked verifier never gains signing power.
2. **Short access tokens + rotating refresh tokens.** Issue access tokens that live minutes and refresh tokens that are single-use: each refresh returns a new refresh token and invalidates the old one. If a refresh token is presented twice (reuse), treat the whole family as compromised, revoke it, and force re-login. This is the OAuth 2.0 / RFC 9700 recommended pattern and gives you practical revocation despite statelessness.
3. **Server-side authorization after authentication.** A verified JWT proves *who*; it does not decide *what they may touch*. Re-check object-level access at the data layer (Supabase RLS, `28-supabase-rls`) so a forged or over-scoped token still reads zero rows.
4. **Token binding / sender constraint** (advanced): DPoP or mTLS-bound tokens make a stolen bearer token useless without the holder's key.
5. **Audience scoping.** Mint distinct `aud` values per service so a token for service A cannot be replayed against service B.
6. **Don't overload JWTs.** Keep payloads minimal (an opaque `sub` plus coarse scopes). Sensitive or fast-changing data does not belong in a token you cannot revoke instantly.

### Detection & Monitoring

- **Alert on `alg=none` / unexpected algorithms.** Any inbound token whose header `alg` is `none` or outside your allowlist is an attack attempt — log and reject loudly.
- **Track verification-failure rates** per client/IP; spikes signal forgery/brute-force (cracking an HS256 secret produces many failed attempts first).
- **Watch for expired/`nbf`-future token submissions** at scale — replay or clock manipulation.
- **Monitor refresh-token reuse** — a reused (already-rotated) refresh token is a strong theft signal; auto-revoke the family and alert.
- **Audit JWKS fetch destinations** — verifiers should only ever pull keys from your known issuer host; alert on any other.
- **Dependency scanning** for `jsonwebtoken`, `fast-jwt`, `jose`, `PyJWT`, `python-jose`, `golang-jwt`, JDK ECDSA advisories.

## How to Apply

### Decision Checklist

- Does **every** `verify`/`decode` call pass an explicit `algorithms` allowlist? (If not, fix this first — it closes `alg=none` and RS/HS confusion at once.)
- Are you verifying with a **public** key while allowing any HMAC algorithm anywhere? That is the confusion bug — separate the paths.
- Are `exp`, `nbf`/`iat`, `iss`, `aud`, and `sub` all validated, with a small clock-skew leeway?
- Is `kid` resolved **only** against a pre-fetched, trusted JWKS — and are `jku`/`x5u` ignored?
- If symmetric: is the secret random and ≥ 256 bits, and kept off any verifier that holds public keys?
- Are access tokens short-lived with **rotating, reuse-detecting** refresh tokens?
- Where do browser tokens live — `HttpOnly` cookies (good) or `localStorage` (XSS-exposed)?
- Is there a revocation story (refresh rotation, a `jti` denylist, or key rotation) for "this token must die now"?
- Is the JWT library current and scanned? Is the JRE patched against CVE-2022-21449 if you use ECDSA on Java?

### Common Mistakes

1. **No `algorithms` allowlist** on verify — the single most dangerous omission; it re-enables `alg=none` and RS/HS confusion (the CVE-2015-9235 class).
2. **Using `decode` where you meant `verify`.** `jwt.decode(...)` / `verify_signature: False` reads claims without checking the signature; an attacker controls every field.
3. **Reading claims before verifying.** Trusting `payload.role` from an unverified token. Verify first, then read.
4. **Reusing one key/secret for signing and as an HMAC secret**, or shipping an RSA public key to a path that also accepts HMAC.
5. **Skipping `aud`/`iss`** so a token minted for another service or environment is silently accepted.
6. **Long-lived access tokens with no revocation** — a leaked token is then a multi-hour or multi-day backdoor.
7. **Storing JWTs in `localStorage`** or passing them in URLs, exposing them to XSS, logs, proxies, and Referer headers.
8. **Trusting `kid`/`jku`/`x5u` to locate keys**, enabling path traversal, SQLi, or attacker-hosted key sets.
9. **Putting secrets or PII in the payload** and assuming it is hidden — it is only Base64, not encrypted.
10. **Forgetting clock skew** (rejecting valid tokens) or, worse, disabling `exp` checks to "fix" skew.

### Integration with Other Topics

- `37-api-keys-and-tokens` — static bearer tokens (the investing Worker's current model) and timing-safe comparison; JWTs are the user-scoped alternative.
- `35-oauth2-oidc` / OAuth family — where access/ID tokens come from; OAuth 2.1 + PKCE and RFC 9700 drive the short-token + rotating-refresh pattern.
- `38-rate-limiting-and-dos` — throttle token endpoints and verification failures to blunt HMAC-secret brute force and credential stuffing (CWE-307/CWE-770).
- `16-nextjs-middleware-authz` — middleware refreshes Supabase JWT sessions but must not be the sole authz gate; re-verify at the data layer.
- `28-supabase-rls` — the authorization backstop; a verified JWT still gets RLS-checked per row.
- `11-security-headers-csp` / `08-xss` — prevent the XSS that steals tokens from the browser in the first place.
- `40-dependency-supply-chain` — scanning/pinning to catch JWT-library advisories fast.
- `52-securing-vibecoded-checklist` — quick audit gate to ensure generated verify calls pin algorithms and validate claims.

## Resources

### Essential Reading

- RFC 7519 (JWT), RFC 7515 (JWS), RFC 7518 (JWA) — the normative specs; read the "Security Considerations" sections.
- RFC 8725 — JSON Web Token Best Current Practices (explicit algorithm typing, `alg=none`, confusion).
- OWASP API Security Top 10:2023 — API2:2023 Broken Authentication.
- OWASP JWT for Java / JSON Web Token Cheat Sheet (validation checklist; language-agnostic).
- RFC 9700 — OAuth 2.0 Security Best Current Practice (token lifetimes, refresh rotation).

### Online Resources

- PortSwigger Web Security Academy — JWT attacks (algorithm confusion labs): https://portswigger.net/web-security/jwt
- NVD — CVE-2022-21449: https://nvd.nist.gov/vuln/detail/CVE-2022-21449
- GitHub Advisory — CVE-2023-48223 (`fast-jwt`): https://github.com/advisories/GHSA-c2ff-88x2-x9pg
- GitHub Advisory — CVE-2015-9235 (`jsonwebtoken`): https://github.com/advisories/GHSA-c7hr-j4mj-j2w6
- CWE-347: https://cwe.mitre.org/data/definitions/347.html · CWE-287: https://cwe.mitre.org/data/definitions/287.html
- `jwt.io` (decode/inspect) and the `jwt_tool` project (testing, **never paste production tokens** into web tools).

### Practice Exercises

1. **`alg=none` bypass.** On a throwaway API that verifies without an allowlist, strip the signature and set `alg` to `none`/`None`; confirm acceptance. Add `algorithms: ['RS256']` and confirm rejection.
2. **RS/HS confusion.** With a known RSA public key, forge an HS256 token signing with that public key as the HMAC secret against a misconfigured verifier; then fix the verifier to pin `RS256` and re-test.
3. **Claim validation.** Write tests asserting that expired (`exp` past), not-yet-valid (`nbf` future), wrong-`aud`, and wrong-`iss` tokens are all rejected, with a defined clock-skew leeway.
4. **JWKS + `kid`.** Implement verification that fetches a JWKS and resolves `kid` only from that set; prove a token with a header-supplied `jku` pointing elsewhere is rejected.
5. **Refresh rotation.** Build a refresh flow that issues a new refresh token each use, detects reuse of a rotated token, and revokes the whole family on reuse; write a test that simulates a stolen-then-replayed refresh token.
6. **Storage audit.** Move a sample app's tokens from `localStorage` to `HttpOnly`/`Secure`/`SameSite` cookies and verify an injected script can no longer read them.
