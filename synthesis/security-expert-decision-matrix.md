# Decision Matrix — Security

Routing and trade-off tables for the security panel. Every cell points to one or more expert files in `experts/security/` (referenced by number). Use this to go from a problem to the right file fast.

---

## 1. Attack → Mitigation Routing

| If you are worried about… | Read these files |
|---------------------------|------------------|
| SQL/NoSQL injection | 07, 21, 32 |
| XSS (stored/reflected/DOM) | 08, 11 (CSP) |
| CSRF / forged state-changing requests | 09, 12, 17 (server actions), 46 (CORS) |
| SSRF / internal network reach | 10, 19 (Next.js image/route), 44 |
| Broken access control / IDOR / BOLA | 06, 28 (RLS), 32, 34 |
| Auth bypass in Next.js middleware | 16 (**CVE-2025-29927**), 06 |
| Leaking secrets/PII to the client | 18 (RSC), 15, 29 (keys), 27 |
| Weak crypto / JWT confusion | 13, 36 |
| Insecure deserialization / RCE (Python) | 22, 23 |
| Hardcoded / leaked secrets | 27, 39, 42 |
| Vulnerable / malicious dependencies | 26, 40, 49 (hallucinated), 53 (SCA) |
| Prompt injection / LLM abuse | 50, 51, 47 |
| DoS / cost exhaustion / brute force | 38, 45, 05 |
| Cache poisoning | 20, 11 |
| File upload / path traversal | 14 |
| An untrusted local process requests a privileged operation | 62 (authenticate the process and authorize each operation), 65 (bound socket resources) |
| The daemon executable changes after approval | 63 (bind the bundled program to launch policy), 64 (verify nested code identity) |
| The released app or DMG differs from what was approved | 64 (signature, runtime and ticket), 68 (digest and authenticated provenance) |
| Local identifiers or Apple credentials reach a public repository | 70 (staged data, metadata and history), 42 (rotate exposed credentials) |
| A macOS helper release needs a security audit | 71 (verification playbook and report), 61 (scope and boundaries) |

---

## 2. Authentication: which mechanism?

| Criterion | Server session (cookie) | Stateless JWT | Supabase Auth (GoTrue) |
|-----------|-------------------------|---------------|------------------------|
| Revocation | Easy (server-side) | Hard (needs deny-list) | Managed (refresh rotation) |
| Scaling | Needs shared store | Trivial | Managed |
| XSS exposure | Low (HttpOnly cookie) | High if in localStorage | Low (SSR HttpOnly cookies) |
| Best for | Classic web apps | Service-to-service, APIs | Apps already on Supabase |
| Files | 12, 05 | 36, 37 | 30, 29 |

**Decision tree**
1. Already on Supabase + need human login? → **Supabase Auth** (30), store session via `@supabase/ssr` HttpOnly cookies, always verify with `getUser()` not `getSession()`.
2. Machine-to-machine / internal API? → **bearer token or JWT** (37, 36) with timing-safe compare and rotation.
3. Classic server-rendered app, you control the backend? → **server session cookie** (12).
4. Never store tokens in `localStorage` if a cookie will do (08, 12).

---

## 3. Authorization model

| Model | When to use | Complexity | Files |
|-------|-------------|------------|-------|
| RBAC (roles) | Coarse role tiers (admin/user) | Low | 06 |
| ABAC (attributes) | Context-dependent (owner, tenant, time) | Medium | 06 |
| ReBAC (relationships) | Sharing graphs, "can edit if collaborator" | High | 06 |
| Postgres RLS | Data-layer enforcement in Supabase/Postgres | Medium | 28, 32 |

**Rule**: enforce authorization at the **data layer** (RLS, 28) as the source of truth; treat UI/route checks as UX, not security. Default to **deny** (06).

---

## 4. Where to enforce authz in Next.js (defense in depth)

| Layer | Use it for | Never rely on it alone | File |
|-------|-----------|------------------------|------|
| Middleware | Coarse redirects, session refresh | YES — bypassable (CVE-2025-29927) | 16 |
| Route handler / Server Action | Per-request authz + validation | Combine with data layer | 17, 19 |
| Data Access Layer / RLS | The real gate | This is the source of truth | 18, 28 |

**Decision tree**
1. Is this the *only* authz check? → it must be in the route/action **and** backed by RLS (28), not in middleware (16).
2. Returning data to a client component? → apply taint/DAL patterns (18) so secrets/PII never serialize across the boundary (15).

---

## 5. Secrets strategy

| Option | Good for | Caveats | Files |
|--------|----------|---------|-------|
| `.env` (local) | Local dev only | Never commit; gitignore; no fallback keys | 27, 39 |
| Platform secrets (Wrangler/CF, Vercel) | Edge/serverless runtime | Out-of-band, rotatable | 43, 39 |
| Vault / cloud KMS | Teams, dynamic secrets, audit | Operational overhead | 39 |
| OS keychain | Local sensitive data at rest | Single-machine | 27, 39 |

**Decision tree**
1. Secret used by Cloudflare Workers/Pages? → **platform secret binding** (43), never `NEXT_PUBLIC_*`.
2. Secret in a repo or log right now? → **rotate immediately**, then add detection (42).
3. Hardcoded fallback key in code (e.g. `os.environ.get('X', 'literal')`)? → remove it; fail closed (27).
4. Add `gitleaks` + push protection to prevent recurrence (42, 41).

---

## 6. Supabase key usage

| Key | Where it may live | Bypasses RLS? | Files |
|-----|-------------------|---------------|-------|
| anon / publishable | Browser, client bundles | No (RLS enforced) | 29, 28 |
| service_role / secret | Server-only (Workers, CLI) — never client | **Yes** | 29, 31 |

**Rule**: a `service_role`/secret key in any client-delivered code or public env is full-database compromise (29). Gate every `public` table with RLS (28, 32); a single missing `ENABLE ROW LEVEL SECURITY` exposes the table via the PostgREST Data API to anyone with the anon key (33).

---

## 7. Securing AI-generated / "vibecoded" code

**Decision tree**
1. Does the app have an LLM feature (chat, RAG, agent)? → add 50 (LLM Top 10) + 51 (prompt injection) to the audit.
2. Was the dependency list AI-suggested? → verify every package exists and is legitimate before install; pin with lockfiles (49, 40, 26).
3. Run the hardening gate (52) covering, in priority order:

| Priority | Check | File |
|----------|-------|------|
| 1 | Secrets not hardcoded / not in client bundle | 27, 29, 39 |
| 2 | Every endpoint/action has authz + RLS | 06, 17, 28 |
| 3 | All input validated (pydantic/Zod) | 25 |
| 4 | No string-concat SQL / no `shell=True` / no `pickle` | 21, 23, 22 |
| 5 | Dependencies pinned + scanned | 26, 40, 53 |
| 6 | Rate limiting on expensive/POST endpoints | 38, 45 |
| 7 | Security headers / CSP | 11 |
| 8 | Logging without secrets; basic detection | 55 |

---

## 8. Choosing security tooling

| Tool class | Finds | Examples | File |
|------------|-------|----------|------|
| SAST | Code-level bugs (injection, authz) | Semgrep, CodeQL, Bandit, eslint-plugin-security | 53 |
| SCA | Vulnerable/malicious deps | Snyk, Dependabot, pip-audit, npm audit | 53, 40 |
| Secret scanning | Leaked credentials | gitleaks, trufflehog, GitHub push protection | 42 |
| DAST | Runtime vulns on a live app | OWASP ZAP, Burp | 53 |
| WAF / rate limit | Network-layer abuse | Cloudflare WAF + Rate Limiting | 45 |

**Minimum viable set for a small team**: SCA + secret scanning + one SAST linter + Cloudflare WAF (60) — ~80% coverage at near-zero recurring cost.

---

## 9. Rate limiting / DoS protection

| Need | Approach | Files |
|------|----------|-------|
| Brute-force on auth | Per-account + per-IP throttling, lockout/backoff | 05, 38 |
| Expensive endpoint abuse (cost) | App-level rate limit + auth + WAF rule | 38, 45 |
| Volumetric DDoS | Cloudflare DDoS + bot management | 45 |
| Scraper/enumeration | Pagination caps + rate limit + WAF | 38, 33 |

**Rule**: any expensive or state-changing POST (e.g. a "regenerate scan" endpoint) needs an application-level limit *and* an edge WAF rule — a leaked bearer token otherwise = unbounded cost (38, 37).

---

## 10. "I'm building X" → start here

| Building… | Read, in order |
|-----------|----------------|
| A Next.js dashboard on Supabase | 15 → 16 → 28 → 29 → 18 → 11 → 30 |
| A Python backend / CLI | 27 → 21 → 25 → 22/23 → 24 → 26 |
| A public API (Workers/Hono/FastAPI) | 34 → 06 → 37 → 36 → 38 → 46 |
| An LLM-powered feature | 50 → 51 → 47 → 25 |
| A CI/CD + deploy pipeline | 41 → 40 → 42 → 39 |

---

## 11. Prioritization (severity)

Fix in this order when triaging findings:
1. **Critical** — full-DB compromise or RCE: leaked `service_role`/secret key (29), missing RLS (28), SQLi (07/21), deserialization RCE (22), auth bypass (16), hardcoded/leaked secrets (42).
2. **High** — account/session takeover or data exposure: broken authz (06), XSS (08), SSRF (10/19), JWT flaws (36), missing rate limiting on costly endpoints (38).
3. **Medium** — hardening and posture: missing headers/CSP (11), logging gaps (55), standards/tooling adoption (58, 60).

Use each file's `Severity` metadata field and the `experts/security/resource-index.md` severity column to sort a backlog.
