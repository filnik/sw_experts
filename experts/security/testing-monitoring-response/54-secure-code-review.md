# Secure Code Review

> **Category**: testing-monitoring-response · **Stack**: Cross · **OWASP/CWE**: OWASP Top 10:2025 (A01 Broken Access Control, A04 Cryptographic Failures, A05 Injection, A06 Insecure Design), CWE-285 (Improper Authorization), CWE-89 (SQL Injection), CWE-79 (XSS), CWE-78 (OS Command Injection), CWE-798 (Hardcoded Credentials), CWE-117 (Log Injection), CWE-1426 (Improper Validation of Generative AI Output) · **Severity**: High · **Investing-relevance**: The investing API runs every reviewed change with the Supabase `service_role` key (bypasses RLS) and ships unrate-limited POST endpoints — a missed authz or injection sink in a diff there is full read/write to every user's data, so the review is the last gate before production.

## Profile

### What It Is

**Secure code review** is the deliberate, security-focused inspection of source code — and crucially the *diff* — to find vulnerabilities before they ship. It is distinct from a general code review (which optimizes for correctness, style, and maintainability) and from automated scanning (which finds *known patterns*). A human secure review finds the things scanners cannot: broken authorization logic, business-logic flaws, trust-boundary mistakes, and "this is technically valid but exposes data" decisions.

The defining move of a mature secure review is that it is **threat-led**, not line-led. You do not read every line hoping to spot something bad. You ask, for each change: *what trust boundary does this cross, what is the most damaging thing an attacker could do with it, and does the code prevent that?* You let static analysis (Semgrep, CodeQL, Bandit) handle the mechanical pattern-matching at scale, and you spend your human attention on the things that require understanding intent — authorization, data exposure, and the gap between what the code does and what the author *thought* it does.

Two forces have made secure review more important, not less, in 2026:

- **Diff-focused review is the norm.** Almost no one reviews a whole repo; they review pull requests. That is good (small, contextual, fast) but dangerous, because a diff hides its blast radius — a three-line change to a shared auth helper can de-secure twenty call sites you never see in the patch.
- **A large fraction of the diff is now AI-generated.** Reviewing an AI-authored PR is a different discipline from reviewing a human's. The code is fluent, confidently formatted, and frequently insecure in *common* ways (string-built SQL, `dangerouslySetInnerHTML`, `verify=False`, permissive CORS, missing authz) because those patterns are extremely common in the training corpus. The reviewer is now the only party holding the threat model in their head.

### Why It Matters (impact / blast radius)

Code review is the **highest-leverage, lowest-cost** security control you have. It catches vulnerabilities at the cheapest possible point — before merge, before deploy, before they are reachable from the internet — and it catches the *logic* bugs (authorization, business logic, data exposure) that no scanner reliably finds. A missed authz check is not a defect that degrades quality; it is, on day one, an exploitable path to every record the endpoint can reach.

The blast radius is determined by *what the changed code touches*, and reviews systematically under-weight this because the diff looks small:

- **Privilege.** In the investing stack, the Hono API runs with the Supabase `service_role` key, which *bypasses RLS entirely*. A subtly-wrong `if (token)` check or a missing tenant filter in a reviewed Worker is not a bug — it is full read/write to every user's `picks` and `user_profiles`. The most privileged code needs the *most* scrutiny, yet "internal backend" code routinely gets the least.
- **Shared surface.** A change to `src/services/auth.ts` (the timing-safe bearer comparison) or to `web/middleware.ts` (session refresh on every request) affects every protected route. The diff shows one file; the impact spans the whole app.
- **Sinks.** A single new sink — a `db.query(\`...${userInput}...\`)`, an `os.system(cmd)`, a `dangerouslySetInnerHTML` — is enough for SQL injection, command injection, or XSS regardless of how clean the rest of the PR is.

Severity is **High** because the review is the *last human gate*. After it, the code is trusted. Empirically, the things that slip through are exactly the high-impact, scanner-invisible classes: broken access control (OWASP A01, the #1 category in 2025) and injection (A05).

### Where It Appears (affected stacks/components)

- **Pull-request review on every stack** — Next.js Server Actions and route handlers, Hono/FastAPI/Flask endpoints, SQL/RLS migrations, Python CLIs, IaC, and CI config.
- **Auth and authorization code** — middleware, session handling, token comparison, RLS policies, role checks. The highest-value review target.
- **Any new sink** — database queries, template rendering, shell/OS calls, deserialization, file paths, redirects.
- **Configuration and infra changes** — CORS allow-lists, security headers/CSP, env handling, Wrangler/Cloudflare bindings, `service_role` usage.
- **Dependency manifests** — `package.json` / `requirements.txt` diffs (new, bumped, or — in AI PRs — *hallucinated* packages).
- **AI-generated PRs specifically** — large, fluent diffs where the human author did not meaningfully read or threat-model the code.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10:2025** — A01 Broken Access Control, A04 Cryptographic Failures, A05 Injection, A06 Insecure Design (the categories a review most often catches): https://owasp.org/Top10/2025/
- **OWASP Code Review Guide** — the canonical methodology.
- **CWE-285** Improper Authorization · **CWE-862** Missing Authorization · **CWE-639** Authorization Bypass (IDOR/BOLA).
- **CWE-89** SQL Injection · **CWE-79** XSS · **CWE-78** OS Command Injection · **CWE-502** Deserialization.
- **CWE-798** Use of Hard-coded Credentials · **CWE-117** Log Injection · **CWE-532** Sensitive Info in Logs · **CWE-1426** Improper Validation of Generative AI Output.

## Attack Surface & Techniques

### Attack Vectors

A secure reviewer is hunting for the things an attacker will hunt for. The recurring, high-yield categories:

- **Broken authorization (the #1 finding).** Missing authz check, wrong check (authentication present but no *authorization*), object-level access by client-supplied id (IDOR/BOLA), and "the frontend hides the button so the backend assumes it is safe." In a diff, this hides as a new endpoint or a new query that omits the `where user_id = auth.uid()` filter.
- **Injection sinks.** User-controlled data flowing into SQL (CWE-89), shell (CWE-78), an HTML/template sink (CWE-79), `eval`/deserialization (CWE-502), or a path. The review question is always *taint*: does untrusted input reach this sink without parameterization/escaping/allow-listing?
- **Input handling gaps.** No validation, validation on the *client only*, allow-listing replaced by deny-listing, mass-assignment, missing type/range checks. Zod/Pydantic schemas that exist but are not actually *applied* to the request.
- **Secrets in the diff.** Hardcoded API keys/tokens, a secret moved into a `NEXT_PUBLIC_*` env, a `.env` committed, a key logged. (The investing `core/config.py` hardcoded `FRED_API_KEY` fallback is the textbook anti-pattern.)
- **Crypto mistakes.** MD5/SHA1 for passwords, a fast hash instead of a KDF, `==` for secret comparison (timing leak), `Math.random()` for tokens, disabled TLS verification (`verify=False`), hardcoded IVs/keys, ECB mode.
- **Logging mistakes.** Secrets/PII written to logs (CWE-532), unsanitized user input in log lines (CWE-117 log injection), or *no* security logging at all on auth/access-control failures.
- **AI-PR-specific tells.** Confident-but-wrong patterns, hallucinated dependencies, `USING (true)` RLS, CORS `*`, "TODO: add auth" comments shipped as-is, and non-functional requirements (rate limit, idempotency, logging) silently absent because nobody asked for them.

### Real-World Examples / CVEs

- **CVE-2021-44228 "Log4Shell"** (Apache Log4j2 JNDI lookup RCE). Affects **2.0-beta9 – 2.14.1**, fully fixed in **2.17.1**; CVSS **10.0**; CWE-502/CWE-917. A vivid review lesson: an attacker-controlled *log message* reached a JNDI sink. Reviewers now treat "untrusted data into logging" and "what does this dependency do with my input" as first-class review concerns, and SCA tools (Snyk, Dependabot, pip-audit/npm audit) flag the vulnerable version in the manifest diff.
- **IDOR/BOLA in practice.** The most-reported real-world authz bug is an endpoint that accepts an object id from the client and returns it without checking ownership — exactly what `GET /picks?id=...` would be if it skipped the `scan_runs.is_public` / ownership gate. It is the OWASP API Security Top 10 **2023 #1 (BOLA)**. No scanner reliably catches it; a human reviewer asking "can I request *someone else's* id here?" does.
- **Hardcoded-credential leaks** (CWE-798) are among the most common findings in public-repo audits — a key committed in a config file or fallback, exactly the class secret scanners (TruffleHog, Gitleaks, GitHub Secret Protection) and a reviewer's eye both target.

*(Affected/fixed versions above are stated only where verified; do not assume an unstated component is on a fixed version.)*

### Threat Model (who, what, severity)

- **Who:** external attackers probing endpoints for missing authz/injection; malicious or compromised insiders/dependencies introducing a backdoor in a PR; and — increasingly — an *AI author* that introduces an insecure pattern with no malice and no threat model.
- **What:** account/data takeover via broken access control; RCE/data exfiltration via injection; credential theft via a leaked secret; tamper/repudiation via missing or injectable logs.
- **Severity:** **High to Critical.** The review is the control that stands between a plausible-looking diff and production. The classes it gates (A01 access control, A05 injection) are the highest-frequency, highest-impact categories in the OWASP Top 10:2025.

## Mitigations

### Primary Defenses

A threat-led, diff-focused review checklist. Run it on **every** PR; treat AI-authored PRs as guilty until proven safe.

- [ ] **Authorization first.** For every new/changed endpoint, route, action, or query: is there an *authorization* check (not just authentication), and does it scope to the *current* user/tenant? Can I request another user's object id (IDOR/BOLA)?
- [ ] **Trace taint to every sink.** For each SQL/shell/HTML/template/deserialization/path/redirect sink in the diff, is the input parameterized, escaped, or allow-listed at the boundary? Never trust client-side validation.
- [ ] **Input validation is server-side and applied.** A Zod/Pydantic schema exists *and is actually enforced* on the request; allow-list over deny-list; types/ranges/lengths bounded.
- [ ] **No secrets in the diff.** No hardcoded keys/tokens/fallbacks, no secret in a `NEXT_PUBLIC_*`/client-bundled env, no `.env` committed, no secret logged.
- [ ] **Crypto is correct.** Passwords use a memory-hard KDF (Argon2/bcrypt/scrypt) — never MD5/SHA1; secret comparison is constant-time; tokens use a CSPRNG; TLS verification is on; no hardcoded keys/IVs, no ECB.
- [ ] **Logging is safe and present.** Auth/access-control/validation failures are logged with context; user input in logs is sanitized (CWE-117); no secrets/PII in logs (CWE-532).
- [ ] **Non-functional requirements exist.** Rate limiting, idempotency, error handling, and CORS are correct for new endpoints (the investing POST endpoints currently have *no* rate limiting — flag that class).
- [ ] **Dependencies are real and safe.** Every added/bumped package exists, is correctly spelled, is reputable, and is not flagged by SCA. (~1 in 5 AI code samples references a non-existent package, per the USENIX Security 2025 study — verify on the registry.)
- [ ] **Blast radius understood.** For changes to shared/auth/middleware code, I have checked the *call sites the diff does not show*.
- [ ] **Tooling is green and gating.** SAST (Semgrep/CodeQL/Bandit), SCA, and secret scanning ran on this PR and pass — but a green scan does **not** substitute for the authz/logic review above.

### Secure Code Patterns

**Authorization — the bug a diff hides (TypeScript / Hono on the investing API).**

```typescript
// BAD: authenticated but NOT authorized. Any valid caller reads any pick by id.
app.get("/api/picks/:id", bearerAuth, async (c) => {
  const id = c.req.param("id");
  // service_role bypasses RLS — there is NO backstop. This is full data exposure.
  const { data } = await supabaseAdmin.from("picks").select("*").eq("id", id).single();
  return c.json(data);
});
```

```typescript
// GOOD: authorize the object to the caller. Scope every query; let the gate (is_public
// / ownership via scan_runs) decide, and do not use service_role for user-facing reads.
app.get("/api/picks/:id", bearerAuth, async (c) => {
  const id = c.req.param("id");
  const { data, error } = await supabaseAdmin
    .from("picks")
    .select("*, scan_runs!inner(is_public)")
    .eq("id", id)
    .eq("scan_runs.is_public", true) // explicit access gate, not "trust the id"
    .single();
  if (error || !data) return c.json({ error: "not found" }, 404);
  return c.json(data);
});
```

**Injection sink — parameterize (Python).**

```python
# BAD: string-built SQL. Classic CWE-89 sink a reviewer must catch in the diff.
def get_picks(ticker: str):
    cur.execute(f"SELECT * FROM picks WHERE ticker = '{ticker}'")  # injection
    return cur.fetchall()
```

```python
# GOOD: parameterized query; the driver separates code from data.
def get_picks(ticker: str):
    cur.execute("SELECT * FROM picks WHERE ticker = %s", (ticker,))
    return cur.fetchall()
```

**Secret comparison & crypto — what a review must reject (Python).**

```python
# BAD: timing-leaking comparison + fast hash for a password. Two separate flaws.
if user_token == EXPECTED_TOKEN:            # CWE-208 timing side channel
    ...
hashed = hashlib.md5(password.encode()).hexdigest()  # CWE-916 broken hash
```

```python
# GOOD: constant-time compare; memory-hard KDF for passwords.
import hmac
from argon2 import PasswordHasher

if hmac.compare_digest(user_token, EXPECTED_TOKEN):
    ...
hashed = PasswordHasher().hash(password)  # Argon2id
```

**Safe logging — review for both injection and leakage (Python).**

```python
# BAD: logs a secret (CWE-532) and reflects raw user input (CWE-117 log injection).
logger.info(f"auth for {username} with key {api_key} -> {request_body}")
```

```python
# GOOD: structured fields, no secrets, input is data not format string.
logger.info("auth_attempt", extra={"user": username, "outcome": "denied"})
# secret never logged; username carried as a structured field, not interpolated.
```

### Defense in Depth

- **Layer the review with automation.** Let SAST find the mechanical patterns so humans can spend attention on authz and logic. Semgrep/CodeQL on every PR; Bandit for Python; SCA (Snyk/Dependabot/pip-audit/npm audit) on every manifest change; secret scanning (TruffleHog/Gitleaks/GitHub Secret Protection push protection) so a leaked key is blocked *at push*.
- **Backstop authz at the data layer.** For Supabase, RLS is the defense even if a review misses an app-layer check — *provided* the code does not use `service_role`. Reviewers should specifically flag every new `service_role` read path as "RLS is off here, the app check is the only control."
- **Require two pairs of eyes on high-privilege code.** Auth, crypto, RLS migrations, and `service_role` code paths get a security-aware reviewer, not just any approver.
- **Make the gate enforcing, not advisory.** Branch protection requires passing SAST/SCA/secret scans and an approving review. A red scan blocks merge; a missing review blocks merge.

### Detection & Monitoring

- **Pre-merge:** SAST/SCA/secret-scan status checks on the PR; CodeQL/Semgrep findings annotated inline on the diff; Dependabot PRs for vulnerable deps.
- **Process metrics:** review coverage (% of PRs reviewed), time-to-review, and findings-per-review trend — a sudden drop in findings on AI-heavy PRs is a signal reviews are rubber-stamping.
- **Post-merge backstop:** runtime logging of auth/access-control failures (OWASP A09 Security Logging and Alerting Failures, 2025) so an authz bug that slipped review is *detectable* in production, plus alerting on anomalous access to high-privilege endpoints.

## How to Apply

### Decision Checklist

- **Is this a diff or a full audit?** For PRs, anchor on *what changed and what it touches*; for new components or a security-sensitive feature, do a deeper trust-boundary pass.
- **Where are the trust boundaries in this change?** Every input crossing one (HTTP request, DB row, env, third-party response, file) is a place to ask "is this validated/authorized?"
- **What is the single most damaging thing this code enables?** Review toward that, not line-by-line.
- **Was this PR AI-authored?** If yes: assume non-functional/security requirements were *not* specified, verify every dependency exists, and read the code as untrusted output (CWE-1426), not as a colleague's reasoned work.
- **Does the change touch auth, crypto, RLS, `service_role`, or a sink?** If yes, require a security-aware reviewer and do not merge on a single quick approval.
- **Did the scanners run and pass — and do I still owe a human authz/logic pass?** A green Semgrep/CodeQL run is necessary, not sufficient.

### Common Mistakes

1. **Reviewing the diff but not its blast radius.** A three-line change to a shared auth helper or middleware looks trivial in isolation and de-secures every call site you never saw.
2. **Confusing authentication with authorization.** "There's a bearer check" is not "the caller is allowed to touch *this* object." IDOR/BOLA lives in exactly this gap.
3. **Trusting a green SAST run as "secure."** Scanners do not find broken access control or business-logic flaws — the highest-impact classes. Automation augments the human; it does not replace the authz review.
4. **Rubber-stamping AI-generated PRs because they read fluently.** Fluency is decoupled from correctness; ~45% of AI-generated code carries a flaw (Veracode 2025). The reviewer is the only one holding the threat model.
5. **Approving without checking new dependencies.** ~1 in 5 AI code samples references a non-existent package (USENIX Security 2025); a typo-real package is a slopsquatting on-ramp. Verify existence and reputation on the registry.
6. **Letting "it's internal/`service_role` code" reduce scrutiny.** The most privileged code (RLS-bypassing writes) needs the *most* review, not the least.
7. **Skipping the logging review.** Missing security logs (CWE-778), leaked secrets in logs (CWE-532), and log injection (CWE-117) are invisible until an incident — and then you have no trail.

### Integration with Other Topics

- **53-sast-dast-tools** — the Semgrep/CodeQL/Bandit/SCA/secret-scanning pipeline that handles the mechanical findings so the human review can focus on logic.
- **52-securing-vibecoded-checklist** and **47-vibecoded-risk-overview** — the AI-PR review discipline and the looks-done-but-isn't trap.
- **49-slopsquatting-hallucinated-deps** / **40-dependency-supply-chain** — verifying that dependencies in a diff are real, pinned, and reputable.
- **39-secrets-management** — the secret-in-diff checks (the `FRED_API_KEY` hardcoded-fallback anti-pattern).
- **16-nextjs-middleware-authz**, **34-owasp-api-top-10** (BOLA/object-level authz), and **28-supabase-rls** — the authorization controls a review most often finds missing, and the RLS backstop for app-layer misses.
- **07-injection-sql-nosql** and **11-security-headers-csp** — the injection sinks and output-handling controls to taint-trace in a diff.
- **55 / 56 (testing-monitoring-response)** — runtime logging/monitoring (OWASP A09) and incident response (NIST SP 800-61 Rev. 3) that catch and contain what review misses.

## Resources

### Essential Reading

- **OWASP Code Review Guide** — the canonical secure-review methodology: https://owasp.org/www-project-code-review-guide/
- **OWASP Top 10:2025** — the categories a review most often gates (A01 access control, A05 injection): https://owasp.org/Top10/2025/
- **CWE-285 / CWE-862 / CWE-639** (authorization) and **CWE-89 / CWE-79 / CWE-78** (injection) on MITRE: https://cwe.mitre.org/
- **OWASP API Security Top 10 (2023)** — BOLA (#1) and the object-level-authz lens for reviewing endpoints: https://owasp.org/API-Security/editions/2023/en/0x11-t10/

### Online Resources

- **GitHub Code Scanning / CodeQL** — semantic taint analysis annotated on the PR diff: https://codeql.github.com/
- **Semgrep** — fast multi-language SAST and custom YAML rules for PR review: https://semgrep.dev/
- **Bandit** (Python AST linter) — https://github.com/PyCQA/bandit
- **NVD — CVE-2021-44228 (Log4Shell)** — the "untrusted data into a dependency sink" lesson: https://nvd.nist.gov/vuln/detail/CVE-2021-44228

### Practice Exercises

1. **Hunt the IDOR.** Take a real PR adding a `GET /resource/:id` endpoint and prove (or disprove) you can request another user's id. Then add the ownership/tenant scope and a test that fails on the original.
2. **Taint-trace a diff.** Given a PR with three new sinks, map each input from its trust boundary to the sink and classify it as safe (parameterized/escaped/allow-listed) or vulnerable. Fix the vulnerable ones.
3. **Review an AI PR adversarially.** Have a coding model generate a backend endpoint, then enumerate every missing non-functional/security requirement (authz, validation, rate limit, logging) and every dependency that does not exist on the registry.
4. **Write a Semgrep rule from a finding.** After catching a pattern by hand (e.g., string-built SQL, `verify=False`, `service_role` in a user-facing read), encode it as a Semgrep rule so the next reviewer gets it automatically.
5. **Audit the logging.** Review a PR's log lines for secrets/PII (CWE-532) and unsanitized user input (CWE-117); rewrite them as structured, sanitized logs and confirm auth-failure events are actually recorded.
