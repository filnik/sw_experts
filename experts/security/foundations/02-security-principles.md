# Core Security Principles

> **Category**: foundations · **Stack**: Cross · **OWASP/CWE**: OWASP A01:2021 Broken Access Control, A04:2021 Insecure Design, A05:2021 Security Misconfiguration · CWE-657 (Violation of Secure Design Principles), CWE-272 (Least Privilege Violation), CWE-862 (Missing Authorization), CWE-636 (Not Failing Securely) · **Severity**: High · **Investing-relevance**: These principles decide whether a leaked Supabase anon key, a missing RLS policy, or an unrated Worker endpoint becomes a full breach or a contained shrug.

## Profile

### What It Is

Core security principles are the small set of design rules — most of them codified by Saltzer & Schroeder in 1975 and still load-bearing today — that make a system *structurally* hard to break, independent of any specific vulnerability. You don't apply them to patch a bug; you apply them so that the next bug has nowhere to go.

The canonical set:

- **CIA triad** — the three properties every control ultimately protects: **Confidentiality** (only authorized parties read data), **Integrity** (data and code aren't altered without authorization), **Availability** (the system stays usable). Every threat maps to violating one of these. (Some add *Authenticity* and *Non-repudiation* as the "AAA/parkerian" extension — useful, not essential.)
- **Least privilege** — every component, credential, and human gets the minimum access needed, for the minimum time. A Worker that only reads should not hold a write key.
- **Defense in depth** — independent, layered controls so that one failure isn't fatal. Auth at the edge *and* RLS in the database *and* input validation in between.
- **Fail-secure / fail-closed** — when a control errors or is uncertain, it denies. An auth check that throws must result in 401/403, never in "allow."
- **Secure-by-default** — the out-of-the-box configuration is the safe one. New tables deny all; new endpoints require auth; CORS starts as an empty allow-list.
- **Complete mediation** — *every* access to *every* object is checked *every* time, with no cached "I already checked this." No trusting a client-side flag, no skipping the check on a "fast path."
- **Separation of duties** — no single actor (or single credential) can complete a sensitive action end-to-end alone. Deploy keys ≠ data-export keys.
- **Economy of mechanism** — keep the security-relevant design as small and simple as possible. Complexity is where bypasses hide.
- **Psychological acceptability** — security that's too painful gets routed around. If MFA is unusable, people disable it; if a secret is annoying to rotate, it never rotates.
- **Zero trust** (modern synthesis) — "never trust, always verify." No implicit trust from network location. Every request is authenticated, authorized, and continuously evaluated, whether it comes from the public internet or your own VPC. (NIST SP 800-207 is the reference architecture.)

### Why It Matters (impact / blast radius)

Principles are blast-radius controls. A specific CVE harms *one* path; a violated principle multiplies the damage of *every* path.

Concrete example from a typical SaaS-with-BaaS stack: a backend that uses the Supabase `service_role` key for all writes is violating least privilege (the key bypasses Row Level Security entirely). If that key leaks — committed to git, logged, embedded client-side — the attacker gets full read/write on the whole database. With least privilege and complete mediation (RLS enforced even for the backend's logical scope), the same leak is far more contained.

OWASP's 2021 list put **A04 Insecure Design** on the chart precisely because most breaches are not exotic zero-days; they are missing or wrong applications of these principles. **A01 Broken Access Control** — the #1 risk in both the 2021 and 2025 editions — is overwhelmingly a complete-mediation and least-privilege failure.

### Where It Appears (affected stacks/components)

- **Edge / frontend (Next.js on Cloudflare Pages)**: secure-by-default for routes (deny-by-default middleware), psychological acceptability of the auth flow, fail-closed session refresh.
- **API (Cloudflare Workers + Hono)**: complete mediation on every endpoint, least privilege per token (`FULLSCAN_SECRET` vs `GEOMONITOR_TOKEN`), fail-secure bearer comparison.
- **Database (Supabase Postgres + RLS)**: secure-by-default (RLS on, deny-all baseline), least privilege (anon vs authenticated vs service_role), separation of duties (who can write migrations vs who can read data).
- **Secrets / CI**: least privilege scopes on CI tokens, separation of duties between deploy and data access.
- **Python CLI / local daemons**: least privilege on API keys, secure-by-default config (no hardcoded fallbacks), confidentiality of `portfolio_state.json`.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10:2021** — A01 Broken Access Control, A04 Insecure Design, A05 Security Misconfiguration. (Note: this file targets the **2021** edition as the primary baseline; the **2025** edition is now published, where Broken Access Control remains A01 and SSRF is folded into it. State your edition when you cite Top 10.)
- **CWE-657** Violation of Secure Design Principles; **CWE-272** Least Privilege Violation; **CWE-862** Missing Authorization; **CWE-636** Not Failing Securely; **CWE-602** Client-Side Enforcement of Server-Side Security.
- **Saltzer & Schroeder (1975)**, *The Protection of Information in Computer Systems* — origin of eight of these principles.
- **NIST SP 800-207** — Zero Trust Architecture.

## Attack Surface & Techniques

### Attack Vectors

Each principle has a characteristic class of attack that targets its *absence*:

- **Against complete mediation**: forced browsing / IDOR — request `/api/picks/123` directly, skipping the UI that would have hidden it. Replay a token on an endpoint that "trusts" an upstream check.
- **Against least privilege**: credential theft that yields far more than the credential's job required — a leaked read token that turns out to also write, or a `service_role` key that bypasses RLS.
- **Against fail-secure**: error-state bypass — send malformed input that makes the auth middleware throw, hoping the framework defaults to "continue" rather than "deny."
- **Against secure-by-default**: misconfiguration hunting — default credentials, debug endpoints left on, a newly created table with RLS disabled, `cors: *`.
- **Against separation of duties**: privilege chaining — compromise one role and use it to grant yourself a second.
- **Against economy of mechanism**: bypasses in over-complex custom auth (hand-rolled JWT parsing, bespoke crypto) that a simple, audited library would have prevented.
- **Against zero trust**: lateral movement — breach one internal service, then ride implicit network trust to everything else.

### Real-World Examples / CVEs

- **Log4Shell — CVE-2021-44228** (CVSS 10.0, CWE-502 Deserialization of Untrusted Data / CWE-917 Expression Language Injection). Affected Log4j2 **2.0-beta9 through 2.14.1**; first fix **2.15.0** (incomplete), full mitigation in **2.16.0** (and **2.12.2** for Java 7), with **2.17.0** addressing the follow-up CVE-2021-45105 and **2.17.1** recommended. *Principles lens*: a logging library performing JNDI lookups on attacker-controlled strings is a violation of **economy of mechanism** (a logger should not be a code-execution engine) and **secure-by-default** (the dangerous lookup behavior was on by default). Defense in depth — egress filtering on outbound connections — turned RCE into a blocked DNS request for many.
- **Broken Access Control class (OWASP A01)**: the recurring real-world pattern where an authenticated user changes an `id` in a request and reads another user's data. This is a textbook **complete mediation** failure: the object access wasn't re-authorized server-side.

> I cite only CVE-2021-44228 with versions because I can confirm it. For the access-control failures, I describe the *class* (IDOR / missing authorization) rather than invent a CVE id — these are usually app-specific, not catalogued CVEs.

### Threat Model (who, what, severity)

- **Who**: external unauthenticated attackers (probing for misconfig, default creds, forced browsing); authenticated but malicious users (privilege escalation, IDOR); compromised dependencies / supply chain (Log4Shell-style); insiders with one legitimate credential.
- **What**: read/write of data they shouldn't touch (C, I), denial of service (A), full takeover via a single over-privileged credential.
- **Severity**: **High to Critical**. Principle violations are force multipliers — a single missing `WHERE auth.uid() = ...` or a single over-scoped key can convert a low-severity bug into a full-database compromise.

## Mitigations

### Primary Defenses

- [ ] **Deny by default, everywhere**: routes, RLS policies, CORS, firewall rules, and IAM all start as "deny" and you explicitly open what's needed.
- [ ] **One credential, one job (least privilege)**: separate tokens per endpoint/scope; reserve `service_role`/admin keys for narrowly-scoped server code only, never client-reachable.
- [ ] **Re-authorize every request server-side (complete mediation)**: never trust a client flag, a hidden UI element, or a "we already checked upstream." Check ownership on every object access.
- [ ] **Fail closed**: auth/authz errors and exceptions result in 401/403, never in fall-through. Add explicit tests that an *erroring* check denies.
- [ ] **Keep security mechanisms small and audited**: use vetted libraries for auth, crypto, and session handling; don't hand-roll.
- [ ] **Layer independent controls (defense in depth)**: edge auth + per-request authz + database RLS + input validation, each able to stand alone.
- [ ] **Separate duties**: distinct credentials/people for deploy vs. data access vs. secret rotation.
- [ ] **Make the secure path the easy path (psychological acceptability)**: SSO, passkeys, and scriptable rotation so nobody is tempted to bypass.
- [ ] **No implicit network trust (zero trust)**: authenticate and authorize internal calls too.

### Secure Code Patterns

**Complete mediation + fail-secure on a Worker endpoint (TypeScript / Hono).** The common bug is treating "no/garbage token" as something other than a hard deny, or comparing secrets non-constant-time.

```typescript
// BAD — fails open on error, leaks timing, trusts a client-provided role
app.post('/api/regenerate', async (c) => {
  try {
    const auth = c.req.header('authorization') ?? '';
    const token = auth.replace('Bearer ', '');
    if (token === c.env.FULLSCAN_SECRET) {        // BAD: non-constant-time ==
      return handle(c);
    }
  } catch {
    return handle(c);                              // BAD: error path falls OPEN
  }
  return c.json({ error: 'unauthorized' }, 401);
});
```

```typescript
// GOOD — fail closed, constant-time compare, least privilege per token
import { timingSafeEqual } from 'node:crypto'; // or Web Crypto subtle digest compare on Workers

function safeEqual(a: string, b: string): boolean {
  const ea = new TextEncoder().encode(a);
  const eb = new TextEncoder().encode(b);
  if (ea.length !== eb.length) return false;     // length differs -> deny
  return timingSafeEqual(ea, eb);
}

app.post('/api/regenerate', async (c) => {
  const auth = c.req.header('authorization') ?? '';
  const token = auth.startsWith('Bearer ') ? auth.slice(7) : '';
  // This endpoint accepts ONLY the regenerate secret — not a shared admin key.
  if (!token || !safeEqual(token, c.env.FULLSCAN_SECRET)) {
    return c.json({ error: 'unauthorized' }, 401); // default deny
  }
  return handle(c);
});
```

**Secure-by-default + least privilege at the data layer (Supabase RLS).** A new table is wide open until you turn RLS on; the secure default is deny-all, then grant the narrowest policy.

```sql
-- BAD — table created without RLS: anon key can read/write everything
create table picks (
  id uuid primary key default gen_random_uuid(),
  scan_run_id uuid references scan_runs(id),
  payload jsonb
);
-- (no RLS enabled -> implicitly allowed)
```

```sql
-- GOOD — secure by default: RLS on, deny-all baseline, least-privilege policy
create table picks (
  id uuid primary key default gen_random_uuid(),
  scan_run_id uuid references scan_runs(id),
  payload jsonb
);
alter table picks enable row level security;       -- deny-all until a policy opens

-- Complete mediation: every read is re-checked against the parent's visibility.
create policy "picks readable only via public scan_runs"
  on picks for select
  to anon, authenticated
  using (
    exists (
      select 1 from scan_runs s
      where s.id = picks.scan_run_id
        and s.is_public = true
    )
  );
-- No insert/update/delete policy for anon/authenticated => writes denied by default.
-- Server writes go through service_role in a narrowly-scoped Worker only.
```

**Least privilege + secure-by-default config (Python).** Hardcoded fallback secrets are a least-privilege and secure-by-default violation: the app "works" insecurely instead of failing loudly.

```python
# BAD — hardcoded fallback: ships a real key, never fails when env is missing
import os
FRED_API_KEY = os.environ.get("FRED_API_KEY", "a1b2c3realkeyleakedintosource")  # BAD
```

```python
# GOOD — fail closed at startup; secret only ever comes from the environment
import os

def require_secret(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing required secret: {name}")  # fail secure
    return value

FRED_API_KEY = require_secret("FRED_API_KEY")
```

### Defense in Depth

Map the layers so each one *alone* would have stopped the attack:

1. **Edge**: deny-by-default middleware; only authenticated, allow-listed origins reach the app.
2. **Application / API**: per-request authorization on every object; per-endpoint tokens (separation of duties).
3. **Database**: RLS as the last line — even if the app layer is wrong, the row is still gated. This is the single highest-leverage control in a BaaS stack.
4. **Network / egress**: outbound allow-listing (the layer that neutered Log4Shell for prepared teams).
5. **Operational**: short-lived credentials, automatic rotation, secrets out of source control.

The test of real defense in depth: *remove any one layer in your head — are you still safe?* If removing the UI's "hide the button" leaves you exposed, that was never a layer.

### Detection & Monitoring

- **Log every authorization decision** — especially denials — with actor, object, and outcome (OWASP A09:2021 Security Logging and Monitoring Failures). A spike in 403s is a forced-browsing probe.
- **Alert on use of high-privilege credentials** (`service_role`, deploy keys) from unexpected sources or at unusual rates.
- **Detect fail-open regressions** with a test suite that asserts errors and missing tokens produce denials.
- **Monitor for config drift**: a CI check that fails the build if a new table lacks `enable row level security`, or an endpoint lacks an auth guard.
- **Egress monitoring**: unexpected outbound connections (the Log4Shell signal) flagged and ideally blocked.

## How to Apply

### Decision Checklist

When reviewing any feature or PR, ask:

1. **Default state** — if I do nothing, is this denied? (If "allowed," fix the default.)
2. **Mediation** — is *every* access to this object re-checked server-side, every time? Where's the check?
3. **Privilege** — does this credential/component have more access than this task needs? Can I split or scope it down?
4. **Failure mode** — if this check throws or times out, what happens? (Must be deny.)
5. **Layers** — if this one control is wrong, what's the next line? (Name it. If there's none, add one.)
6. **Duties** — can a single compromised credential do end-to-end damage? Split it.
7. **Simplicity** — is the security logic small enough to fully reason about? Am I hand-rolling something a library does better?
8. **Acceptability** — will real users/operators actually follow this, or route around it?
9. **Trust** — am I trusting this request *because of where it came from*? Remove that assumption.

### Common Mistakes

1. **Client-side enforcement only** (CWE-602): hiding a button or filtering in the browser while the API endpoint remains unguarded — the #1 cause of IDOR.
2. **One god credential**: using `service_role`/admin keys for everything "to keep it simple," so any leak is total.
3. **Fail-open error handling**: a `try/catch` around auth that, on error, continues instead of denying.
4. **Allow-by-default config**: tables without RLS, `cors: *`, debug/admin endpoints shipped enabled.
5. **Trusting upstream**: "the gateway already checked auth," so the service skips it — until someone calls the service directly.
6. **Hand-rolled crypto/auth**: custom JWT parsing or session logic instead of an audited library (violates economy of mechanism).
7. **Hardcoded fallback secrets**: `get("KEY", "default-real-key")` that silently runs insecurely instead of failing.
8. **Mistaking obfuscation for a layer**: counting "the URL is hard to guess" as access control.
9. **Security so painful it gets disabled**: ignoring psychological acceptability, then wondering why MFA adoption is 12%.

### Integration with Other Topics

- **01-threat-modeling** — STRIDE categories map directly onto CIA + the authz/authn principles; threat model first, then apply principles to the gaps.
- **06-authorization-access-control** — least privilege and separation of duties operationalized as access models.
- **11-security-headers-csp** — secure-by-default at the HTTP layer.
- **16-nextjs-middleware-authz** — complete mediation and fail-closed for App Router routes.
- **28-supabase-rls** — secure-by-default and least privilege at the database; the canonical "last line" layer.
- **39-secrets-management** — least privilege and separation of duties for credentials; the antidote to hardcoded fallbacks.
- **43-cloudflare-workers-pages-security** — zero trust applied to Cloudflare edge/Workers.
- **52-securing-vibecoded-checklist** — these principles are the rubric AI-generated code most often fails.

## Resources

### Essential Reading

- Saltzer & Schroeder, *The Protection of Information in Computer Systems* (1975) — the original eight principles; still the best 30 minutes you'll spend.
- OWASP Top 10:2021 — A01 Broken Access Control, A04 Insecure Design, A05 Security Misconfiguration (and the 2025 edition for the current view).
- NIST SP 800-207, *Zero Trust Architecture*.
- OWASP Application Security Verification Standard (ASVS) v5.0.0 (May 2025) — the requirements that make these principles testable.

### Online Resources

- OWASP Top 10 2021: https://owasp.org/Top10/2021/
- OWASP Top 10 2025: https://owasp.org/Top10/2025/0x00_2025-Introduction/
- OWASP ASVS: https://owasp.org/www-project-application-security-verification-standard/
- CWE-657 (Violation of Secure Design Principles): https://cwe.mitre.org/data/definitions/657.html
- NIST SP 800-207: https://csrc.nist.gov/pubs/sp/800/207/final
- CVE-2021-44228 (Log4Shell): https://nvd.nist.gov/vuln/detail/cve-2021-44228

### Practice Exercises

1. **Default-deny audit**: take any table in your Supabase project; confirm RLS is enabled and the deny-all baseline holds before any policy. Add a CI check that fails the build for any new table without RLS.
2. **Fail-closed test**: write a test that forces your auth middleware to throw (malformed header, null env secret) and assert the response is 401/403, not a 200.
3. **Privilege diff**: list every credential in your stack and the *minimum* operations each task needs; flag every credential that grants more (start with the `service_role` key).
4. **Layer removal drill**: pick one feature, mentally delete each security control in turn, and identify which removals leave you exposed — that's your defense-in-depth gap.
5. **IDOR hunt**: enumerate object ids on one of your own endpoints with a low-privilege token; if you can read another tenant's data, you have a complete-mediation failure to fix.
