# API Keys & Bearer Tokens

> **Category**: api-auth-security · **Stack**: API · **OWASP/CWE**: OWASP API2:2023 (Broken Authentication), CWE-287, CWE-208, CWE-307, CWE-770, CWE-321, CWE-522, CWE-547 · **Severity**: High · **Investing-relevance**: The Hono API gates `POST /api/regenerate` (FULLSCAN_SECRET) and `POST /api/geomonitor/event` (GEOMONITOR_TOKEN) with static bearer secrets compared timing-safe in `src/services/auth.ts`, with no rate limiting and no rotation story.

## Profile

### What It Is

An **API key** or **bearer token** is a long-lived string that *is itself* the credential: whoever presents it is authenticated as the principal it represents. There is no challenge-response, no proof-of-possession, no signature to verify — possession equals access. RFC 6750 defines the `Authorization: Bearer <token>` scheme exactly this way: "any party in possession of a bearer token (a 'bearer') can use it."

Three flavours dominate, and conflating them causes most of the bugs:

- **Static shared secret** ("API key", machine token): a single opaque string both sides know. Cheap, easy, and exactly what the investing API uses for `FULLSCAN_SECRET` / `GEOMONITOR_TOKEN`. No expiry, no scopes, no per-caller identity unless you add them.
- **Issued opaque token**: a random token minted per user/client by an auth server, stored server-side (or in a fast cache), looked up on each request. Revocable and scopable, at the cost of a lookup.
- **Self-describing token (JWT)**: signed claims the server verifies without a lookup. Stateless and scalable, but revocation and key management are hard — covered in `35-jwt-oauth-oidc`.

This file is about the first two: **opaque API keys and bearer secrets** — how to generate, store, scope, compare, rotate, and stop leaking them. JWTs and full OAuth flows live in their own files.

### Why It Matters (impact / blast radius)

A bearer credential is a master key with no second factor and no human to notice it being stolen:

- **Possession is access.** A leaked key in a Git commit, a log line, a browser bundle, or a Slack paste grants the attacker exactly what the legitimate caller has — immediately, silently, from anywhere.
- **Static keys rarely expire.** Unlike a session, a leaked API key works until *someone* rotates it. The mean time-to-rotate for keys leaked on public GitHub is measured in days-to-never; bots scrape new commits within seconds.
- **Over-scoped keys turn a small leak into a full breach.** A single "admin" key with no least-privilege boundary means one leak compromises everything it can touch.
- **In the investing API, a leaked `FULLSCAN_SECRET` lets an attacker trigger `POST /api/regenerate` at will.** That endpoint writes via the Supabase `service_role` key (which bypasses RLS) and has **no rate limiting** — so the blast radius is "rewrite the public dataset and burn compute," repeatable indefinitely.

### Where It Appears (affected stacks/components)

- **Machine-to-machine endpoints**: cron jobs, webhooks, internal services calling the Hono API on Cloudflare Workers with a bearer secret.
- **Third-party API credentials** held by your backend/CLI: in the investing Python CLI, `.env` holds Alpaca, Telegram, Telethon, TruthSocial, SimFin, Finnhub, FRED keys — each a bearer-style secret with its own blast radius.
- **Public API products** that issue per-customer keys (Stripe, OpenAI, Cloudflare all use the `sk_`/`pk_` prefix pattern).
- **Hardcoded fallbacks** — `core/config.py` ships a hardcoded `FRED_API_KEY` fallback, an anti-pattern that bakes a secret into source.
- **The comparison site**: anywhere you check `provided === expected` on a secret (CWE-208).

### Key References (OWASP/CWE/CVE IDs)

- **OWASP API Security Top 10 2023 — API2:2023 Broken Authentication** (CWE-287). Static keys and weak token handling are the textbook case.
- **CWE-287** Improper Authentication · **CWE-208** Observable Timing Discrepancy · **CWE-307** Improper Restriction of Excessive Authentication Attempts · **CWE-770** Allocation of Resources Without Limits or Throttling · **CWE-321** Use of Hard-coded Cryptographic Key · **CWE-522** Insufficiently Protected Credentials · **CWE-547** Use of Hard-coded, Security-relevant Constants.
- **RFC 6750** — OAuth 2.0 Bearer Token Usage (the `Bearer` scheme, transport rules).
- **RFC 9700** — OAuth 2.0 Security Best Current Practice (token handling, leakage).

## Attack Surface & Techniques

### Attack Vectors

- **Source-control / build-artifact leakage**: keys committed to Git history, baked into a `NEXT_PUBLIC_*` env (which ships to the browser), or embedded in a Workers bundle. Public-repo scrapers and secret-scanning bots find these in seconds.
- **Log and telemetry exposure**: a key in a URL query string, an `Authorization` header logged verbatim, an error trace, or an APM span. Query-string tokens also leak into proxy logs, browser history, and the `Referer` header.
- **Timing side channel (CWE-208)**: comparing a secret with `===`/`==`/`strcmp` short-circuits at the first differing byte. An attacker who can measure response latency can recover a secret byte-by-byte. Realistic over a LAN or a co-located edge; defense-in-depth everywhere.
- **Database / backup theft of stored keys**: if you store API keys in plaintext and the DB leaks, every key is usable immediately. Stored keys must be hashed exactly like passwords-but-fast (see below).
- **Brute force / credential stuffing on the token** (CWE-307, CWE-770): no rate limiting means an attacker can guess or replay tokens at line rate. The investing `POST` endpoints have none.
- **Over-broad scope / no expiry**: a leaked key that can do everything forever. The opposite of least privilege.
- **Confused-deputy / SSRF relay**: tricking a service into attaching its powerful key to an attacker-controlled request (ties to API7:2023 SSRF, see `10-ssrf`).
- **Client-side keys**: any secret shipped to a browser or mobile app is already public. `NEXT_PUBLIC_SUPABASE_ANON_KEY` is *intentionally* public (RLS is the real boundary); a `service_role` key in client code would be catastrophic.

### Real-World Examples / CVEs

API-key/bearer weaknesses are mostly **design and operational defects**, not single CVEs. Where a library mishandles token verification, real CVEs exist — these come from JWT handling but illustrate why "verify the credential carefully" matters for any bearer scheme:

- **CVE-2015-9235** — npm `jsonwebtoken` **< 4.2.2**: `verify()` trusted the token's own `alg` header, enabling RS256→HS256 algorithm confusion and `alg:none` forgery. Fixed in **4.2.2**. [GHSA-c7hr-j4mj-j2w6]
- **CVE-2023-48223** — npm `fast-jwt` **< 3.3.2**: a crafted `BEGIN RSA PUBLIC KEY` PEM header bypassed the algorithm allowlist (algorithm-confusion variant). Fixed in **3.3.2**. [GHSA-c2ff-88x2-x9pg]
- **CVE-2022-21449** "Psychic Signatures" — **Java 15, 16, 17, 18**: the ECDSA verifier accepted a signature with `r = s = 0`, so an all-zero signature validated against any key — forging signed JWTs, SAML, and OIDC tokens. Fixed in Oracle's **April 2022 CPU**.

> **Do not cite CVE numbers you cannot verify.** Blog-reported 2026 JWT CVEs circulating on low-authority aggregators are **not** confirmed against NVD — do not treat them as ground truth. For most key-management failures (leaked, over-scoped, never-rotated keys) there is no CVE at all; describe the issue class.

### Threat Model (who, what, severity)

| Who | What they want | Vector | Severity |
| --- | --- | --- | --- |
| GitHub-scraping bot | Any live API key to abuse or resell | Committed secret in repo history / browser bundle | High |
| Opportunistic attacker | Trigger expensive write endpoints | Leaked `FULLSCAN_SECRET`, no rate limit on `POST /api/regenerate` | High |
| Network/edge co-tenant | Recover a static secret | Timing oracle on `===` comparison (CWE-208) | Medium |
| Insider / DB dump holder | Reuse stored customer keys | Plaintext API keys in a leaked table | High |
| Targeted attacker | Persistent, undetected access | Over-scoped key with no expiry/rotation | Critical |

## Mitigations

### Primary Defenses

- [ ] **Generate keys with a CSPRNG, ≥128 bits of entropy.** `crypto.getRandomValues` / `crypto.randomBytes(32)` / `secrets.token_urlsafe(32)`. Never `Math.random`, timestamps, or counters.
- [ ] **Prefix keys for identification and scanning** (`sk_live_…`, `gm_…`). The prefix lets secret-scanners (GitHub, TruffleHog) and your own logs recognize and redact them, and lets you tell environments apart.
- [ ] **Store only a hash of issued keys** (SHA-256 of the high-entropy random key — fast hash is fine because the key is already unguessable). Look up by a non-secret key-id, then timing-safe compare the hash. Never store the raw key.
- [ ] **Compare secrets in constant time** (CWE-208): `crypto.timingSafeEqual` (Node/Workers), `hmac.compare_digest` (Python), `subtle.ConstantTimeCompare` (Go). Never `==`/`===`/`strcmp` on a secret. Hash both sides first so length isn't a side channel and the compare is fixed-width.
- [ ] **Scope every key to least privilege.** Read vs write, per-endpoint, per-resource, per-environment. A monitoring token (`GEOMONITOR_TOKEN`) should *only* post events, never regenerate.
- [ ] **Set expiry and rotate.** Even "static" machine secrets need a rotation runbook: dual-accept old+new during a window, then revoke the old. Rotate on suspicion immediately.
- [ ] **Transport over TLS only, in the `Authorization` header — never the URL.** Query-string tokens leak into logs, history, and `Referer`.
- [ ] **Rate-limit and throttle** every authenticated write path (CWE-307/CWE-770) — token bucket for bursts, sliding window for fairness — per key *and* per IP. The investing `POST` endpoints need this.
- [ ] **Never put a real secret in client code or `NEXT_PUBLIC_*`.** Anything reaching the browser is public. Keep the Supabase `service_role` key server-side only.
- [ ] **No hardcoded fallbacks.** Fail closed if a required secret is missing; do not ship a default like the `core/config.py` `FRED_API_KEY` fallback.

### Secure Code Patterns

**Verifying a static bearer secret (TypeScript / Hono on Workers) — the investing pattern, hardened.**

```typescript
// BAD — `===` short-circuits at the first differing byte (CWE-208), and a missing
// secret silently passes if both sides are "" or undefined.
function authorize(req: Request, expected: string): boolean {
  const token = (req.headers.get("authorization") ?? "").replace("Bearer ", "");
  return token === expected; // timing oracle + fail-open on empty
}
```

```typescript
// GOOD — hash both sides to a fixed 32 bytes, then timing-safe compare.
// Hashing makes the compare length-independent and removes the secret's length
// as a side channel. Fail CLOSED when the configured secret is absent.
import { timingSafeEqual } from "node:crypto"; // available on Workers via nodejs_compat

async function sha256(s: string): Promise<Uint8Array> {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return new Uint8Array(buf);
}

export async function authorizeBearer(req: Request, expected: string | undefined): Promise<boolean> {
  if (!expected) return false; // fail closed: misconfiguration must not grant access
  const header = req.headers.get("authorization") ?? "";
  if (!header.startsWith("Bearer ")) return false;
  const provided = header.slice("Bearer ".length).trim();
  if (provided.length === 0) return false;

  const [a, b] = await Promise.all([sha256(provided), sha256(expected)]);
  return timingSafeEqual(a, b); // both are 32 bytes -> no length leak
}
```

**Issuing and storing customer API keys (Python) — store the hash, return the secret once.**

```python
# BAD — storing the raw key. A single DB leak hands the attacker every live key.
import secrets
def create_key(db, user_id: str) -> str:
    key = secrets.token_urlsafe(32)
    db.insert(user_id=user_id, api_key=key)  # CWE-522: plaintext credential at rest
    return key
```

```python
# GOOD — high-entropy key, prefix for scanning, store only its SHA-256.
# The raw key is shown to the user exactly once and never persisted.
import hashlib
import hmac
import secrets

def create_key(db, user_id: str, *, scope: str = "read") -> str:
    raw = secrets.token_urlsafe(32)          # ~256 bits of entropy
    key = f"inv_{scope}_{raw}"               # identifiable prefix for scanners/logs
    digest = hashlib.sha256(key.encode()).hexdigest()
    key_id = secrets.token_hex(8)            # non-secret handle for fast lookup
    db.insert(user_id=user_id, key_id=key_id, key_hash=digest, scope=scope)
    return f"{key_id}.{key}"                 # caller sends "<key_id>.<key>"; shown once

def verify_key(db, presented: str) -> dict | None:
    key_id, _, key = presented.partition(".")
    row = db.get_by_key_id(key_id)           # lookup by non-secret id (no enumeration of secrets)
    if row is None:
        # Still do a dummy compare so timing doesn't reveal "unknown key_id".
        hmac.compare_digest("0" * 64, "1" * 64)
        return None
    candidate = hashlib.sha256(key.encode()).hexdigest()
    if not hmac.compare_digest(candidate, row["key_hash"]):  # constant-time (CWE-208)
        return None
    return {"user_id": row["user_id"], "scope": row["scope"]}
```

**Scope enforcement after authentication.**

```typescript
// GOOD — authentication is not authorization. After verifying the bearer, check scope.
const principal = await authenticate(req);           // who
if (!principal) return new Response("Unauthorized", { status: 401 });
if (!principal.scopes.includes("regenerate")) {      // what they may do
  return new Response("Forbidden", { status: 403 }); // GEOMONITOR_TOKEN must NOT pass here
}
```

### Defense in Depth

- **Edge first.** Cloudflare WAF / bot management / rate limiting in front of the Worker is the cheapest layer and exactly what the investing edge already offers — apply it to `POST /api/regenerate` and `/api/geomonitor/event`.
- **Separate keys per caller and per environment.** One key per integration so you can revoke one without breaking the rest, and so logs attribute traffic. Never share a prod key into staging.
- **Short TTLs where you can.** Prefer issued, expiring tokens over eternal static secrets; for unavoidable static secrets, schedule rotation and rehearse it.
- **Secret storage.** Workers Secrets / env for the API; a secret manager (not `.env` in a repo) for the Python CLI. Cross-ref `39-secrets-management` and `27-python-secrets-and-config`.
- **Egress allowlists** to blunt confused-deputy/SSRF abuse of powerful third-party keys (`10-ssrf`).
- **CORS allow-list from env** (the API already does this) so browser-origin abuse of any browser-reachable token is contained.

### Detection & Monitoring

- **Secret scanning in CI and on the repo**: GitHub push protection + TruffleHog/Gitleaks on history. The key prefix makes detection reliable. Alert and rotate on any hit.
- **Per-key telemetry**: log the **key-id (never the secret)**, caller IP, endpoint, and outcome. Alert on spikes in 401/403, a key suddenly used from a new geo/ASN, or a dormant key going active.
- **Redact `Authorization` headers and any `*_TOKEN`/`*_SECRET`/`sk_*` patterns at the logging layer** so a key never lands in a log store. Cross-ref `54-security-logging-monitoring`.
- **Rate-limit counters as a signal**: a key tripping the limiter is either misbehaving or compromised.
- **Honeytokens**: plant a fake key that does nothing but alert when used — instant leak detection.

## How to Apply

### Decision Checklist

1. **Static secret or issued token?** One trusted internal caller, low churn → a static bearer secret (the investing pattern) is acceptable *if* it's high-entropy, env-stored, timing-safe compared, rotatable, and rate-limited. Many callers, customer-facing, or any revocation/scoping need → issue per-caller keys.
2. **Opaque or JWT?** Opaque + server lookup when you need easy revocation and don't mind the lookup. JWT when you need stateless verification at scale — then read `35-jwt-oauth-oidc` and pin the `algorithms` allowlist.
3. **Where does the secret live?** Server/edge only. If any path puts it in a browser, mobile binary, or `NEXT_PUBLIC_*`, it is already public — redesign so the real boundary is server-side (RLS, a backend proxy).
4. **What scope does this caller truly need?** Issue the narrowest key. A monitoring token posts events; it does not regenerate.
5. **How do I rotate it?** Write the runbook *before* you need it: dual-accept window, then revoke. Static secrets without a rotation plan are a liability.
6. **Is the write path rate-limited?** If not, add it. Possession-based auth + no throttle = free brute force and resource abuse.

### Common Mistakes

1. **Comparing secrets with `===`/`==`/`strcmp`** instead of a constant-time compare (CWE-208).
2. **Storing issued keys in plaintext** rather than as a hash; one DB leak then exposes every key (CWE-522).
3. **Committing secrets to Git** or baking them into client bundles / `NEXT_PUBLIC_*` envs.
4. **Hardcoded fallback secrets** (the `core/config.py` `FRED_API_KEY` default) that ship in source and fail open.
5. **One almighty key**: no scoping, no per-caller separation, so a single leak compromises everything and can't be selectively revoked.
6. **No expiry, no rotation**: static keys that live forever and have no rehearsed rotation path.
7. **Tokens in URLs / query strings**, leaking into proxy logs, browser history, and `Referer`.
8. **No rate limiting** on bearer-protected write endpoints (the investing `POST` paths) — CWE-307/CWE-770.
9. **Fail-open on missing config**: empty `expected` secret compared against empty input returns "match."
10. **Confusing authentication with authorization** — verifying the bearer but never checking its scope before doing the privileged action.

### Integration with Other Topics

- `05-authentication-fundamentals` — where bearer/machine auth sits in the broader authN lifecycle.
- `06-authorization-access-control` — authentication proves *who*; scope/RLS decides *what* they may do. Don't conflate.
- `35-jwt-oauth-oidc` — self-describing tokens, algorithm-confusion (`alg:none`, RS256↔HS256), OAuth 2.1/PKCE.
- `36-rate-limiting-resource-controls` — token bucket / sliding window to throttle the `POST` endpoints (CWE-770).
- `16-nextjs-middleware-authz` — `web/middleware.ts` session handling vs machine-bearer auth on the API.
- `28-supabase-rls` — the `service_role` key is a bearer secret that bypasses RLS; guard it like the crown jewels.
- `39-secrets-management` — generating, storing, and rotating `FULLSCAN_SECRET`, `GEOMONITOR_TOKEN`, and third-party keys.
- `27-python-secrets-and-config` — fixing the hardcoded `FRED_API_KEY` fallback and `.env` hygiene in the CLI.
- `11-security-headers-csp` — CSP/CORS hardening for any browser-reachable token surface.
- `54-security-logging-monitoring` — redaction and anomaly detection for key usage.
- `52-securing-vibecoded-checklist` — quick gate to catch plaintext keys, `===` compares, and missing rate limits in generated code.

## Resources

### Essential Reading

- **OWASP API Security Top 10 2023 — API2:2023 Broken Authentication** (and API4:2023 Unrestricted Resource Consumption for the throttling angle).
- **OWASP Secrets Management Cheat Sheet** and **OWASP REST Security Cheat Sheet** (API-key handling, transport, storage).
- **RFC 6750** — OAuth 2.0 Bearer Token Usage; **RFC 9700** — OAuth 2.0 Security Best Current Practice.
- **NIST SP 800-63B-4** (finalized 31 Jul 2025) — for the broader authenticator/credential lifecycle that machine secrets borrow from.

### Online Resources

- OWASP API Security Top 10 2023: https://owasp.org/API-Security/editions/2023/en/0x11-t10/
- OWASP Secrets Management Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html
- CWE-208 Observable Timing Discrepancy: https://cwe.mitre.org/data/definitions/208.html
- CWE-307 Improper Restriction of Excessive Authentication Attempts: https://cwe.mitre.org/data/definitions/307.html
- CWE-522 Insufficiently Protected Credentials: https://cwe.mitre.org/data/definitions/522.html
- RFC 9700 (OAuth 2.0 Security BCP): https://datatracker.ietf.org/doc/rfc9700/
- Algorithm confusion (background on credential verification pitfalls): https://portswigger.net/web-security/jwt/algorithm-confusion

### Practice Exercises

1. **Kill the timing oracle**: replace a `===` secret check with a hash-then-`timingSafeEqual` compare; measure response timing across matching-prefix vs non-matching inputs and confirm it's flat.
2. **Hash stored keys**: migrate a table of plaintext API keys to `key_id` + `SHA-256(key)` with one-time display on creation; verify lookup-by-id + constant-time hash compare still authenticates existing callers during transition.
3. **Scope a token**: give `GEOMONITOR_TOKEN` an `event:write`-only scope and prove it returns `403` on `POST /api/regenerate` while `FULLSCAN_SECRET` succeeds.
4. **Rotate live**: implement a dual-accept window for `FULLSCAN_SECRET` (old+new both valid), cut callers over, then revoke the old — with zero downtime.
5. **Rate-limit the writes**: add per-key + per-IP token-bucket limiting to the two `POST` endpoints; confirm a brute-force loop is shut down without breaking a legitimate burst.
6. **Plant a honeytoken**: add a decoy key that only fires an alert when used, commit it to a private test repo, and verify your secret-scanning and alerting both trip.
