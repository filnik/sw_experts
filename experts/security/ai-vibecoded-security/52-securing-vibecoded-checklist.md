# Securing Vibecoded Apps — Audit & Hardening Playbook

> **Category**: ai-vibecoded-security · **Stack**: AI/LLM · **OWASP/CWE**: OWASP LLM03:2025 (Supply Chain), LLM05:2025 (Improper Output Handling), CWE-798 (Hardcoded Credentials), CWE-862 (Missing Authorization), CWE-79 (XSS), CWE-89 (SQLi), CWE-117 (Log Injection) · **Severity**: High · **Investing-relevance**: The investing app is AI-assisted across Next.js/Hono/Python — this is its end-to-end pre-prod audit gate.

## Profile

### What It Is

A prioritized, repeatable audit-and-hardening playbook for applications written largely (or entirely) by an AI coding assistant — "vibecoding". The premise: AI generates plausible, working code that *looks* correct but systematically under-implements security controls. Veracode's 2025 GenAI Code Security Report found ~45% of AI-generated samples across 100+ models and 80+ tasks introduced a security flaw, with newer/larger models *not* improving. XSS-class tasks failed ~86% of the time and log-injection ~88%. The model optimizes for "passes the happy path", not "is safe against an adversary".

This playbook is not a new vulnerability class — it is a *checklist discipline* that forces a human to verify the controls AI tends to skip: secrets handling, authorization, input validation, dependency provenance, row-level security, security headers, rate limiting, error/log hygiene, then a SAST pass over the generated code.

### Why It Matters (impact / blast radius)

Vibecoded apps fail in clustered, predictable ways, so the blast radius is broad and correlated:

- **Secrets get committed or hardcoded** because the assistant inlines a key to "make it work" (CWE-798). One leaked `service_role` key or broker API key = full data exfiltration or unauthorized trades.
- **Authorization is assumed, not enforced.** AI writes the endpoint, wires the query, and forgets the ownership check (CWE-862 / IDOR). Every authenticated user can read every row.
- **Dependencies are hallucinated** (LLM03:2025). The USENIX Security 2025 study "We Have a Package for You!" found 19.7% of LLM-recommended packages did not exist (205,474 unique hallucinated names); 43% of hallucinated names recurred on every re-run — making "slopsquatting" (term coined by Seth Larson, 2025) a viable supply-chain attack.
- **Output handling is missing** (LLM05:2025): unescaped LLM/user output flows into HTML, SQL, shell, or logs.

For an investing app this is direct financial-loss territory: portfolio data disclosure, forged scan results, or unauthorized regeneration/trade triggers.

### Where It Appears (affected stacks/components)

- **Frontend (Next.js 15 / Cloudflare Pages)**: missing CSP, `dangerouslySetInnerHTML`, public env leakage, unguarded server actions.
- **Backend (Cloudflare Workers + Hono)**: missing authz on POST endpoints, no rate limiting, `service_role` writes that bypass RLS, verbose error bodies.
- **Database (Supabase Postgres)**: tables created without RLS, or with `USING (true)` policies.
- **Python CLI**: `.env` secrets, hardcoded API-key fallbacks, unencrypted local state files.
- **Any RAG/agent layer**: prompt injection, excessive agency, embedding leakage.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10 for LLM Applications 2025**: LLM01 Prompt Injection, LLM03 Supply Chain, LLM05 Improper Output Handling, LLM06 Excessive Agency, LLM10 Unbounded Consumption.
- **OWASP Top 10 (web)**: A01 Broken Access Control, A05 Security Misconfiguration, A03 Injection.
- **CWE**: CWE-798, CWE-862, CWE-79, CWE-89, CWE-77, CWE-117, CWE-209 (information exposure via error message).
- **CVEs (AI tooling)**: CVE-2025-53773, CVE-2025-32711 (see below).

## Attack Surface & Techniques

### Attack Vectors

1. **Secret exposure** — keys hardcoded in source, baked into `NEXT_PUBLIC_*` bundles, or committed in `.env` / state files.
2. **Broken object/function-level authorization** — endpoints that trust `userId` from the request body, or queries with no ownership predicate.
3. **Injection via missing output handling** — XSS, SQLi, command injection, log injection where AI concatenated untrusted input.
4. **Hallucinated-dependency hijack (slopsquatting)** — attacker pre-registers a name an LLM frequently invents; victim's vibecoded `npm install` / `pip install` pulls malware.
5. **Unbounded consumption** — no rate limiting on expensive endpoints (LLM calls, scans, regeneration) → cost-amplification DoS.
6. **Verbose errors / logs** — stack traces and secrets returned to clients or written to logs that downstream systems trust.
7. **Prompt injection** (if the app uses an LLM at runtime) — untrusted content steers tool use or exfiltrates data.

### Real-World Examples / CVEs

- **CVE-2025-53773** (GitHub Copilot / Visual Studio) — command injection (CWE-77) enabling local code execution via *prompt injection* that writes `.vscode/settings.json` to enable auto-approve ("YOLO mode"). CVSS 3.1 **7.8 HIGH**. Affected Visual Studio 2022 `17.14.0` to `<17.14.12`; **fixed in 17.14.12** (Aug 2025 Patch Tuesday). Demonstrates that the AI tool *itself* is attackable.
- **CVE-2025-32711 "EchoLeak"** (Microsoft 365 Copilot) — zero-click *indirect* prompt injection via a crafted email → automatic data exfiltration. CVSS **9.3 CRITICAL**. Fixed server-side by Microsoft (no client patch required); per Microsoft, no evidence of in-the-wild exploitation.
- **Slopsquatting PoC** — researcher Bar Lanyado published an empty `huggingface-cli` package matching a name LLMs hallucinated; per secondary reporting it drew **30,000+ authentic downloads** in three months (Wikipedia cites "over 35,000"), and Alibaba even copy-pasted the hallucinated install command into a public repo README.
- **Veracode 2025**: ~45% of AI-generated code introduced a flaw; XSS failed ~86%, log injection ~88%, Java worst (~70%+).

### Threat Model (who, what, severity)

- **Who**: opportunistic supply-chain actors (slopsquatters), any authenticated user probing IDOR, external scanners hitting unguarded endpoints, and — if an LLM is in the request path — anyone who can place content the model reads.
- **What they get**: secrets → full account/data compromise; IDOR → cross-tenant data; injection → code execution or stored XSS; no rate limit → cost DoS.
- **Severity**: **High** by default for any internet-exposed vibecoded service, escalating to **Critical** when financial data or trade actions are reachable.

## Mitigations

### Primary Defenses

Run this checklist before any vibecoded code ships. Order is by blast radius — do the top items first.

- [ ] **Secrets**: no key in source, no secret in `NEXT_PUBLIC_*`. Run `gitleaks detect` and `git log -p | grep`-style history scan. Rotate anything that ever touched git. Move local secrets to a manager; encrypt `portfolio_state.json` at rest.
- [ ] **Remove hardcoded fallbacks**: e.g. delete the `FRED_API_KEY` literal in `core/config.py`; fail closed if the env var is absent.
- [ ] **Authorization**: every endpoint and every query has an explicit identity check. Verify ownership on the server from the *session*, never from a client-supplied id.
- [ ] **RLS**: every Supabase table has RLS `ENABLED` and a real policy (no `USING (true)`). Audit every `service_role` write path — it bypasses RLS.
- [ ] **Input validation**: validate *all* external input with a schema (Zod / Pydantic) at the boundary; reject unknown fields.
- [ ] **Output handling**: escape/parameterize on every sink — HTML, SQL, shell, logs.
- [ ] **Dependencies**: every package in `package.json` / `requirements.txt` is real, popular, and intended. Pin with a lockfile; enable provenance/audit. Grep for AI-invented imports.
- [ ] **Security headers / CSP**: CSP, `X-Content-Type-Options`, `Referrer-Policy`, HSTS set on all responses.
- [ ] **Rate limiting**: on every state-changing and expensive endpoint (`/api/regenerate`, `/api/geomonitor/event`).
- [ ] **Error handling**: generic client errors, no stack traces or secrets in responses; full detail only in server logs.
- [ ] **Logging**: structured, no secrets/PII, sanitized to prevent log injection (CWE-117).
- [ ] **SAST**: a static-analysis pass (Semgrep + CodeQL) is green and wired into CI.

### Secure Code Patterns

**Authorization — trust the session, not the request body:**

```typescript
// BAD — AI trusts userId from the client (IDOR, CWE-862)
app.post('/api/portfolio', async (c) => {
  const { userId } = await c.req.json();
  const data = await db.from('user_profiles').select('*').eq('id', userId);
  return c.json(data); // any user can pass any id
});
```

```typescript
// GOOD — derive identity server-side from the verified session
app.post('/api/portfolio', requireAuth, async (c) => {
  const userId = c.get('userId'); // set by auth middleware from the JWT
  const { data, error } = await supabase
    .from('user_profiles')
    .select('*')
    .eq('id', userId)         // ownership enforced
    .single();
  if (error) return c.json({ error: 'Not found' }, 404);
  return c.json(data);
});
```

**Secrets — fail closed, never inline a fallback:**

```python
# BAD — hardcoded fallback ships a real key in source (CWE-798)
FRED_API_KEY = os.getenv("FRED_API_KEY", "a1b2c3realkeyleakedforever")
```

```python
# GOOD — required secret, fail loudly if missing
FRED_API_KEY = os.environ["FRED_API_KEY"]  # raises KeyError if unset
if not FRED_API_KEY:
    raise RuntimeError("FRED_API_KEY is required")
```

**Output handling — escape at the sink:**

```typescript
// BAD — LLM/user output injected as raw HTML (CWE-79, LLM05)
element.innerHTML = `<div>${aiSummary}</div>`;
```

```typescript
// GOOD — React escapes by default; never reach for dangerouslySetInnerHTML
return <div>{aiSummary}</div>;
// If HTML is genuinely required, sanitize first:
import DOMPurify from 'isomorphic-dompurify';
return <div dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(aiHtml) }} />;
```

**RLS — deny by default:**

```sql
-- BAD — table created by AI with no RLS, or an open policy
create policy "open" on public.picks for select using (true);
```

```sql
-- GOOD — RLS on, picks readable only through a public scan_run
alter table public.picks enable row level security;
create policy "picks_public_via_scan" on public.picks
  for select
  using (
    exists (
      select 1 from public.scan_runs s
      where s.id = picks.scan_run_id and s.is_public = true
    )
  );
```

**Input validation — schema at the boundary:**

```typescript
// GOOD — Zod-validate before any work (Hono endpoint)
import { z } from 'zod';
const Body = z.object({ ticker: z.string().regex(/^[A-Z.]{1,8}$/) }).strict();
const parsed = Body.safeParse(await c.req.json());
if (!parsed.success) return c.json({ error: 'Invalid input' }, 400);
```

### Defense in Depth

- **Least privilege for `service_role`**: confine it to a single, audited write module; never import it into edge/request-handling code that takes user input. Prefer the anon key + RLS everywhere else.
- **Timing-safe secret comparison** for bearer tokens (the investing API already does this in `src/services/auth.ts` — keep it).
- **CORS allow-list from env**, no wildcard with credentials.
- **Lockfile + provenance**: `npm ci` / `pip install --require-hashes`; enable Dependabot/Renovate and `npm audit signatures`.
- **Human approval for sensitive actions** if any agent/LLM can trigger trades, regeneration, or external posts (mitigates LLM06 Excessive Agency).
- **For runtime LLM features**: never let untrusted content influence tool/action decisions; separate the privileged path (tool access, no untrusted data) from the quarantined path (untrusted data, no tools) per Willison's dual-LLM pattern.

### Detection & Monitoring

- **Pre-commit**: `gitleaks` + `git-secrets` hook to block secrets at commit time.
- **CI SAST**: Semgrep (`p/owasp-top-ten`, `p/secrets`, `p/typescript`, `p/python`) and GitHub CodeQL on every PR; fail the build on High.
- **Dependency scanning**: `npm audit` / `pip-audit` + a slopsquat check (flag packages with low download counts or recent registration).
- **Runtime**: alert on 401/403 spikes (IDOR probing), per-IP request rate on `/api/regenerate`, and anomalous LLM token spend (LLM10 unbounded consumption).
- **Log hygiene checks**: assert no secret-shaped strings reach logs.

**Running SAST over AI code — step by step:**

1. `git checkout -b security-audit` on the vibecoded branch.
2. **Secrets first**: `gitleaks detect --source . --redact` and scan full history.
3. **Semgrep**: `semgrep --config=p/owasp-top-ten --config=p/secrets --config=p/javascript --config=p/python --error .`
4. **CodeQL**: run the JS/TS and Python query packs (`security-extended`) via the CodeQL CLI or the GitHub Action.
5. **Dependencies**: `npm audit --audit-level=moderate`, `pip-audit`; manually eyeball every dependency that the AI added — confirm each exists, is the intended package, and has real adoption.
6. **Triage**: fix High/Critical now; file the rest. Re-run until clean.
7. **Wire into CI** so the gate is permanent, then merge.

## How to Apply

### Decision Checklist

- Did a human verify *authorization* on every endpoint, or only that it "works"?
- Is every secret in a manager, never in source or `NEXT_PUBLIC_*`?
- Does every table have RLS with a real (non-`true`) policy?
- Is every external input schema-validated and every output escaped at its sink?
- Does every dependency actually exist and is it the one you meant?
- Are CSP + security headers present, and is every expensive endpoint rate-limited?
- Do errors leak nothing, and are logs free of secrets/PII?
- Is SAST green and in CI?

If any answer is "no" or "not sure", it is not ready to ship.

### Common Mistakes

1. **Trusting AI's confidence.** Fluent, well-commented code is not safe code — assume controls are missing until verified.
2. **Reviewing only the diff that was shown.** The assistant often edits config, lockfiles, or RLS off-screen. Audit the whole change.
3. **`installing` whatever the model suggested** without checking the package is real and popular (slopsquatting).
4. **Leaving authorization to "the framework".** Next.js/Hono will not add ownership checks for you.
5. **Putting a secret in `NEXT_PUBLIC_*`** because the AI needed it client-side — it is now public.
6. **Shipping `USING (true)` RLS policies** that the model scaffolded as a placeholder.
7. **Returning raw errors** so the AI's logs/responses help debugging — they also help attackers (CWE-209).
8. **No rate limit** on POST endpoints, exactly as the investing API ships today — fix before exposure.

### Integration with Other Topics

- **16-nextjs-middleware-authz** — enforce auth in `middleware.ts` and server actions.
- **11-security-headers-csp** — the CSP/header baseline this checklist requires.
- **28-supabase-rls** — deep dive on the RLS policies audited here.
- **39-secrets-management** / **40-dependency-supply-chain** — secrets storage and dependency provenance / slopsquat defense.
- **49-slopsquatting-hallucinated-deps** — deep dive on hallucinated dependencies and slopsquatting.
- **50-owasp-llm-top-10** — the OWASP LLM Top 10 2025 list this checklist maps to (LLM01/03/05/06/10).
- **51-prompt-injection-defense** — runtime prompt-injection controls (LLM01) for any in-request LLM path.
- **48-ai-codegen-vulnerabilities** — common vulnerability classes in AI-generated code, including output handling (LLM05).
- **36-jwt-security** / **37-api-keys-and-tokens** / **38-rate-limiting-and-dos** — bearer-token and rate-limit patterns for the Hono endpoints.
- **53-sast-dast-tools** — wiring Semgrep/CodeQL into the pipeline permanently.

## Resources

### Essential Reading

- OWASP Top 10 for LLM Applications 2025 (full PDF and per-item guidance).
- Veracode 2025 GenAI Code Security Report — the empirical case for this checklist.
- "We Have a Package for You!" (USENIX Security 2025) — package-hallucination measurement.
- Simon Willison, "The dual LLM pattern" and CaMeL write-up — prompt-injection defenses by design.

### Online Resources

- https://genai.owasp.org/llm-top-10/
- https://owasp.org/www-project-top-10-for-large-language-model-applications/assets/PDF/OWASP-Top-10-for-LLMs-v2025.pdf
- https://www.veracode.com/resources/analyst-reports/2025-genai-code-security-report/
- https://nvd.nist.gov/vuln/detail/CVE-2025-53773
- https://nvd.nist.gov/vuln/detail/CVE-2025-32711
- https://simonwillison.net/2025/Apr/11/camel/
- https://www.usenix.org/conference/usenixsecurity25

### Practice Exercises

1. **Audit the investing API**: enumerate every endpoint, confirm each has authz, and add rate limiting to `/api/regenerate` and `/api/geomonitor/event`. Verify the fix with a load test.
2. **Slopsquat hunt**: take a vibecoded `package.json`, script a check that flags any dependency with under N weekly downloads or registered in the last 90 days.
3. **RLS red-team**: with a second test user, try to read another user's `picks` / `user_profiles`. Tighten policies until it returns nothing.
4. **SAST gate**: add Semgrep + CodeQL + gitleaks to CI on a sample repo; introduce one XSS, one IDOR, and one hardcoded secret and confirm the build fails on each.
5. **Output-handling drill**: find every sink (HTML, SQL, shell, log) in a generated module and prove each is escaped/parameterized.
