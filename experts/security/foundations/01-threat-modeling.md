# Threat Modeling

> **Category**: foundations · **Stack**: Cross · **OWASP/CWE**: OWASP Insecure Design (A04:2021 / A06:2025), CWE-1053 (Missing Documentation for Design), CWE-657 (Violation of Secure Design Principles) · **Severity**: High · **Investing-relevance**: Decides which of your boundaries (edge UI, Workers API, Supabase RLS, local CLI secrets) actually need controls before you write a line of auth code.

## Profile

### What It Is
Threat modeling is the practice of reasoning, *before* and *during* implementation, about what can go wrong in a system: who would attack it, what they want, which entry points exist, and what damage they could do. It is a structured design-time activity — not a scan, not a pen test. You decompose the system, draw trust boundaries, enumerate threats against each component and data flow, and decide which threats to mitigate, accept, or transfer.

The classic four questions (Adam Shostack) frame every session:
1. **What are we building?** (model the system — usually a Data Flow Diagram)
2. **What can go wrong?** (enumerate threats — STRIDE, attack trees)
3. **What are we going to do about it?** (mitigations mapped to threats)
4. **Did we do a good job?** (validate the model and the fixes)

Common methodologies:
- **STRIDE** — a checklist-per-element technique that maps each threat to a violated security property.
- **DREAD** — a (now-deprecated) 5-factor risk-ranking scheme.
- **PASTA** — a 7-stage, risk- and business-centric process.
- **Attack trees** — goal-oriented decomposition of how an attacker reaches an objective.

### Why It Matters (impact / blast radius)
Threat modeling is the cheapest security control you have: a whiteboard finding costs minutes; the same flaw discovered in production after a breach costs incident response, customer trust, and possibly regulatory exposure. OWASP added **Insecure Design** (A04:2021, A06:2025) specifically because a large class of breaches stem from missing or wrong design decisions that no amount of clean code or patching can fix — you cannot "implement your way out" of a missing trust boundary.

For an investing app the blast radius is concrete:
- A missing boundary around the **Workers service_role key** means any code path that touches it can bypass all Supabase RLS — full read/write of every user's data.
- An un-modeled **CLI host** holding `portfolio_state.json` and broker (Alpaca) credentials in plaintext means a single laptop compromise = real-money trade capability.
- Un-modeled **public-read tables** (`scan_runs` where `is_public=true`) can leak proprietary signal/pick data to competitors.

Threat modeling surfaces these *before* they are someone else's CVE.

### Where It Appears (affected stacks/components)
Threat modeling is cross-cutting; it applies to every component of the investing stack:

| Component | Trust boundary crossed | Primary STRIDE concerns |
|-----------|------------------------|--------------------------|
| Next.js edge frontend (Cloudflare Pages) | Browser ↔ edge; public env vars | Spoofing, Tampering, Information disclosure |
| `web/middleware.ts` session refresh | Unauthenticated ↔ authenticated | Spoofing, Elevation of privilege |
| Workers API (Hono, `api.stockpickers.app`) | Internet ↔ trusted backend | Spoofing (bearer), DoS (no rate limit), Tampering |
| Supabase Postgres + RLS | App role ↔ database; anon ↔ owner | Information disclosure, Elevation of privilege |
| `service_role` key usage | RLS-enforced ↔ RLS-bypassed | Elevation of privilege |
| Python CLI + `.env` / `portfolio_state.json` | Operator host ↔ secrets/funds | Information disclosure, Tampering, Repudiation |

### Key References (OWASP/CWE/CVE IDs)
- **OWASP Top 10 — Insecure Design**: A04:2021 / A06:2025 (the category that threat modeling directly addresses).
- **CWE-1053** Missing Documentation for Design; **CWE-657** Violation of Secure Design Principles.
- **OWASP ASVS v5.0.0** (May 2025) — V1 (Encoding/architecture) and design verification requirements.
- **NIST SP 800-154** — Guide to Data-Centric System Threat Modeling.
- **CVE-2021-44228 (Log4Shell)** — used below as a worked example of a threat (untrusted-input deserialization / JNDI lookup) that DFD-driven modeling would have surfaced.

## Attack Surface & Techniques

### Attack Vectors
Threat modeling doesn't have "attack vectors" of its own; its job is to *enumerate* them. The two engines for enumeration:

**STRIDE** — apply all six categories to each DFD element (external entity, process, data store, data flow):

| STRIDE | Violates | Question to ask each element |
|--------|----------|------------------------------|
| **S**poofing | Authentication | Can someone pretend to be this user/service? |
| **T**ampering | Integrity | Can data be modified in transit or at rest? |
| **R**epudiation | Non-repudiation | Can an actor deny having done something? |
| **I**nformation disclosure | Confidentiality | Can data leak to someone unauthorized? |
| **D**enial of service | Availability | Can the component be made unavailable? |
| **E**levation of privilege | Authorization | Can a low-priv actor gain higher rights? |

Not every STRIDE category applies to every element type. A useful shortcut (STRIDE-per-element): external entities → S, R; processes → all six; data stores → T, R, I, D; data flows → T, I, D.

**Attack trees** — pick an attacker goal as the root and decompose into OR/AND sub-goals. Example root: *"Place an unauthorized trade via the CLI host."*
```text
GOAL: Execute unauthorized trade
├── OR: Steal Alpaca API key from .env
│   ├── AND: Gain shell on macOS host
│   │   ├── OR: Phish operator's SSH/login creds
│   │   └── OR: Malicious dependency in CLI (supply chain)
│   └── Read plaintext .env (no encryption at rest)   <-- cheap leaf
├── OR: Tamper with portfolio_state.json to mislead logic
└── OR: Abuse launchd daemon to inject commands
```
The cheap leaf (`.env` is plaintext, no OS keychain) is exactly what modeling flags as the first thing to fix.

**DREAD** (risk ranking, deprecated but still seen): score Damage, Reproducibility, Exploitability, Affected users, Discoverability (1–10 each), average for a rough priority. Microsoft retired it internally because scores are subjective and irreproducible; prefer CVSS or a simple Likelihood × Impact matrix.

**PASTA** (7 stages, risk-centric): Define Objectives → Define Technical Scope → Application Decomposition → Threat Analysis → Vulnerability Analysis → Attack/Attack-tree Modeling → Risk & Impact Analysis. Use it when leadership needs threats tied to business objectives, not when you need a fast sprint-level model.

### Real-World Examples / CVEs
**CVE-2021-44228 — Log4Shell (CVSS 10.0, CWE-502/CWE-917).** A crafted string in any logged user-controlled field triggered a JNDI lookup that fetched and executed remote code. Affected Apache Log4j2 **2.0-beta9 → 2.14.1**; `2.15.0` was an incomplete fix, full mitigation arrived in **2.16.0** (and `2.12.2` for Java 7), with **2.17.0** fixing a later DoS (CVE-2021-45105) and **2.17.1** recommended.

Why it belongs in a threat-modeling file: a DFD with a trust boundary at "log sink" plus a STRIDE pass ("can a Tampering/EoP threat ride untrusted input into a process that does dynamic resolution?") makes the *class* of bug visible regardless of the specific library — the model tells you to treat all logged user input as a tainted data flow crossing into a privileged process.

**Class examples relevant to the investing stack** (no fabricated CVE ids):
- *Missing rate limiting* on `POST /api/regenerate` and `POST /api/geomonitor/event` → DoS / cost-exhaustion threat that STRIDE's **D** column would flag immediately.
- *service_role key in the Worker* → an Elevation-of-privilege threat: any injection or logic flaw inherits full-table write because RLS is bypassed.
- *Hardcoded `FRED_API_KEY` fallback in `core/config.py`* → Information-disclosure threat (secret in source/VCS).

### Threat Model (who, what, severity)
| Actor | Capability | Target | Example threat | Severity |
|-------|-----------|--------|----------------|----------|
| Anonymous internet user | HTTP requests, valid bearer guesses | Workers API | Bearer brute-force / DoS on unthrottled POSTs | High |
| Authenticated user | Valid Supabase session | Other users' rows | Broken RLS / IDOR reading others' `picks` | High |
| Malicious dependency | Runs in CLI process | Operator host | Exfiltrate `.env`, `portfolio_state.json` | Critical |
| Compromised laptop | Local file read | CLI secrets | Plaintext Alpaca creds → real trades | Critical |
| Insider / curious dev | Repo access | Secrets in VCS | Hardcoded API key fallback | Medium |
| Competitor | Anon API/DB read | Public scan data | Scrape `is_public` scan_runs/picks | Medium |

## Mitigations

### Primary Defenses
- [ ] Adopt the **four-question** framework and produce a DFD with explicit trust boundaries for each significant change.
- [ ] Run **STRIDE-per-element** over every process, store, flow, and external entity in the DFD.
- [ ] Build at least one **attack tree** for your highest-value asset (for investing: "execute an unauthorized trade" / "read another user's portfolio").
- [ ] Rank threats with a reproducible scheme (**CVSS** or Likelihood × Impact), not raw DREAD intuition.
- [ ] Map **every** kept threat to a concrete mitigation, an owner, and a ticket — an unmitigated, un-accepted threat is a silent bug.
- [ ] Record explicitly **accepted** risks and **assumptions** (e.g., "we trust the Cloudflare TLS terminator").
- [ ] Re-model on architecture changes (new endpoint, new trust boundary, new data store), not on a fixed calendar.
- [ ] Validate the model against the running system (question 4) — diagrams drift.

### Secure Code Patterns
Threat modeling produces *decisions*; here is how a finding turns into code. A STRIDE pass on the Workers API flags **Elevation of privilege** because the bearer check is the only boundary in front of the `service_role` key.

```ts
// BAD: non-constant-time bearer check + no validation boundary.
// STRIDE flags Spoofing (timing oracle) and EoP (service_role behind it).
app.post('/api/regenerate', async (c) => {
  const token = c.req.header('Authorization')?.replace('Bearer ', '')
  if (token === c.env.FULLSCAN_SECRET) {          // BAD: == leaks timing
    const body = await c.req.json()               // BAD: unvalidated input
    return runFullScan(c.env, body)               // service_role write
  }
  return c.json({ error: 'unauthorized' }, 401)
})
```

```ts
// GOOD: timing-safe compare + Zod boundary; the mitigation maps 1:1
// to the Spoofing + Tampering threats the model identified.
import { z } from 'zod'
import { timingSafeEqual } from './services/auth' // wraps crypto.subtle / WebCrypto

const RegenerateBody = z.object({
  scope: z.enum(['all', 'incremental']),
  tickers: z.array(z.string().regex(/^[A-Z.]{1,8}$/)).max(500).optional(),
})

app.post('/api/regenerate', async (c) => {
  const presented = c.req.header('Authorization')?.replace('Bearer ', '') ?? ''
  if (!timingSafeEqual(presented, c.env.FULLSCAN_SECRET)) {
    return c.json({ error: 'unauthorized' }, 401)
  }
  const parsed = RegenerateBody.safeParse(await c.req.json())
  if (!parsed.success) return c.json({ error: 'bad request' }, 400)
  // rate-limit here too (DoS threat from the 'D' column)
  return runFullScan(c.env, parsed.data)
})
```

A STRIDE **Information disclosure / Elevation of privilege** pass on Supabase says: anon reads must be gated by a trust boundary in the database itself, not in the app.

```sql
-- BAD: anon role can read every pick regardless of visibility.
-- (No boundary = Information disclosure threat materialized.)
create policy "anon read picks"
  on public.picks for select
  to anon
  using (true);
```

```sql
-- GOOD: boundary lives in RLS; picks are only visible when their
-- parent scan_run is explicitly public. Mitigates the disclosure threat.
create policy "anon read public picks"
  on public.picks for select
  to anon
  using (
    exists (
      select 1 from public.scan_runs s
      where s.id = picks.scan_run_id
        and s.is_public = true
    )
  );
```

### Defense in Depth
A single mitigation per threat is fragile; model layers:
- **Edge**: WAF / Cloudflare rules + CORS allow-list (already env-driven) reduce the spoofing/DoS surface before requests reach Hono.
- **API**: timing-safe bearer + Zod validation + rate limiting; never log the bearer (Repudiation/Disclosure).
- **Database**: RLS as the authoritative boundary so an app-layer mistake doesn't equal data loss; restrict `service_role` usage to the smallest possible code path.
- **Host (CLI)**: move secrets out of plaintext `.env` into the macOS keychain; encrypt `portfolio_state.json` at rest; scope launchd daemons to least privilege.
- **Supply chain**: lockfiles + dependency review (the attack-tree "malicious dependency" leaf).

If one layer fails, the next still contains the blast radius — that is the explicit goal you derive from the model.

### Detection & Monitoring
Threat modeling feeds your detection plan: for each kept threat, ask "if the mitigation fails, how would we know?"
- Log and alert on **401/403 spikes** against `/api/regenerate` (bearer brute-force = the Spoofing threat firing).
- Alert on **anomalous `service_role` query volume** (EoP threat).
- Watch for **RLS-policy changes** in Supabase migrations during review (boundary erosion).
- On the CLI host, file-integrity monitoring on `portfolio_state.json` and `.env` (Tampering / Disclosure).
- Maintain **non-repudiation**: append-only audit of trades/regenerations so a "the system did it, not me" claim can be refuted.
- OWASP A09 (Security Logging & Monitoring Failures) is itself a threat — model the absence of logging as a finding.

## How to Apply

### Decision Checklist
**Running a session (60–90 min, do it every meaningful change):**
- [ ] Pick the scope: one feature/flow, not the whole system at once.
- [ ] Draw the **DFD**: external entities, processes, data stores, data flows; draw **trust boundaries** as dashed lines wherever the level of trust changes (browser→edge, internet→Worker, app role→service_role, anon→owner).
- [ ] Walk each element with **STRIDE**; write every threat down even if "probably fine."
- [ ] Build an **attack tree** for the crown-jewel asset.
- [ ] Rank with CVSS or Likelihood × Impact; decide mitigate / accept / transfer for each.
- [ ] Assign owners + tickets; capture accepted risks and assumptions in the doc.
- [ ] Schedule a follow-up to validate fixes (question 4).

**Choosing a method:** STRIDE for engineering-led, per-component coverage (default); attack trees when you need to reason about a specific high-value goal; PASTA when the model must be tied to business risk for leadership; skip DREAD for scoring — use CVSS.

### Common Mistakes
1. **Treating it as a one-off** — a threat model written once and never revisited is stale by the next deploy; tie it to PRs that change boundaries.
2. **No trust boundaries on the DFD** — without dashed boundaries you cannot see where authN/authZ and validation must live; this is the single most common omission.
3. **Enumerating threats but never mapping mitigations** — a list of scary scenarios with no owners is theater.
4. **Using DREAD's subjective scores as gospel** — Microsoft deprecated it for a reason; two engineers will score the same threat 3 points apart.
5. **Modeling only the happy path** — the attacker uses error paths, retries, and admin/service credentials (e.g., `service_role`) you forgot to draw.
6. **Boiling the ocean** — modeling the entire platform in one marathon session produces a diagram nobody maintains; scope to a flow.
7. **Trusting the data store implicitly** — "it's our database" is not a boundary; anon and authenticated roles are different trust levels inside the same Postgres.
8. **Leaving secrets out of the model** — a hardcoded fallback key (`core/config.py`) is an Information-disclosure threat that a DFD over the CLI would catch.

### Integration with Other Topics
- `02-security-principles` — least privilege, fail-safe defaults, defense in depth that your mitigations should embody.
- `16-nextjs-middleware-authz` — the `web/middleware.ts` trust boundary you model for the edge frontend.
- `11-security-headers-csp` — concrete edge mitigations for browser↔edge threats.
- `28-supabase-rls` — implementing the database-as-boundary decisions this model produces.
- `37-api-keys-and-tokens` / `38-rate-limiting-and-dos` — mitigations for the Spoofing and DoS columns on the Workers API.
- `39-secrets-management` — fixing the plaintext `.env` / hardcoded-key findings.
- `40-dependency-supply-chain` — the "malicious dependency" attack-tree leaf.
- `52-securing-vibecoded-checklist` — a pre-flight list that assumes a threat model already exists.
- `53-sast-dast-tools` / `55-logging-monitoring-detection` — validating mitigations (question 4) and detection.

## Resources

### Essential Reading
- Adam Shostack, *Threat Modeling: Designing for Security* — the definitive book; source of the four-question framework and STRIDE-per-element.
- *The Threat Modeling Manifesto* (threatmodelingmanifesto.org) — values, principles, anti-patterns; vendor-neutral.
- OWASP *Threat Modeling Cheat Sheet* and *Threat Modeling Process* (OWASP cheatsheetseries / wiki).
- NIST **SP 800-154**, *Guide to Data-Centric System Threat Modeling*.
- Tony UcedaVélez & Marco Morana, *Risk Centric Threat Modeling* (the PASTA reference).

### Online Resources
- OWASP Top 10 — Insecure Design: https://owasp.org/Top10/2021/A04_2021-Insecure_Design/ (and the 2025 edition under https://owasp.org/Top10/2025/).
- OWASP ASVS v5.0.0: https://owasp.org/www-project-application-security-verification-standard/
- Microsoft *Threat Modeling Tool* docs and the SDL threat-modeling guidance.
- OWASP **Threat Dragon** (free DFD + STRIDE tool); **pytm** (threat modeling as code, Python).
- STRIDE/attack-tree primers in the OWASP Cheat Sheet Series: https://cheatsheetseries.owasp.org/

### Practice Exercises
1. **DFD the investing stack**: draw browser → Pages → middleware → Workers → Supabase, plus the local CLI, with every trust boundary as a dashed line. Identify which boundary the `service_role` key crosses.
2. **STRIDE-per-element** the `POST /api/regenerate` flow; produce at least one threat per applicable STRIDE letter and a mitigation for each.
3. **Attack tree** rooted at "read another user's portfolio"; find the cheapest leaf and the control that closes it.
4. **Rank** your threats two ways — DREAD and CVSS — and write a paragraph on why the rankings disagree.
5. **Tool it**: model the same flow in OWASP Threat Dragon or pytm and diff the generated threats against your manual STRIDE pass.
6. **Validate (question 4)**: pick one mitigation you shipped and design the alert that tells you it failed.
