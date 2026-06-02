# Cryptographic Failures

> **Category**: web-app-security · **Stack**: Cross · **OWASP/CWE**: OWASP Top 10:2025 A04 Cryptographic Failures, CWE-327 (Use of a Broken or Risky Cryptographic Algorithm), CWE-326 (Inadequate Encryption Strength), CWE-330 (Use of Insufficiently Random Values), CWE-916 (Use of Password Hash With Insufficient Computational Effort), CWE-347 (Improper Verification of Cryptographic Signature) · **Severity**: High · **Investing-relevance**: The investing stack signs/refreshes Supabase JWTs, authenticates Workers endpoints with bearer secrets, and stores `portfolio_state.json` unencrypted — weak hashing, sloppy key management, or JWT `alg` confusion would expose sessions, portfolio data, and the `service_role` key.

## Profile

### What It Is

Cryptographic failures are not "the math was broken" — strong primitives (AES, SHA-256, Ed25519) are essentially never the weak point. The failures are in *how* crypto is selected, configured, and wired together: missing encryption where it is required, weak or wrong algorithms, broken protocol configuration (TLS), unsafe key generation and storage, insecure randomness, missing authentication on ciphertext, and signature-verification bugs.

OWASP renamed "Sensitive Data Exposure" to **Cryptographic Failures** to push the focus upstream: the root cause is a crypto mistake; the exposure is the symptom. The canonical categories:

- **Data in transit not protected** — plaintext HTTP, downgradeable TLS, no HSTS, certificate validation disabled.
- **Data at rest not protected** — secrets, tokens, PII, or financial data stored in plaintext or with reversible/weak encryption.
- **Wrong primitive for the job** — using a fast hash (or worse, encryption) for passwords, or unauthenticated encryption for confidential data.
- **Bad key management** — hardcoded keys, keys in source control, no rotation, one key for everything, keys next to the ciphertext.
- **Insecure randomness** — `Math.random()`, `random.random()`, or time-seeded PRNGs used for tokens, nonces, IVs, or salts.
- **Signature/verification flaws** — JWT `alg: none` and HS/RS confusion, non-constant-time comparison, accepting unverified tokens.
- **Rolling your own** — homegrown ciphers, ECB mode, static IVs, custom "encryption" that is really encoding.

### Why It Matters (impact / blast radius)

- **Mass data disclosure** — a single weak-at-rest decision (plaintext column, reversible "encryption") exposes every row at once when the DB leaks.
- **Account/session takeover** — JWT `alg` confusion or a leaked signing key lets an attacker mint valid tokens for any user, including service identities.
- **Credential database compromise** — fast/unsalted password hashes (MD5, SHA-1, raw SHA-256) are cracked at billions of guesses/sec on commodity GPUs; a stolen table becomes a plaintext password list.
- **Ciphertext tampering** — unauthenticated encryption (CBC without a MAC) enables bit-flipping and padding-oracle attacks that decrypt or forge data.
- **Predictable tokens** — weak randomness makes password-reset tokens, API keys, and session IDs guessable.
- **Regulatory and contractual fallout** — GDPR, PCI-DSS, and SOC 2 all treat unencrypted sensitive data and weak crypto as reportable findings.

In the investing app the blast radius is concentrated: the Supabase `service_role` key and Workers bearer secrets are *the* keys to the kingdom (RLS bypass, regenerate, geomonitor ingest). Any crypto failure that leaks or forges around them is effectively full backend compromise.

### Where It Appears (affected stacks/components)

- **TLS endpoints** — reverse proxies, load balancers, edge (Cloudflare), internal service-to-service calls, outbound API clients with verification disabled.
- **Password and credential storage** — auth tables, legacy import scripts, "remember me" tokens.
- **Token/JWT layers** — Supabase session JWTs, custom API tokens, OAuth state, CSRF and password-reset tokens.
- **At-rest data** — DB columns (PII, API keys), object storage, local files (`portfolio_state.json`, `.env`), backups, logs.
- **Anything generating randomness** — nonces, IVs, salts, session IDs, CSP nonces, magic-link tokens.
- **Crypto glue code** — homegrown encryption helpers, base64 mistaken for encryption, ECB-mode usage, static IV constants.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10:2025 A04** — Cryptographic Failures.
- **CWE-327** Broken/Risky Algorithm · **CWE-326** Inadequate Encryption Strength · **CWE-328** Use of Weak Hash · **CWE-330/CWE-338** Insufficiently Random / Weak PRNG · **CWE-759/CWE-760** Missing/Predictable Salt · **CWE-916** Insufficient Hash Effort · **CWE-347** Improper Signature Verification · **CWE-321** Hardcoded Cryptographic Key.
- **CVE-2015-9235 / "alg:none" family** — JWT libraries that accepted `alg: none` or allowed RS256→HS256 confusion, letting attackers forge tokens. The class is still live whenever verification trusts the token's own header.

## Attack Surface & Techniques

### Attack Vectors

- **TLS stripping / downgrade** — MITM forces HTTP or an obsolete protocol/cipher (SSLv3, TLS 1.0/1.1, RC4, export ciphers) and reads or rewrites traffic. Enabled by missing HSTS and permissive server config.
- **Offline hash cracking** — attacker exfiltrates the hash table and runs dictionary/GPU/rainbow attacks. Unsalted or fast hashes fall in seconds to hours.
- **Padding-oracle / bit-flipping** — CBC ciphertext with no integrity check leaks plaintext one byte at a time, or is silently tampered.
- **Static IV / nonce reuse** — reusing a GCM/CTR nonce under the same key catastrophically breaks confidentiality (and forges GCM tags).
- **JWT `alg` confusion** — `alg: none` skips verification; RS256→HS256 confusion uses the *public* key as an HMAC secret so the attacker can sign tokens. `kid`/`jku`/`jwk` header injection points verification at an attacker-controlled key.
- **Predictable token generation** — `Math.random()`/time-seeded PRNGs make reset tokens, IDs, and API keys enumerable.
- **Timing side channels** — `==`/`===` string comparison on secrets/MACs leaks them byte-by-byte over many requests.
- **Key exposure** — keys committed to git, baked into client bundles (`NEXT_PUBLIC_*`), logged, or shipped in error messages.

### Real-World Examples / CVEs

- **JWT `alg: none` and RS/HS confusion (CVE-2015-9235 and the broader class)** — multiple JWT libraries verified tokens using the algorithm named *inside the untrusted header*. An attacker set `alg: none` (no signature) or switched RS256→HS256 and HMAC-signed with the server's known public key. Fix: pin the expected algorithm(s) server-side and never let the token choose.
- **Heartbleed (CVE-2014-0160)** — OpenSSL 1.0.1–1.0.1f TLS heartbeat over-read leaked up to 64 KB of process memory per request, including private keys and session tokens. Fixed in OpenSSL 1.0.1g. The lesson: keep TLS stacks patched; crypto config alone is not enough.
- **Padding-oracle attacks (POODLE / Lucky13 era)** — CBC-mode and SSLv3 padding handling leaked plaintext via error/timing oracles. The durable mitigation is authenticated encryption (AEAD) and disabling legacy protocols, not patching oracles one at a time.

> Be conservative with version claims: cite a CVE only with confirmed affected/fixed versions (as above). For the *class* of bug, describe the weakness without inventing IDs.

### Threat Model (who, what, severity)

- **Network MITM (rogue Wi‑Fi, malicious ISP/CDN, compromised hop)** — targets data in transit; strips/downgrades TLS. *Severity: High* without HSTS + modern TLS.
- **Database/backup thief (SQLi, leaked dump, insider)** — targets data at rest and hashes; cracks weak hashes, reads plaintext secrets. *Severity: Critical* when password hashes or service keys are weakly protected.
- **Token forger (any authenticated or unauthenticated user)** — exploits JWT verification flaws or leaked signing keys to impersonate users/services. *Severity: Critical* (full auth bypass).
- **Opportunistic scanner** — finds keys in public repos/bundles, predictable tokens, missing HSTS. *Severity: High* and fully automated.

## Mitigations

### Primary Defenses

- [ ] **Encrypt everything in transit.** Enforce TLS 1.2+ (prefer TLS 1.3), disable SSLv3/TLS 1.0/1.1 and weak ciphers, redirect HTTP→HTTPS, and send `Strict-Transport-Security` with a long `max-age` + `includeSubDomains` (and `preload` once verified).
- [ ] **Hash passwords with a memory-hard KDF.** Use **Argon2id** (preferred), **scrypt**, or **bcrypt** — never MD5/SHA-1/SHA-256 for passwords. Let the library generate a unique per-password salt. Tune cost to your hardware.
- [ ] **Use authenticated encryption (AEAD) for confidential data.** AES‑256‑GCM or ChaCha20‑Poly1305, with a unique random nonce per message. Never raw AES‑CBC/ECB; never "encrypt-then-forget-the-MAC."
- [ ] **Generate all secrets, tokens, IVs, and salts from a CSPRNG.** `crypto.randomBytes`/`crypto.getRandomValues` (JS), `secrets`/`os.urandom` (Python). Never `Math.random()` or `random`.
- [ ] **Pin JWT algorithms server-side and verify signatures.** Allow only your expected `alg`; reject `none`; do not trust `kid`/`jku`/`jwk` headers. Verify `exp`, `iss`, `aud`.
- [ ] **Manage keys properly.** Keep keys out of source/bundles, store them in a secrets manager / KMS / Workers secrets, separate keys per purpose, and rotate them. Keep encryption keys away from the ciphertext.
- [ ] **Compare secrets in constant time.** Use `crypto.timingSafeEqual` / `hmac.compare_digest` for tokens, MACs, and bearer secrets.
- [ ] **Don't roll your own.** Use vetted libraries (libsodium/`tweetnacl`, WebCrypto, `cryptography`, platform AEAD). Treat "I wrote a small cipher" as a vulnerability.

### Secure Code Patterns

**Password hashing (Python — Argon2id):**

```python
# BAD: fast, unsalted hash — cracked at billions/sec on a GPU
import hashlib
def store_pw(p): return hashlib.sha256(p.encode()).hexdigest()  # CWE-916 / CWE-328
```

```python
# GOOD: memory-hard KDF, per-password salt and verification handled by the library
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

ph = PasswordHasher()  # Argon2id with sane defaults; tune time/memory cost to your box

def store_pw(password: str) -> str:
    return ph.hash(password)  # salt is embedded in the output string

def check_pw(stored_hash: str, password: str) -> bool:
    try:
        ph.verify(stored_hash, password)
        # transparently upgrade cost if parameters changed
        if ph.check_needs_rehash(stored_hash):
            ...  # re-hash and persist
        return True
    except VerifyMismatchError:
        return False
```

**Authenticated encryption (TypeScript / WebCrypto — AES‑256‑GCM):**

```typescript
// BAD: home-rolled "encryption" is reversible encoding; provides zero confidentiality
const encrypt = (s: string) => Buffer.from(s).toString("base64"); // not encryption (CWE-327)
```

```typescript
// GOOD: AES-256-GCM (AEAD) with a fresh 96-bit random nonce per message.
// Key comes from a secrets manager / Workers secret — never hardcoded.
async function encrypt(plaintext: string, key: CryptoKey): Promise<string> {
  const iv = crypto.getRandomValues(new Uint8Array(12)); // unique per message — NEVER reuse
  const ct = await crypto.subtle.encrypt(
    { name: "AES-GCM", iv },
    key,
    new TextEncoder().encode(plaintext),
  );
  // ship iv alongside ciphertext (it is not secret); GCM tag is appended by WebCrypto
  return `${Buffer.from(iv).toString("base64")}.${Buffer.from(new Uint8Array(ct)).toString("base64")}`;
}

async function decrypt(token: string, key: CryptoKey): Promise<string> {
  const [ivB64, ctB64] = token.split(".");
  const iv = Buffer.from(ivB64, "base64");
  const ct = Buffer.from(ctB64, "base64");
  // decrypt() throws if the GCM tag fails — integrity is verified for free
  const pt = await crypto.subtle.decrypt({ name: "AES-GCM", iv }, key, ct);
  return new TextDecoder().decode(pt);
}
```

**JWT verification (TypeScript — pin the algorithm):**

```typescript
// BAD: trusts the algorithm declared inside the untrusted token header
jwt.verify(token, key); // accepts alg:none / RS256→HS256 confusion (CWE-347)
```

```typescript
// GOOD: pin the expected algorithm(s); reject everything else; verify claims
import { jwtVerify, importSPKI } from "jose";

const pubKey = await importSPKI(process.env.JWT_PUBLIC_KEY!, "RS256");

const { payload } = await jwtVerify(token, pubKey, {
  algorithms: ["RS256"], // never let the token choose; this blocks alg:none and HS confusion
  issuer: "https://your-issuer",
  audience: "investing-api",
  // jose validates exp/nbf automatically
});
```

**CSPRNG for tokens (Python and TypeScript):**

```python
# BAD: Math-style PRNG is predictable; not for security tokens
import random
reset_token = str(random.random())  # CWE-330 / CWE-338
```

```python
# GOOD: cryptographically secure, URL-safe token
import secrets
reset_token = secrets.token_urlsafe(32)  # 256 bits of entropy
```

```typescript
// GOOD (edge/Workers): CSPRNG token + a CSP nonce, both unguessable & per-request
const token = crypto.getRandomValues(new Uint8Array(32)); // 256-bit token
const cspNonce = btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(16))));
```

**Constant-time bearer comparison (the pattern already used in `src/services/auth.ts`):**

```typescript
// BAD: leaks the secret byte-by-byte via early-exit timing
if (provided === process.env.FULLSCAN_SECRET) ok();
```

```typescript
// GOOD: length-checked, constant-time compare
import { timingSafeEqual } from "node:crypto";
function safeEqual(a: string, b: string): boolean {
  const ab = Buffer.from(a), bb = Buffer.from(b);
  return ab.length === bb.length && timingSafeEqual(ab, bb);
}
```

### Defense in Depth

- **HSTS + preload + redirect** so a single plaintext request can't be MITM'd; disable legacy TLS at the edge/Cloudflare and on origin.
- **Encrypt sensitive data at rest** even behind RLS — defense for the day the DB or a backup leaks. For `portfolio_state.json` and `.env`-style local files, prefer OS keychain / an encrypted volume over plaintext on disk.
- **Per-purpose keys + rotation** so one leaked key has bounded blast radius and rotation is routine, not an emergency.
- **Short-lived tokens + refresh** (Supabase session refresh in `web/middleware.ts`) so a stolen JWT expires quickly.
- **Secrets manager / KMS** (Workers secrets, Cloudflare/Vault/KMS) rather than env files in production; never `NEXT_PUBLIC_*` for anything secret.

### Detection & Monitoring

- **TLS/posture scans** — run SSL Labs / `testssl.sh` against public endpoints; alert on protocol/cipher regressions and expiring certs.
- **Static analysis / secret scanning** — `gitleaks`, `trufflehog`, Semgrep crypto rules, and dependency audits to catch weak algorithms, hardcoded keys, `Math.random()` for tokens, and `alg:none`-prone JWT usage.
- **Header checks in CI** — assert `Strict-Transport-Security` and HTTPS-only redirects are present (ties to 11-security-headers-csp).
- **Auth/verification failures** — log and alert on JWT verification errors, unexpected `alg` values, and constant-time-compare failures (ties to 55-logging-monitoring-detection).
- **Dependency advisories** — watch for CVEs in your TLS stack and JWT/crypto libraries; patch promptly (Heartbleed-class lessons).

## How to Apply

### Decision Checklist

- **Need to store a password?** Argon2id (or scrypt/bcrypt). Never a plain hash, never encryption.
- **Need to verify data is unchanged but not hide it?** HMAC-SHA-256 or a digital signature — a hash, not encryption.
- **Need to hide data and detect tampering?** AEAD: AES‑256‑GCM or ChaCha20‑Poly1305 with a unique nonce.
- **Need a token/ID/nonce/salt?** CSPRNG only (`secrets`, `crypto.getRandomValues`, `crypto.randomBytes`).
- **Verifying a JWT?** Pin `algorithms`, verify signature + `exp`/`iss`/`aud`, ignore token-supplied key hints.
- **Comparing a secret?** Constant-time compare, length-checked.
- **Where does the key live?** Secrets manager / KMS / Workers secret — not source, not the client bundle, not next to the ciphertext.
- **Tempted to write a cipher?** Stop; use libsodium/WebCrypto/`cryptography`.

### Common Mistakes

1. **Hashing passwords with MD5/SHA-1/SHA-256.** Fast hashes are for integrity, not passwords; use a memory-hard KDF.
2. **Encrypting passwords instead of hashing them.** Reversible storage means one key leak = all plaintext passwords.
3. **AES-CBC/ECB or any unauthenticated mode.** No integrity → padding oracles and tampering. Use AEAD.
4. **Reusing or hardcoding the IV/nonce.** Nonce reuse under one key breaks GCM/CTR completely; IVs must be unique and random.
5. **`Math.random()` / `random.random()` for tokens, salts, or IDs.** Predictable; always CSPRNG.
6. **Trusting the JWT header's `alg`.** Enables `alg:none` and RS/HS confusion; pin algorithms server-side.
7. **`==`/`===` on secrets and MACs.** Timing side channel; use constant-time compare.
8. **Keys in git, bundles, logs, or `NEXT_PUBLIC_*`.** Treat any committed/shipped key as already compromised — rotate.
9. **No HSTS / allowing legacy TLS.** One downgraded request is enough for a MITM.
10. **Rolling your own crypto** (custom ciphers, base64 "encryption", homemade KDFs). Almost always broken; use vetted libraries.

### Integration with Other Topics

- **07-injection-sql-nosql** — SQLi is a primary path to exfiltrating the hash/key tables this file protects.
- **11-security-headers-csp** — HSTS and HTTPS enforcement (data-in-transit) live here; CSP nonces must come from a CSPRNG.
- **36-jwt-security / 35-oauth-oidc** (api-auth-security) — full treatment of JWT `alg` pinning, key rotation, and OAuth token handling.
- **39-secrets-management** (secrets-supply-chain) — key storage, rotation, and keeping `service_role`/bearer secrets out of source and bundles.
- **28-supabase-rls** — encryption-at-rest complements RLS; RLS gates access, crypto protects the leaked dump.
- **16-nextjs-middleware-authz** — session JWT refresh and verification at the edge.
- **52-securing-vibecoded-checklist** — crypto-misuse checks (weak hashes, `Math.random()` tokens, hardcoded keys) that AI-generated code frequently gets wrong.

## Resources

### Essential Reading

- OWASP Top 10:2025 — A04 Cryptographic Failures: https://owasp.org/Top10/2025/
- OWASP Cryptographic Storage Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html
- OWASP Password Storage Cheat Sheet (Argon2id/scrypt/bcrypt guidance): https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
- OWASP Transport Layer Security Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Protection_Cheat_Sheet.html

### Online Resources

- CWE-327 / CWE-326 / CWE-330 / CWE-916 / CWE-347: https://cwe.mitre.org/data/definitions/327.html
- Mozilla TLS configuration guidance & generator: https://wiki.mozilla.org/Security/Server_Side_TLS and https://ssl-config.mozilla.org/
- MDN Web Crypto API (`SubtleCrypto`, `getRandomValues`): https://developer.mozilla.org/en-US/docs/Web/API/Web_Crypto_API
- `jose` (JS) and PyJWT/`python-jose` docs for algorithm pinning; Argon2 reference (libsodium / `argon2-cffi`).
- SSL Labs Server Test and `testssl.sh` for TLS posture scanning.

### Practice Exercises

1. **Crack the bad hash.** Generate 100 SHA-256(password) hashes and an Argon2id set; run `hashcat`/`john` against both and compare crack rates — internalize why fast hashes lose.
2. **Break unauthenticated encryption.** Implement AES-CBC without a MAC, then build a padding oracle to recover a byte; switch to AES-GCM and confirm the attack fails.
3. **Forge a JWT.** Take a vulnerable verify call, mint a token with `alg:none`, then with RS256→HS256 using the public key; fix it by pinning `algorithms` and confirm both forgeries are rejected.
4. **Audit the investing stack.** Grep for `Math.random`, plaintext secret comparisons, hardcoded keys (e.g., the `FRED_API_KEY` fallback in `core/config.py`), and unencrypted at-rest files (`portfolio_state.json`); write a remediation PR for each.
5. **Lock down TLS.** Run `testssl.sh` against a staging origin, disable TLS 1.0/1.1 and weak ciphers, add HSTS, and re-scan to A+.
