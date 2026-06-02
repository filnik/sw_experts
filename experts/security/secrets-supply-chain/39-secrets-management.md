# Secrets Management

> **Category**: secrets-supply-chain · **Stack**: Cross · **OWASP/CWE**: CWE-798 (Hardcoded Credentials), CWE-522 (Insufficiently Protected Credentials), CWE-312 (Cleartext Storage of Sensitive Info), CWE-532 (Sensitive Info in Logs), OWASP A02:2025 (Security Misconfiguration), A04:2025 (Cryptographic Failures), OWASP CI/CD CICD-SEC-6 (Insufficient Credential Hygiene) · **Severity**: High · **Investing-relevance**: Secrets span every tier — Cloudflare Worker bearer tokens (`FULLSCAN_SECRET`, `GEOMONITOR_TOKEN`), the Supabase `service_role` key (bypasses RLS), and the Python CLI's `.env` (Alpaca, Telegram, FRED, X cookies) with a hardcoded `FRED_API_KEY` fallback.

## Profile

### What It Is

Secrets management is the end-to-end discipline of generating, storing, distributing, using, rotating, and revoking the credentials a system needs — API keys, DB passwords, signing keys, OAuth client secrets, service tokens, TLS private keys — without ever exposing them in code, logs, client bundles, or version control.

It is best understood as a **lifecycle**:

1. **Generation** — high-entropy, provider-issued or CSPRNG-generated; scoped to least privilege.
2. **Storage** — encrypted at rest in a purpose-built store (Vault, cloud KMS/Secret Manager, OS keychain), never plaintext in a repo or a synced file.
3. **Distribution** — injected into a workload at deploy/runtime (platform secret bindings, IAM-scoped fetch, short-lived tokens), not baked into images or shipped to the browser.
4. **Use** — read just-in-time, kept in memory, passed via headers/params (not interpolated into logged strings).
5. **Rotation** — on a schedule and immediately on suspected exposure; dynamic/short-lived creds make this automatic.
6. **Revocation / expiry** — leases expire; compromised creds are killed centrally.

The hardest structural problem is **secret-zero** (a.k.a. the bootstrapping problem): to *fetch* secrets from a vault, a workload needs *one* credential to authenticate to the vault — so what protects that one? The answer is to eliminate the static secret-zero entirely using workload identity (cloud IAM roles, Kubernetes/OIDC-bound service accounts, AppRole with response-wrapping), so the "first secret" is an attested machine identity rather than a string you stored somewhere.

### Why It Matters (impact / blast radius)

A leaked secret is rarely "just" a leaked secret — it is lateral movement and, often, money:

- A leaked **Supabase `service_role` key** bypasses Row-Level Security entirely: full read/write to every table, every user's data.
- A leaked **broker key** (Alpaca) can place/cancel trades and move funds.
- A leaked **signing key** (JWT secret, Flask `SECRET_KEY`) lets an attacker forge sessions and tokens — authentication is over.
- A secret in a **client bundle** (`NEXT_PUBLIC_*`, a key shipped to React) is world-readable the instant the page loads; there is no "obfuscation" that helps.
- Secrets in **Git history persist forever**: deleting the file in a later commit does *not* remove it. The only remediation is rotation.

Automated scanners (and attackers) crawl public — and breached private — repos within minutes of a push. Treat any secret that has touched a repo, a log aggregator, a CI artifact, or a browser as **compromised**, and rotate it.

### Where It Appears (affected stacks/components)

- **Edge/serverless**: Cloudflare Workers/Pages secrets (`wrangler secret put`, Secrets Store bindings), Vercel/Netlify env, Lambda env + KMS.
- **Backends**: env vars, `.env` files, config maps, framework settings objects.
- **Client bundles**: anything prefixed `NEXT_PUBLIC_` / `VITE_` / `REACT_APP_` is **public**; never put a secret there.
- **CI/CD**: pipeline secrets, `GITHUB_TOKEN`, OIDC federation, build args.
- **Local dev**: `.env`, OS keychain (macOS Keychain, libsecret, Windows Credential Manager), session/cookie jars, local state files.
- **Containers/images**: build-time `ARG`/`ENV`, layer caches, baked-in config.

### Key References (OWASP/CWE/CVE IDs)

- **CWE-798** — Use of Hard-coded Credentials.
- **CWE-522** — Insufficiently Protected Credentials.
- **CWE-312** — Cleartext Storage of Sensitive Information.
- **CWE-532** — Insertion of Sensitive Information into Log File.
- **OWASP Top 10 2025** — A02 Security Misconfiguration, A04 Cryptographic Failures.
- **OWASP CI/CD Top 10** — CICD-SEC-6 (Insufficient Credential Hygiene).
- **NIST SP 800-57** (key management) and **SP 800-63B** (secret/credential guidance).

## Attack Surface & Techniques

### Attack Vectors

1. **Repo / Git-history scraping.** Bots (`trufflehog`, `gitleaks`, GitHub secret scanning) grep commits, branches, and PRs for high-entropy strings and known prefixes (`sk-`, `AKIA`, `xoxb-`, `eyJ…`, `glpat-`). A committed `.env` is the canonical leak.
2. **Client-bundle exposure.** A secret placed in `NEXT_PUBLIC_*` or imported into client code ships to every visitor's browser and CDN cache.
3. **Logs and tracebacks.** `logger.info(f"calling {url}?api_key={key}")`, an unhandled exception over an interpolated URL, or a request dump that includes the `Authorization` header (CWE-532).
4. **Secret-zero theft.** If the bootstrap credential (the token that fetches from the vault) is itself a long-lived static string sitting in env or on disk, stealing it unlocks the whole vault.
5. **Image / layer leakage.** Secrets passed as Docker `ARG`/`ENV` persist in image layers and history; `docker history` and registry pulls expose them.
6. **Over-broad blast radius from static keys.** One long-lived admin key shared across services and environments means a single dev-laptop compromise burns prod.
7. **Malicious dependency reads `process.env` / `os.environ`.** A compromised package exfiltrates the entire environment — every secret you injected as an env var (see the CI/CD examples below).

### Real-World Examples / CVEs

- **CVE-2025-30066 — `tj-actions/changed-files` (March 2025).** The action's tags were retroactively repointed to a malicious commit that dumped CI runner secrets into build logs, where they could be read from public workflow logs. Affected **through v45.0.7**; fixed in **v46.0.1**. A related compromise, **CVE-2025-30154** (`reviewdog/action-setup`), was part of the same campaign. CISA-confirmed. Direct lesson: secrets injected into CI are only as safe as every action in the pipeline — **pin actions by full commit SHA**, not tags.
- **CVE-2024-3094 — XZ Utils backdoor (March 2024, CVSS 10.0).** A multi-year social-engineering supply-chain attack planted a backdoor in `liblzma` affecting **5.6.0 and 5.6.1**; fixed in **5.6.2** (CISA guidance: downgrade to <5.6.0). Not a secrets bug per se, but it underscores why dynamic, short-lived creds limit damage when build/runtime trust is broken.
- **`ctx` PyPI hijack (May 2022).** A hijacked package was weaponized to exfiltrate environment variables (including AWS keys) to an attacker — the canonical demonstration of why **secrets-in-env-vars become supply-chain loot**. A documented incident, not a CVE.

> Accuracy note: most secret-*leakage* itself is a weakness *class* (CWE-798/522/312/532), not a single CVE. The CVEs above are supply-chain incidents whose payload was credential theft. Do not cite a fabricated CVE for "leaked `.env`" — there isn't one.

### Threat Model (who, what, severity)

| Who | Capability | What they get | Severity |
|-----|-----------|---------------|----------|
| Opportunistic bot | Scrapes public repos/logs/CI artifacts | Any committed/logged key, within minutes | High |
| Browser visitor | Views client bundle / network tab | Any `NEXT_PUBLIC_*` "secret" | High |
| Malicious dependency | Runs in your process / CI | Entire `process.env` / `os.environ` | Critical |
| Stolen secret-zero | Has the bootstrap token | Everything the vault can issue | Critical |
| Compromised CI step | Reads runner env + logs | Deploy keys, registry tokens, cloud creds | Critical |
| Insider / contractor | Repo read access | Hardcoded fallbacks, history secrets | High |

## Mitigations

### Primary Defenses

- [ ] **Never put secrets in code, logs, or client bundles.** No hardcoded keys, no secrets in `NEXT_PUBLIC_*`/`VITE_*`, no `Authorization` headers in log lines.
- [ ] **Use a real secret store** in production: HashiCorp Vault, cloud KMS/Secret Manager (AWS, GCP, Azure), Doppler, or platform bindings (Cloudflare Workers secrets / Secrets Store). `.env` is for local dev only.
- [ ] **Prefer short-lived / dynamic credentials** over long-lived static keys: Vault dynamic secrets with leasing, cloud STS tokens, OIDC-federated CI creds.
- [ ] **Solve secret-zero with workload identity**, not a stored bootstrap key: cloud IAM roles, OIDC/Kubernetes service accounts, Vault AppRole with response-wrapping.
- [ ] **Encrypt at rest** everywhere (envelope encryption via KMS); restrict any local secret file to `0600` and keep it out of synced/backed-up dirs.
- [ ] **Scope and separate keys** per service and per environment (dev/staging/prod), least-privilege, read-only where the provider supports it.
- [ ] **Rotate on a schedule and immediately on exposure.** Any secret that touched a repo, log, browser, or CI artifact is burned.
- [ ] **Scan continuously**: `gitleaks`/`trufflehog`/`detect-secrets` in pre-commit and CI; enable GitHub secret scanning + **push protection**.

### Secure Code Patterns

**Client vs server boundary (Next.js) — the most common cross-stack leak:**

```typescript
// BAD: a secret prefixed NEXT_PUBLIC_* is inlined into the JS bundle (CWE-312).
// It is visible to every visitor in DevTools → Sources / Network. There is no undo.
const SERVICE_ROLE = process.env.NEXT_PUBLIC_SUPABASE_SERVICE_ROLE!; // shipped to browser!
export const admin = createClient(url, SERVICE_ROLE);
```

```typescript
// GOOD: secrets live only in server-side env (no NEXT_PUBLIC_ prefix).
// This module must never be imported by a client component.
import "server-only"; // build-time guard: errors if pulled into the client bundle
import { createClient } from "@supabase/supabase-js";

const SERVICE_ROLE = process.env.SUPABASE_SERVICE_ROLE_KEY; // server-only env
if (!SERVICE_ROLE) throw new Error("SUPABASE_SERVICE_ROLE_KEY is required");

export const adminClient = createClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL!, // URL is fine to expose; the key is not
  SERVICE_ROLE,
);
```

**Cloudflare Workers — env binding, not a constant (the `investing` API):**

```typescript
// BAD: bearer secret hardcoded in the Worker source (CWE-798).
// It lives in the repo, in the deployed bundle, and in every git clone.
const FULLSCAN_SECRET = "fs_live_9c1a...";
```

```typescript
// GOOD: inject via `wrangler secret put FULLSCAN_SECRET` (encrypted at rest by Cloudflare).
// Read from the typed Env binding; compare timing-safely (see 37-api-keys-and-tokens).
import { timingSafeEqual } from "node:crypto";

interface Env {
  FULLSCAN_SECRET: string; // bound from Cloudflare secret store, not committed
}

function checkBearer(req: Request, env: Env): boolean {
  const provided = req.headers.get("authorization")?.replace("Bearer ", "") ?? "";
  const expected = env.FULLSCAN_SECRET;
  const a = Buffer.from(provided);
  const b = Buffer.from(expected);
  return a.length === b.length && timingSafeEqual(a, b);
}
```

Provision it with `wrangler secret put FULLSCAN_SECRET` (or, for shared/centralized secrets across multiple Workers, a **Secrets Store** binding). Never commit a secret to `wrangler.toml` / `wrangler.jsonc` — those are version-controlled; use `[vars]` only for non-secret config.

**Fail-fast on a required secret — no hardcoded fallback:**

```python
# BAD: hardcoded fallback ships a real key in source (CWE-798).
# This is the exact `core/config.py` FRED anti-pattern: the fallback is a live key.
import os
FRED_API_KEY = os.getenv("FRED_API_KEY", "a1b2c3realkey")
```

```python
# GOOD: required secret, no fallback — crash loud at startup, not mid-request.
import os

def require_secret(name: str) -> str:
    val = os.environ.get(name)
    if not val:
        raise RuntimeError(f"Missing required secret: {name}")
    return val

FRED_API_KEY = require_secret("FRED_API_KEY")
```

**Fetching from a secret manager with workload identity (no secret-zero string):**

```python
# GOOD: GCP Secret Manager via Application Default Credentials.
# The "first secret" is the workload's IAM identity (attached service account /
# Workload Identity Federation) — there is NO static bootstrap key on disk.
from google.cloud import secretmanager

def get_secret(project: str, name: str, version: str = "latest") -> str:
    client = secretmanager.SecretManagerServiceClient()  # uses ADC / workload identity
    path = f"projects/{project}/secrets/{name}/versions/{version}"
    resp = client.access_secret_version(name=path)
    return resp.payload.data.decode("utf-8")  # short-lived in memory; not logged
```

**OS keychain for local dev (instead of a plaintext `.env`):**

```python
# GOOD: store/retrieve a dev credential from the OS keychain (macOS Keychain,
# libsecret, Windows Credential Manager) — encrypted at rest by the OS,
# never written to a repo-adjacent file like portfolio_state.json.
import keyring

keyring.set_password("investing-cli", "ALPACA_API_KEY", "<key>")  # one-time setup
alpaca_key = keyring.get_password("investing-cli", "ALPACA_API_KEY")
```

### Defense in Depth

- **Envelope encryption via KMS.** The data key encrypts the secret; the KMS key encrypts the data key. Rotating the KMS key never re-encrypts terabytes of data.
- **`.env.example` with placeholders** committed to document required keys; the real `.env` is git-ignored *before the first commit*.
- **`server-only` / `client-only` guards** (Next.js) so a secret-bearing module physically cannot be bundled for the browser.
- **Per-environment, per-service scoping** so a dev-laptop leak can't touch prod, and a read job can't write.
- **Short leases.** Vault dynamic DB creds that expire in minutes mean a stolen credential is worthless by the time it's exfiltrated and reused.
- **Image hygiene.** Use BuildKit secret mounts (`--mount=type=secret`), never `ARG`/`ENV`, so secrets don't persist in layers.

### Detection & Monitoring

- **Pre-commit:** `gitleaks protect --staged`, `detect-secrets-hook`, or `trufflehog` to block secrets before they land.
- **CI:** `gitleaks detect` (full history), `trufflehog` with live verification, framework-specific linters (`bandit` flags `B105`/`B106`).
- **Platform:** GitHub secret scanning + **push protection** (rejects pushes with known key formats; default-on and free for public repos).
- **Runtime:** alert on secrets appearing in logs (key-shaped strings), on `service_role`/admin keys used from unexpected IPs, on access-pattern anomalies in Vault/KMS audit logs.
- **Rotation drills:** maintain a per-provider rotation runbook and exercise it.

## How to Apply

### Decision Checklist

- Does this value need to reach the **browser**? → It is **not** a secret-safe candidate; if it's sensitive, the design is wrong. Keep secrets server-side only.
- Is this **production**? → Use a managed secret store (Vault / cloud Secret Manager / Doppler / platform binding), not a committed file.
- Can I use a **short-lived/dynamic** credential instead of a static key? → Almost always yes; prefer it.
- How does this workload authenticate to fetch its secrets — and is that **secret-zero** a static string or a **workload identity**? → Eliminate static bootstrap secrets.
- Is the secret **scoped** (least privilege) and **per-environment**? → A dev leak must not compromise prod.
- Is there a **rotation plan**, and have any already-exposed secrets been rotated (not just deleted)?
- Is **secret scanning** running in pre-commit *and* CI, with push protection on?

### Common Mistakes

1. **Putting a secret in `NEXT_PUBLIC_*` (or `VITE_`/`REACT_APP_`).** It ships to every browser. The prefix *is* a publication declaration.
2. **Hardcoded fallback "for convenience."** `os.getenv("KEY", "realvalue")` — the most common way a live key reaches source. Fail loud instead.
3. **Deleting a secret in a new commit and assuming it's gone.** Git history is forever; rotate it.
4. **Committing secrets to `wrangler.toml` `[vars]`** instead of `wrangler secret put`. `[vars]` is version-controlled plaintext.
5. **A long-lived static secret-zero** that unlocks the entire vault — defeats the point of the vault.
6. **One admin key shared across all services and environments.** Maximum blast radius from a single leak.
7. **Secrets via Docker `ARG`/`ENV`,** which persist in image layers and `docker history`.
8. **Logging request URLs/headers wholesale,** putting `?api_key=` and `Authorization` into the log aggregator (CWE-532).
9. **Treating `.env` as production config** instead of a local-dev convenience; real prod values belong in the platform store.

### Integration with Other Topics

- **40-dependency-supply-chain** — malicious deps that read `process.env`/`os.environ` (the `ctx` incident) and the `tj-actions` CVE; lockfiles and pinning.
- **41-ci-cd-pipeline-security** — OIDC federation for short-lived cloud creds, pinning actions by SHA, least-privilege `GITHUB_TOKEN`, CICD-SEC-6 credential hygiene.
- **42-secret-scanning-and-rotation** — `gitleaks`/`trufflehog`/`detect-secrets`, push protection, and rotation runbooks that operationalize this file.
- **27-python-secrets-and-config** — Python-specific `.env`, `pydantic-settings`, `SecretStr`, and the `FRED_API_KEY` fallback fix.
- **28-supabase-rls** & **29-supabase-keys-and-roles** — why a leaked `service_role` key bypasses RLS and the blast radius that implies.
- **36-jwt-security** / **37-api-keys-and-tokens** — signing-key hygiene and timing-safe bearer comparison for `FULLSCAN_SECRET`/`GEOMONITOR_TOKEN`.
- **43-cloudflare-workers-security** — Workers secret bindings, Secrets Store, and `wrangler` deployment hygiene.
- **52-securing-vibecoded-checklist** — secrets line items for AI-generated code, which loves hardcoded fallbacks and `NEXT_PUBLIC_` leaks.

## Resources

### Essential Reading

- The Twelve-Factor App — Factor III: Config (`12factor.net/config`).
- CWE-798, CWE-522, CWE-312, CWE-532.
- OWASP Top 10 2025 — A02 Security Misconfiguration, A04 Cryptographic Failures.
- NIST SP 800-57 (Key Management) and SP 800-63B (Authentication & Credential Lifecycle).

### Online Resources

- OWASP Cheat Sheet Series — *Secrets Management*.
- OWASP Top 10 CI/CD Security Risks — `owasp.org/www-project-top-10-ci-cd-security-risks/` (CICD-SEC-6).
- HashiCorp Vault docs — dynamic secrets, leasing, AppRole, response-wrapping.
- Cloud provider docs — AWS KMS / Secrets Manager, GCP Cloud KMS / Secret Manager, Azure Key Vault.
- Cloudflare docs — Workers secrets (`wrangler secret put`) and Secrets Store bindings.
- Doppler docs — secret sync to platforms.

### Practice Exercises

1. **Client-leak hunt.** Grep a Next.js repo for `NEXT_PUBLIC_` and classify each as "safe to publish" or "accidental secret." Move any real secret server-side behind a `server-only` import.
2. **Kill the fallback.** Find `getenv(..., default)` calls (and `wrangler.toml` `[vars]`) holding live secrets; convert each to fail-fast + a proper secret binding.
3. **Secret-zero design.** For one workload, replace a static bootstrap key with workload identity (cloud IAM role or OIDC service account) and verify it can still fetch from the secret manager.
4. **Dynamic credentials.** Stand up Vault (or cloud STS) issuing short-lived DB creds; confirm an expired lease is rejected and that no static DB password exists anywhere.
5. **Rotation drill.** Pick a provider (Alpaca, Supabase `service_role`, `FULLSCAN_SECRET`), write the rotation runbook, rotate it, and confirm both the old key is dead and the running workloads picked up the new one.
6. **History audit.** Run `gitleaks detect` over full history; for every hit, write and execute the rotation step (deletion is not remediation).
