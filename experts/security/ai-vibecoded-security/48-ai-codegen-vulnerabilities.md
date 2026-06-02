# Common Vulnerabilities in AI-Generated Code

> **Category**: ai-vibecoded-security · **Stack**: AI/LLM · **OWASP/CWE**: OWASP LLM05:2025 (Improper Output Handling), CWE-862 (Missing Authorization), CWE-798 (Hardcoded Credentials), CWE-89 (SQL Injection), CWE-502 (Insecure Deserialization), CWE-327 (Broken Crypto), CWE-942 (Permissive CORS), CWE-489 (Debug Features) · **Severity**: High · **Investing-relevance**: Most of `investing` was vibecoded; LLM defaults (service_role writes, no rate limiting, hardcoded FRED key) match these exact failure modes.

## Profile

### What It Is

LLM coding assistants (Copilot, Cursor, Claude Code, ChatGPT) produce *plausible* code, not *secure* code. They optimize for "looks right and runs," and they reproduce the most common patterns in their training data — which includes a vast amount of insecure tutorial code, Stack Overflow snippets, and abandoned repos. The result is a recurring catalog of vulnerability classes that show up again and again, regardless of the model.

This file is the catalog. For each class you get the BAD pattern an LLM will happily emit, the GOOD fix, and a one-line rule you can apply in review. The classes covered: missing authorization, hardcoded secrets, missing input validation, string-concatenated SQL, insecure deserialization, weak/outdated crypto, permissive CORS, debug mode left on, and copy-pasted vulnerable patterns (including hallucinated packages).

This is about the *code* an LLM writes for you. It is distinct from attacks *against* LLM apps (prompt injection, etc.) — see `47-llm-app-threats` and `49-prompt-injection-defenses`.

### Why It Matters (impact / blast radius)

The numbers are not marginal:

- **Veracode 2025 GenAI Code Security Report**: ~45% of AI-generated code across 100+ LLMs and 80+ tasks introduced a known security flaw. XSS-prone tasks failed ~86% of the time, log-injection ~88%. Java was worst (~70%+ failure). Critically, **newer and larger models did not improve security** — capability scaling does not fix this.
- Vibecoding accelerates *volume*. A single developer can ship in a day what used to take a week, and the vulnerable patterns scale with the line count. Authorization gaps and hardcoded secrets in particular are silent: the app works perfectly in the demo and leaks in production.

Blast radius depends on the class. A missing authz check on a financial endpoint is broken access control (full data exposure). A hardcoded service-role key in client-shipped code is total database compromise. SQL injection is RCE-adjacent. These are not theoretical — they are the most common findings in any pentest of a vibecoded app.

### Where It Appears (affected stacks/components)

- **API route handlers** (Next.js Route Handlers, Hono routes, FastAPI/Flask endpoints): missing authz, missing input validation, permissive CORS.
- **Data-access code**: string-concatenated SQL, ORM `raw()` calls, Supabase queries that bypass RLS via `service_role`.
- **Config & bootstrap**: hardcoded secrets, `debug=True`, `app.run(debug=True)`, verbose error pages, `NODE_ENV` never set to production.
- **Serialization boundaries**: `pickle.loads`, `yaml.load`, `JSON.parse` of untrusted data feeding `eval`-like sinks.
- **Crypto helpers**: MD5/SHA1 "password hashing," static IVs, `Math.random()` for tokens, ECB mode.
- **Dependency manifests**: hallucinated package names (slopsquatting), pinned-to-vulnerable versions.

### Key References (OWASP/CWE/CVE IDs)

- OWASP LLM05:2025 Improper Output Handling (treat LLM output, including code, as untrusted).
- CWE-862 Missing Authorization · CWE-285 Improper Authorization.
- CWE-798 Use of Hard-coded Credentials.
- CWE-20 Improper Input Validation · CWE-89 SQL Injection · CWE-79 XSS.
- CWE-502 Deserialization of Untrusted Data.
- CWE-327 Use of a Broken/Risky Cryptographic Algorithm · CWE-916 Weak Password Hash · CWE-338 Weak PRNG.
- CWE-942 Permissive Cross-domain Policy (CORS) · CWE-489 Active Debug Code.

## Attack Surface & Techniques

### Attack Vectors

1. **Broken access control** — the endpoint authenticates but never authorizes. Anyone with a session reads anyone's data (IDOR). LLMs add `getUser()` and stop there.
2. **Secret exfiltration** — hardcoded keys end up in the git history, the client bundle, or a public repo. Bots scrape GitHub for exactly this within minutes of a push.
3. **Injection** — string-built SQL, shell, or HTML. User input flows into an interpreter unescaped.
4. **Deserialization RCE** — `pickle`/`yaml.load` on attacker-controlled bytes yields arbitrary code execution.
5. **Crypto downgrade / forgery** — weak hashes are reversible via rainbow tables; predictable tokens are guessable; static IVs leak plaintext structure.
6. **Cross-origin theft** — `Access-Control-Allow-Origin: *` combined with `credentials: true` (or a reflected origin) lets any site read authenticated responses.
7. **Information disclosure** — debug stack traces, `/debug` consoles, and verbose errors hand attackers stack details, secrets, and SQL.
8. **Slopsquatting** — an attacker registers a package name the LLM hallucinates; your `npm install` pulls malware.

### Real-World Examples / CVEs

- **Veracode 2025 GenAI Code Security Report** quantified the problem: ~45% of generated code introduced flaws; XSS and log injection were the worst categories; model size did not help. (veracode.com/resources/analyst-reports/2025-genai-code-security-report)
- **Slopsquatting** — a USENIX Security 2025 paper ("We Have a Package for You!") analyzed ~576,000 samples from 16 LLMs: **19.7%** of recommended packages did not exist (205,474 unique hallucinated names); open-source models hallucinated ~21.7% vs ~5.2% for commercial. Re-running identical prompts, 43% of hallucinated names recurred on *every* run — i.e., reliably squattable. The term was coined by Seth Larson (2025); a PoC empty `huggingface-cli` package reportedly drew on the order of 15,000 downloads in months (figure from secondary reporting; treat as approximate).
- **CVE-2025-53773** (GitHub Copilot in Visual Studio) — prompt injection writing `.vscode/settings.json` ("YOLO mode") leads to command injection / local code execution (CWE-77). CVSS 3.1 7.8 HIGH. Affected Visual Studio 2022 17.14.0 → <17.14.12; fixed in 17.14.12 (Aug 2025). This is the tooling analogue of the same blind-trust-in-AI-output problem.

(Note: these illustrate the *class*. Do not cite CVE numbers you have not verified on NVD; for bespoke vibecoded apps, the vulnerabilities are usually un-CVE'd findings, not published advisories.)

### Threat Model (who, what, severity)

- **Who**: opportunistic bots (secret scrapers, mass IDOR scanners), squatters registering hallucinated package names, and targeted attackers probing a fintech-adjacent app.
- **What**: read/write of other users' data, full DB compromise via leaked `service_role`, RCE via deserialization or a malicious dependency, account takeover via weak token/hash crypto.
- **Severity**: High to Critical. A leaked service-role key or an authz gap on financial data is Critical; weak CORS or debug mode is typically High as an enabler.

## Mitigations

### Primary Defenses

- [ ] **Treat all LLM-written code as untrusted** (OWASP LLM05). Review it as you would a junior contractor's first PR — assume authz, validation, and crypto are wrong until proven.
- [ ] **Authorize every request**, not just authenticate. After identifying the user, check they own/may access the *specific* resource (`auth.uid() = row.user_id`).
- [ ] **No secrets in code, ever.** Env vars / secret stores only. Add a `git push` secret scanner (gitleaks/trufflehog) to CI and pre-commit.
- [ ] **Validate and parse all input** at the boundary with a schema (Zod / Pydantic). Reject unknown fields.
- [ ] **Parameterize all queries.** No string concatenation into SQL — use bound parameters or the query builder.
- [ ] **Never deserialize untrusted data** with `pickle` / `yaml.load` / Java native serialization. Use JSON with a schema.
- [ ] **Use vetted crypto**: argon2/bcrypt/scrypt for passwords, AES-GCM or libsodium for encryption, `crypto.randomBytes`/`secrets` for tokens. Never MD5/SHA1 for secrets.
- [ ] **Lock down CORS**: explicit origin allow-list, never `*` with credentials.
- [ ] **Disable debug in production**: no `debug=True`, no stack traces to clients, generic error responses.
- [ ] **Pin and verify dependencies**: lockfiles, verify the package exists and is the real one before adding (slopsquatting guard).

### Secure Code Patterns

**1. Missing authorization (the #1 LLM bug)**

```typescript
// BAD — Next.js Route Handler: authenticated but NOT authorized. Any logged-in
// user can read any scan_run by guessing the id (IDOR / CWE-862).
export async function GET(req: Request, { params }: { params: { id: string } }) {
  const supabase = createClient();
  const { data: { user } } = await supabase.auth.getUser();
  if (!user) return new Response("Unauthorized", { status: 401 });
  const { data } = await supabase.from("scan_runs").select("*").eq("id", params.id).single();
  return Response.json(data); // returns rows the user must not see
}
```

```typescript
// GOOD — authorize the specific resource. Rely on RLS (preferred) AND/OR an
// explicit ownership check. With RLS on scan_runs (is_public OR owner), the
// query itself enforces access; never use the service_role key on user routes.
export async function GET(req: Request, { params }: { params: { id: string } }) {
  const supabase = createClient(); // anon key + user session -> RLS applies
  const { data: { user } } = await supabase.auth.getUser();
  if (!user) return new Response("Unauthorized", { status: 401 });

  const { data, error } = await supabase
    .from("scan_runs")
    .select("*")
    .eq("id", params.id)
    .single(); // RLS returns null if the user may not see this row
  if (error || !data) return new Response("Not found", { status: 404 });
  return Response.json(data);
}
```

**2. Hardcoded secrets**

```python
# BAD — core/config.py: hardcoded fallback secret. Ends up in git history and
# any public mirror; rotates only by code change (CWE-798).
FRED_API_KEY = os.getenv("FRED_API_KEY", "abcd1234realkeyleakedhere")
```

```python
# GOOD — fail loudly if the secret is absent; never embed a real default.
def require_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing required secret: {name}")
    return value

FRED_API_KEY = require_env("FRED_API_KEY")
```

**3. Missing input validation**

```typescript
// BAD — Hono handler trusts the body shape. LLMs cast with `as` and move on.
app.post("/api/regenerate", async (c) => {
  const body = await c.req.json() as { scanId: string; depth: number };
  return c.json(await regenerate(body.scanId, body.depth)); // any junk passes
});
```

```typescript
// GOOD — parse with Zod at the boundary; reject unknown fields and bad types.
import { z } from "zod";
const RegenerateSchema = z.object({
  scanId: z.string().uuid(),
  depth: z.number().int().min(1).max(10),
}).strict();

app.post("/api/regenerate", async (c) => {
  const parsed = RegenerateSchema.safeParse(await c.req.json());
  if (!parsed.success) return c.json({ error: parsed.error.flatten() }, 400);
  return c.json(await regenerate(parsed.data.scanId, parsed.data.depth));
});
```

**4. String-concatenated SQL**

```python
# BAD — classic LLM SQL injection (CWE-89).
cur.execute(f"SELECT * FROM picks WHERE ticker = '{ticker}'")
```

```python
# GOOD — parameterized query; the driver escapes the value.
cur.execute("SELECT * FROM picks WHERE ticker = %s", (ticker,))
```

**5. Insecure deserialization**

```python
# BAD — pickle on untrusted bytes is arbitrary code execution (CWE-502).
state = pickle.loads(request_body)  # never on external input
```

```python
# GOOD — JSON + schema validation. For portfolio_state.json, parse, don't unpickle.
import json
from pydantic import BaseModel

class PortfolioState(BaseModel):
    cash: float
    positions: dict[str, float]

state = PortfolioState.model_validate_json(request_body)
```

**6. Weak / outdated crypto**

```typescript
// BAD — MD5 "password hashing" and a guessable token (CWE-916, CWE-338).
const hash = crypto.createHash("md5").update(password).digest("hex");
const token = Math.random().toString(36).slice(2);
```

```typescript
// GOOD — argon2 for passwords, CSPRNG for tokens.
import argon2 from "argon2";
import { randomBytes } from "crypto";

const hash = await argon2.hash(password); // argon2id, salted by default
const valid = await argon2.verify(hash, password);
const token = randomBytes(32).toString("base64url");
```

**7. Permissive CORS**

```typescript
// BAD — reflects any origin AND allows credentials: any site can read
// authenticated responses (CWE-942).
app.use("*", cors({ origin: (o) => o, credentials: true }));
```

```typescript
// GOOD — explicit allow-list from env; default-deny.
const ALLOWED = (process.env.CORS_ORIGINS ?? "").split(",").filter(Boolean);
app.use("*", cors({
  origin: (origin) => (ALLOWED.includes(origin) ? origin : null),
  credentials: true,
}));
```

**8. Debug mode left on**

```python
# BAD — debug server exposes the Werkzeug console (RCE) and stack traces.
app.run(host="0.0.0.0", debug=True)
```

```python
# GOOD — debug strictly off in production; generic error handler.
debug = os.environ.get("APP_ENV") == "development"
app.run(host="127.0.0.1", debug=debug)
```

**9. Slopsquatting (hallucinated dependency)**

```bash
# BAD — blindly installing a name the LLM produced.
npm install supabase-edge-helpers   # may not exist / may be a squatter's malware
```

```bash
# GOOD — verify before adding: does it exist, is it the real maintainer,
# downloads/age sane, and is it what the docs actually reference?
npm view supabase-edge-helpers       # confirm it exists + inspect maintainer
# Cross-check against the official package docs before adding to package.json.
```

### Defense in Depth

- **RLS as the backstop** (Supabase): even if app-layer authz is forgotten, row-level security on `scan_runs`, `picks`, `user_profiles` enforces ownership at the DB. Never paper over a missing policy with the `service_role` key on user-facing routes — reserve `service_role` for trusted server jobs only.
- **Security headers / CSP**: a strict CSP blunts the XSS that LLMs frequently introduce.
- **Least-privilege secrets**: scope API keys narrowly; rotate on schedule so a leak is time-bounded.
- **Rate limiting**: the `investing` POST endpoints have none — add it so an exploited validation/authz gap can't be hammered.
- **Static analysis in CI**: Semgrep/CodeQL rules for the classes above catch them before merge, regardless of who (or what) wrote the code.

### Detection & Monitoring

- **Secret scanning**: gitleaks/trufflehog in pre-commit and CI; GitHub push protection on.
- **SAST**: Semgrep ruleset (or CodeQL) gating PRs on injection, hardcoded secrets, weak crypto, permissive CORS.
- **Dependency audit**: `npm audit` / `pip-audit`, plus a check that every new dependency name resolves to a real, established package (slopsquatting guard).
- **Runtime**: alert on debug headers/stack traces in production responses; log authorization denials and watch for IDOR-style enumeration (one session hitting many sequential resource ids).

## How to Apply

### Decision Checklist

- Does every data-returning/mutating endpoint **authorize the specific resource**, not just authenticate?
- Are there **zero secrets** in the source tree (including fallbacks and tests)? Confirmed by a scanner?
- Is **all external input parsed by a schema** before use?
- Are **all queries parameterized**? No f-strings or template literals into SQL/shell?
- Is any **untrusted data deserialized** with pickle/yaml/native serialization? (Should be no.)
- Is crypto **vetted** (argon2/bcrypt, AES-GCM, CSPRNG)? No MD5/SHA1 for secrets?
- Is **CORS an explicit allow-list**, never `*` with credentials?
- Is **debug off** and are errors generic in production?
- Has every **new dependency been verified to exist** and be the genuine package?

### Common Mistakes

1. **Stopping at authentication.** "The user is logged in" is not "the user may see *this row*." This is the single most common vibecoded vulnerability.
2. **Using the `service_role` key to make a query "just work."** It bypasses RLS and turns a small bug into total data exposure. Keep it server-side and out of user-request paths.
3. **Accepting the LLM's `as Type` cast as validation.** A TypeScript cast checks nothing at runtime — you still need Zod/Pydantic.
4. **Leaving a hardcoded fallback secret** "for local dev." It leaks the moment the repo is shared or pushed.
5. **Trusting that a suggested package is real.** ~1 in 5 LLM-suggested packages don't exist; install one a squatter registered and you've run their code.
6. **Assuming a newer/bigger model is safer.** Veracode found it isn't. Review effort must not drop as model quality rises.
7. **Shipping the demo config.** `debug=True`, `0.0.0.0`, verbose errors, and `origin: *` are great for a localhost demo and disastrous in production.

### Integration with Other Topics

- `16-nextjs-middleware-authz` — enforcing authorization in middleware and Route Handlers (the authz fixes above).
- `11-security-headers-csp` — CSP/headers that mitigate the XSS LLMs frequently emit.
- `28-supabase-rls` — RLS as the authoritative backstop for the authz and `service_role` issues here.
- `39-secrets-management` and `41-dependency-supply-chain` — hardcoded-secret and slopsquatting controls in depth.
- `47-llm-app-threats` / `49-prompt-injection-defenses` — attacks *against* LLM apps (vs. this file's vulnerabilities *in generated code*).
- `52-securing-vibecoded-checklist` — the end-to-end review checklist that operationalizes this catalog.

## Resources

### Essential Reading

- OWASP Top 10 for LLM Applications 2025 — especially LLM05 Improper Output Handling.
- Veracode 2025 GenAI Code Security Report — the headline ~45% flaw rate and per-category breakdown.
- "We Have a Package for You!" (USENIX Security 2025) — the slopsquatting / package-hallucination study.
- OWASP Cheat Sheet Series — SQL Injection Prevention, Deserialization, Cryptographic Storage, CORS.

### Online Resources

- https://genai.owasp.org/llm-top-10/
- https://www.veracode.com/resources/analyst-reports/2025-genai-code-security-report/
- https://www.usenix.org/conference/usenixsecurity25 ("We Have a Package for You!")
- https://nvd.nist.gov/vuln/detail/CVE-2025-53773
- https://cheatsheetseries.owasp.org/

### Practice Exercises

1. Take a Route Handler an LLM wrote for you and identify whether it authorizes the *specific* resource. Add the ownership check (or confirm RLS enforces it) and write a test that proves user A cannot read user B's row.
2. Run gitleaks over your repo's full history. For any hit, rotate the secret and replace it with a `require_env`-style accessor; remove all hardcoded fallbacks.
3. Add Semgrep to CI with rules for string-concatenated SQL, MD5/SHA1, `pickle.loads`, and `origin: *`. Intentionally introduce each pattern and confirm CI blocks the PR.
4. Audit your dependency manifest: pick three packages and verify each exists, has an established maintainer and download history, and is referenced by official docs. Practice rejecting a plausible-but-nonexistent name an LLM suggests.
