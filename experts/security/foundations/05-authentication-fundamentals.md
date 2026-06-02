# Authentication Fundamentals

> **Category**: foundations · **Stack**: Cross · **OWASP/CWE**: OWASP A07:2021 (Identification and Authentication Failures), CWE-287, CWE-307, CWE-916, CWE-521, CWE-640 · **Severity**: Critical · **Investing-relevance**: Supabase Google OAuth is the only human-facing login; bearer-secret machine auth (FULLSCAN_SECRET, GEOMONITOR_TOKEN) protects write endpoints with no rate limiting.

## Profile

### What It Is

Authentication (authN) answers **"are you who you claim to be?"** It is distinct from two neighbors people constantly conflate:

- **Identity** = the claim ("I am user `8f2c…`"). A username, email, or `sub` claim is just an identifier — anyone can *assert* one.
- **Authentication** = proving that claim with one or more **factors**: something you *know* (password), *have* (TOTP seed, passkey, security key), or *are* (biometric, which in practice unlocks a *have* factor on-device).
- **Authorization** (authZ) = "what may you do?" — covered in topic `06-authorization-access-control`. Authenticating a user does **not** grant access; that is a separate decision.

This file covers the full authN lifecycle: credential storage, multi-factor authentication (MFA), the session-vs-token decision, account recovery, and defenses against credential stuffing and brute force.

### Why It Matters (impact / blast radius)

Authentication is the front door. A broken lock is not one bug — it is a master key:

- **Account takeover (ATO)** exposes everything that account can reach: portfolio data, PII, payment instruments, admin panels.
- **Credential reuse cascades.** Users reuse passwords; a breach elsewhere becomes a breach here via credential stuffing.
- **Plaintext / weak password storage** turns one database leak into permanent compromise of every user across every site they reuse that password on. This is a *legal* and reputational event (GDPR, CCPA, breach-notification laws), not just a technical one.
- **Machine credentials** (bearer tokens, API keys) have the same blast radius without a human to notice anomalies. In the investing API, a leaked `FULLSCAN_SECRET` lets an attacker trigger `POST /api/regenerate` at will — and there is **no rate limiting** on that path.

### Where It Appears (affected stacks/components)

- **Web login flows**: Next.js App Router + `@supabase/ssr`; the Supabase-hosted OAuth/password flows; `web/middleware.ts` session refresh.
- **API machine-to-machine auth**: Hono on Cloudflare Workers, bearer tokens compared in `src/services/auth.ts` (timing-safe — good).
- **Password databases**: any service storing user secrets (Supabase Auth manages this for you with `bcrypt`; if you ever roll your own, the rules below are non-negotiable).
- **Session stores / token issuers**: cookies, JWTs, refresh-token rotation.
- **Recovery flows**: email reset links, OTP, support-desk processes — historically the weakest link.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10 2021 — A07: Identification and Authentication Failures** (primary baseline). In the **2025** edition this is **A07: Authentication Failures**. State which edition you target.
- **CWE-287** Improper Authentication · **CWE-307** Improper Restriction of Excessive Authentication Attempts · **CWE-916** Use of Password Hash With Insufficient Computational Effort · **CWE-521** Weak Password Requirements · **CWE-640** Weak Password Recovery Mechanism.
- **NIST SP 800-63B-4** (finalized 31 Jul 2025) — Digital Identity Guidelines, authenticators and AAL1–3.
- **OWASP ASVS v5.0.0** (May 2025) — Chapter on Authentication for verification requirements.

## Attack Surface & Techniques

### Attack Vectors

- **Credential stuffing**: replaying username/password pairs from third-party breaches. High success rate because of password reuse. Looks like normal logins, just at scale and from many IPs.
- **Brute force / password spraying**: spraying tries a few common passwords across *many* accounts to dodge per-account lockout. CWE-307.
- **Weak / no rate limiting**: unlimited login or OTP attempts, or unlimited triggering of an unauthenticated-but-secret endpoint.
- **Phishing / MITM** of OTP and passwords. TOTP and SMS OTP are **phishable** (the user types a code into a fake site, which relays it). WebAuthn/passkeys are **phishing-resistant** because the credential is bound to the origin.
- **Hash cracking** after a DB leak — feasible against MD5/SHA-1/unsalted/low-cost hashes; designed to be infeasible against properly tuned Argon2id/bcrypt.
- **Session attacks**: session fixation, token theft via XSS, missing `HttpOnly`/`Secure`/`SameSite`, no rotation on privilege change.
- **Account-recovery abuse**: predictable reset tokens, reset links that don't expire, host-header injection redirecting reset emails, and social-engineering the support desk.
- **SIM swapping / SMS interception**: why SMS is the *weakest* second factor.
- **JWT pitfalls**: `alg:none`, accepting unverified signatures, no expiry, no revocation.

### Real-World Examples / CVEs

- **Credential stuffing at scale** is the canonical A07 incident class — the 2018–2020 wave against retail and streaming accounts drove the industry to mandatory MFA and breached-password screening. (No single CVE; it is a systemic design failure.)
- **CVE-2021-44228 (Log4Shell)** — included here only as a contrast: when an *unauthenticated* path (logging a crafted header) leads to RCE, authentication never gets a chance to help. CWE-502/CWE-917; affected Log4j2 2.0-beta9 → 2.14.1; first fixed in 2.15.0 (incomplete), fully mitigated in 2.16.0 / 2.12.2 (Java 7), with 2.17.0 (CVE-2021-45105) and **2.17.1 recommended**; CVSS 10.0. Lesson: defense in depth — never assume the auth layer is the only gate.

> Do not cite CVE numbers you cannot verify. For most authN weaknesses there is no CVE; they are design/config defects. Describe the issue class instead of inventing an ID.

### Threat Model (who, what, severity)

| Who | What they want | Vector | Severity |
| --- | --- | --- | --- |
| Opportunistic bot operator | Working account credentials to resell | Credential stuffing against login | High |
| Targeted attacker | A specific high-value account (admin, large portfolio) | Spear-phishing OTP, recovery-flow abuse | Critical |
| Insider / leaked dump | Crack all passwords offline | Weak/uncSalted hashes after a DB leak | Critical |
| Network attacker | Hijack a live session | Token theft via XSS, missing cookie flags | High |
| Script kiddie | Hit unprotected endpoints | No rate limiting on `POST /api/regenerate` | Medium–High |

## Mitigations

### Primary Defenses

- [ ] **Don't build authN yourself if you can avoid it.** Use Supabase Auth, an OIDC provider, or a managed IdP. Rolling your own is the #1 source of A07 bugs.
- [ ] **Store passwords with a memory-hard, salted hash.** Argon2id preferred; bcrypt acceptable for legacy. Never MD5, SHA-1, SHA-256-without-KDF, or "encrypted" passwords. (Params below.)
- [ ] **Enforce a per-user random salt** (the libraries do this automatically). A pepper is optional and must live outside the DB (env/secret store).
- [ ] **Screen new/changed passwords against breach corpora** (e.g. Have I Been Pwned k-anonymity range API) instead of imposing arbitrary composition rules. Per NIST 800-63B-4: allow long passphrases, no forced periodic rotation, no composition mandates.
- [ ] **Offer and encourage MFA.** Prefer **passkeys/WebAuthn** (phishing-resistant) → TOTP → push. Treat **SMS as a last resort**, not a default.
- [ ] **Rate-limit and throttle** login, OTP verification, and recovery — per account *and* per IP, with exponential backoff. Add CAPTCHA/PoW on suspicious bursts. (The investing `POST` endpoints currently have none — fix that.)
- [ ] **Generic error messages.** "Invalid email or password" — never reveal which was wrong (CWE-203, account enumeration).
- [ ] **Harden session/token handling**: short-lived access tokens, rotating refresh tokens, `HttpOnly` + `Secure` + `SameSite` cookies, rotate session ID on login and on privilege escalation.
- [ ] **Constant-time comparison** for secrets, OTPs, and bearer tokens (the investing API does this in `src/services/auth.ts`).
- [ ] **Secure recovery**: single-use, short-TTL (≤15 min), high-entropy tokens; re-auth before email/password change; never email the password.

### Secure Code Patterns

**Password hashing (Python) — use current OWASP-recommended parameters.**

```python
# BAD — fast, unsalted hash. A DB leak = every password cracked in minutes.
import hashlib
def store_password(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()  # CWE-916 / CWE-759
```

```python
# GOOD — Argon2id with OWASP-recommended parameters (per-user salt is automatic).
# pip install argon2-cffi
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

# OWASP Password Storage Cheat Sheet: m=19456 KiB (19 MiB), t=2, p=1.
ph = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)

def store_password(pw: str) -> str:
    return ph.hash(pw)  # encodes algorithm, params, and salt in the string

def verify_password(stored_hash: str, pw: str) -> bool:
    try:
        ph.verify(stored_hash, pw)
    except VerifyMismatchError:
        return False
    # Transparently upgrade if our cost parameters have since increased.
    if ph.check_needs_rehash(stored_hash):
        # re-hash and persist ph.hash(pw) for this user
        ...
    return True
```

> Acceptable alternatives if Argon2 is unavailable: **scrypt** N=2^17, r=8, p=1; **bcrypt** work factor ≥10 (note bcrypt silently truncates input at **72 bytes** — pre-hash with SHA-256 + base64 if you must accept longer passphrases). Supabase Auth uses bcrypt under the hood, which is fine.

**Verifying a bearer token (TypeScript / Hono on Workers) — avoid timing leaks.**

```typescript
// BAD — `===` short-circuits on the first differing byte, leaking length/prefix via timing.
function checkSecret(provided: string, expected: string): boolean {
  return provided === expected; // CWE-208 timing side channel
}
```

```typescript
// GOOD — constant-time comparison; reject early only on presence, not on content.
function timingSafeEqual(a: string, b: string): boolean {
  const enc = new TextEncoder();
  const ba = enc.encode(a);
  const bb = enc.encode(b);
  // NOTE: this compares the raw bytes, so it is constant-time only for
  // equal-length inputs — the length comparison below leaks length (not content).
  // If length must also be hidden, hash both sides first (e.g. crypto.subtle
  // SHA-256) and compare the fixed-length digests in constant time instead.
  if (ba.length !== bb.length) {
    // still do a dummy compare to keep timing flat
    let diff = 1;
    for (let i = 0; i < ba.length; i++) diff |= ba[i] ^ (bb[i % bb.length] ?? 0);
    return false;
  }
  let diff = 0;
  for (let i = 0; i < ba.length; i++) diff |= ba[i] ^ bb[i];
  return diff === 0;
}

function authorize(req: Request, expected: string): boolean {
  const header = req.headers.get("authorization") ?? "";
  const token = header.startsWith("Bearer ") ? header.slice(7) : "";
  return token.length > 0 && timingSafeEqual(token, expected);
}
```

**WebAuthn / passkey registration (browser, simplified).**

```typescript
// GOOD — register a passkey (discoverable WebAuthn credential).
// Origin binding makes this phishing-resistant: the credential won't work on a look-alike domain.
const credential = await navigator.credentials.create({
  publicKey: {
    challenge: serverChallenge,            // fresh, server-generated, single-use
    rp: { name: "Stockpickers", id: "stockpickers.app" },
    user: { id: userIdBytes, name: email, displayName: email },
    pubKeyCredParams: [
      { type: "public-key", alg: -7 },     // ES256
      { type: "public-key", alg: -257 },   // RS256
    ],
    authenticatorSelection: { residentKey: "required", userVerification: "preferred" },
    timeout: 60_000,
  },
});
// Send credential.id + attestation to the server; verify challenge + origin server-side.
```

### Defense in Depth

- **Layer factors by risk.** Require step-up MFA for sensitive actions (changing email, withdrawing funds, rotating API keys) even within an authenticated session.
- **Bind sessions to context** where feasible (device, low-entropy fingerprint) and re-challenge on anomalies (new country, impossible travel).
- **Short access-token TTL + refresh rotation** limits the value of a stolen token. Revoke the whole family on reuse-detection.
- **Network controls in front of authN**: WAF / bot management (Cloudflare), IP reputation, and rate limiting *before* requests reach login — cheap, high-leverage, and exactly what the investing edge already has available.
- **Secret hygiene** for machine auth: store bearer secrets in Workers secrets / env, never in code (cross-ref `39-secrets-management`), and rotate on suspicion.

### Detection & Monitoring

- **Log auth events with structure**: outcome, account, IP, user-agent, geo, factor used. Alert on spikes in failures, distributed-but-low-per-account patterns (spraying), and sudden success after many failures (likely ATO).
- **Track MFA enrollment and recovery-flow usage** — a burst of password resets is a leading ATO indicator.
- **Monitor for impossible travel** and concurrent sessions from disparate geos.
- **Feed breached-credential and stuffing signals** into adaptive friction (CAPTCHA, step-up).
- Cross-ref `55-logging-monitoring-detection` for the logging-failures angle (OWASP A09).

## How to Apply

### Decision Checklist

1. **Can I use a managed identity provider?** If yes, do it (Supabase Auth, Auth0, Clerk, Cognito, OIDC). Skip to session/token decisions.
2. **Human users or machines?**
   - Humans → password+MFA or passwordless/passkeys; recovery flow required.
   - Machines → bearer tokens or mTLS, rotated, timing-safe compared, *no* recovery flow.
3. **Session vs token?**
   - **Server sessions (opaque cookie)**: easy revocation, smaller attack surface, ideal for first-party web apps (Supabase cookies via `@supabase/ssr` fit here). Default choice for the investing web app.
   - **Stateless JWT**: good for cross-service / API gateways; you accept harder revocation. Always set `exp`, verify `alg`, pin the signing algorithm, and pair with short TTL + refresh rotation. Never `alg:none`.
4. **Which MFA?** Passkeys/WebAuthn first; TOTP (RFC 6238) as a broadly compatible second; SMS only as a fallback you actively discourage.
5. **Recovery model?** Email magic link or OTP with single-use, short-TTL tokens; re-auth before sensitive changes; rate-limited; no account enumeration.
6. **Rate limiting in place?** Per-account + per-IP + global, on login, OTP, and recovery. (Investing: add this to the unprotected `POST` endpoints.)

### Common Mistakes

1. **Rolling your own auth** — and getting salting, timing, or session rotation subtly wrong.
2. **Fast/unsalted hashes** (MD5, SHA-1, plain SHA-256) or storing passwords reversibly "encrypted."
3. **No rate limiting**, so credential stuffing and brute force run unchecked (the current investing `POST` paths).
4. **Account enumeration** via distinct errors, response timing, or differing reset-flow behavior for existing vs unknown emails.
5. **Treating SMS as strong MFA** — vulnerable to SIM swap and interception.
6. **No session rotation** on login / privilege change (session fixation), or cookies missing `HttpOnly`/`Secure`/`SameSite`.
7. **Long-lived, non-revocable JWTs** with no refresh rotation and no `exp` checking.
8. **Recovery tokens** that are predictable, long-lived, reusable, or sent over host-header-injectable links.
9. **Confusing authN with authZ** — authenticating a user and then forgetting to check what they're allowed to do (see A01 / topic 06).
10. **Leaking the bearer secret** in client code, logs, or repos for machine auth.

### Integration with Other Topics

- `06-authorization-access-control` — authN is the prerequisite; authZ is the access decision. Don't conflate them.
- `03-owasp-top-10` / `01-threat-modeling` — A07 in context and STRIDE's **Spoofing** category maps directly to authentication.
- `16-nextjs-middleware-authz` — where `web/middleware.ts` refreshes the Supabase session every request; the seam between session validity and route protection.
- `28-supabase-rls` — RLS enforces *authorization* on top of the authenticated `auth.uid()`; the `service_role` key bypasses it, so guard it as a machine credential.
- `34-owasp-api-top-10` / `35-oauth-oidc` / `36-jwt-security` — bearer tokens, OAuth/OIDC, and JWT deep dives for the Hono API.
- `11-security-headers-csp` — CSP and cookie flags that protect session tokens from XSS theft.
- `39-secrets-management` — storing/rotating `FULLSCAN_SECRET`, `GEOMONITOR_TOKEN`, and the Supabase service-role key.
- `52-securing-vibecoded-checklist` — quick gate to catch missing rate limiting, weak hashing, and enumeration in generated code.
- `55-logging-monitoring-detection` — detecting the stuffing/ATO patterns above.

## Resources

### Essential Reading

- **OWASP Top 10 2021 — A07: Identification and Authentication Failures** (and the 2025 A07: Authentication Failures).
- **OWASP Authentication Cheat Sheet** and **OWASP Password Storage Cheat Sheet** (Argon2id/scrypt/bcrypt parameters).
- **NIST SP 800-63B-4** — Digital Identity Guidelines: Authentication and Authenticator Management (finalized 31 Jul 2025).
- **OWASP ASVS v5.0.0** (May 2025) — Authentication chapter for testable requirements.
- **W3C WebAuthn Level 2** (Recommendation) and **Level 3** (Candidate Recommendation, snapshot 13 Jan 2026); **RFC 6238** (TOTP), **RFC 4226** (HOTP).

### Online Resources

- OWASP Password Storage Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
- OWASP Authentication Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html
- NIST SP 800-63B-4: https://csrc.nist.gov/pubs/sp/800/63/b/4/final
- WebAuthn (L3 CR): https://www.w3.org/TR/webauthn-3/ · WebAuthn guide: https://webauthn.guide
- Have I Been Pwned Pwned Passwords (k-anonymity range API): https://haveibeenpwned.com/Passwords
- OWASP Top 10 2021: https://owasp.org/Top10/2021/ · 2025: https://owasp.org/Top10/2025/

### Practice Exercises

1. **Re-hash audit**: take a service using SHA-256(password) and migrate it to Argon2id with transparent upgrade on next login (`check_needs_rehash`). Verify old hashes still validate during transition.
2. **Tune the cost**: benchmark Argon2id on your target hardware so a single verify takes ~250–500 ms; record the parameters and a re-tuning cadence.
3. **Add a passkey**: implement WebAuthn registration + assertion for one account, then attempt to use the credential from a look-alike origin and confirm it fails (phishing resistance).
4. **Rate-limit the API**: add per-IP + per-token throttling and exponential backoff to the investing `POST /api/regenerate` and `/api/geomonitor/event` endpoints; verify brute force is shut down without breaking legitimate bursts.
5. **Break enumeration**: instrument a login and reset flow, then prove (via response body, status, and timing) that existing and non-existing accounts are indistinguishable.
6. **Session rotation**: confirm your session ID changes on login and on privilege escalation, and that cookies carry `HttpOnly`, `Secure`, and `SameSite`.
