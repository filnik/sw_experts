# Secure SDLC & Shift-Left

> **Category**: foundations · **Stack**: Cross · **OWASP/CWE**: OWASP Top 10 2021 A04 (Insecure Design), OWASP ASVS v5.0.0, OWASP SAMM, CWE-1053 (Missing Documentation), CWE-1059 · **Severity**: High · **Investing-relevance**: A solo/small-team project ships fast; a lightweight SDLC (threat-model the auth boundary, add CI security gates) prevents the expensive class of "design was wrong" bugs that no scanner catches later.

## Profile

### What It Is

The Secure Software Development Lifecycle (SSDLC, or "Secure SDLC") is the practice of embedding security activities into *every* phase of building software — requirements, design, implementation, testing, deployment, and operations — instead of bolting a pentest on at the end. **Shift-left** is the operational mantra: move security findings as early (as far "left" on the timeline) as possible, where defects are generally much cheaper to fix than in production.

**DevSecOps** is the modern incarnation: security activities run *as automated gates inside CI/CD*, owned by the delivery team rather than thrown over the wall to a separate security org. The goal is not "more security meetings" — it's making the secure path the default path, with fast, low-friction feedback.

Concretely, a Secure SDLC adds these activities per phase:

| Phase | Security activity |
|---|---|
| Requirements | Security requirements (abuse cases, data-sensitivity classification, regulatory scope) |
| Design | Threat modeling (STRIDE), trust-boundary mapping, security architecture review |
| Implementation | Secure coding standards, SAST, secret scanning, IDE linters, peer review |
| Testing | DAST, dependency/SCA scanning, IaC scanning, security unit tests |
| Deployment | Signed artifacts, SBOM, hardened config, gate enforcement in CI |
| Operations | Logging/monitoring, patch management, vuln response, periodic re-modeling |

Two things separate a real SSDLC from security theater: (1) **gates that can actually block a merge/deploy**, and (2) **design-phase threat modeling**, because tools find code bugs but cannot find *missing controls* (A04 Insecure Design).

### Why It Matters (impact / blast radius)

- **Insecure Design (A04:2021) is unfixable downstream.** A missing rate limit, an over-broad trust boundary, or "we never required authz on this endpoint" is an architectural defect. No SAST/DAST tool will flag a control that was never specified. Threat modeling at design time is the only reliable catch.
- **Cost curve.** The commonly cited "100x cheaper to fix in design" figure (often attributed to an IBM Systems Sciences Institute study) is poorly sourced and likely apocryphal — the original study is widely reported as unsubstantiated (Bossavit; Hillel Wayne; *The Register*, 2021). The *directional* claim still holds: practical experience and analyses such as Capers Jones' point to design/requirements defects being substantially cheaper to fix than production ones. Treat shift-left as an economic argument, but don't lean on a precise multiplier.
- **Supply-chain blast radius.** A single unpatched dependency (see Log4Shell below) can compromise every service that ships it. SCA gates and SBOMs in the SDLC are how you find out you're affected in *minutes* instead of weeks.
- **Regulatory exposure.** GDPR, SOC 2, PCI-DSS, and increasingly the EU Cyber Resilience Act expect *evidence* of a secure development process — threat models, scan results, change approvals. No SSDLC means no audit trail.
- **Velocity.** Counter-intuitively, mature DevSecOps *increases* deploy frequency by removing the late-stage security surprise that blocks a release.

### Where It Appears (affected stacks/components)

The SSDLC is cross-cutting by definition, but the *investment level* varies by component. For the running "investing" project:

- **Edge frontend (Next.js 15 on Cloudflare Pages)** — design-time threat modeling of the Supabase OAuth/session boundary and `web/middleware.ts`; CI SAST + dependency scanning.
- **Backend (Cloudflare Workers + Hono)** — abuse-case requirements for `POST /api/regenerate` and `/api/geomonitor/event` (e.g., "no rate limiting" is a *known* design gap that a threat model would surface as a DoS/cost risk).
- **Database (Supabase Postgres + RLS)** — design review of RLS policies as the authorization control; the `service_role` write path bypasses RLS and must be threat-modeled explicitly.
- **Python CLI** — secret-handling requirements (`.env`, the hardcoded `FRED_API_KEY` fallback in `core/config.py`, unencrypted `portfolio_state.json`) are SDLC requirement failures, not runtime bugs.
- **Deployment (Pages/Workers, launchd)** — IaC/config scanning and secret scanning in CI.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10 2021 A04 — Insecure Design** (the category that exists *because* of missing SDLC activity). In **OWASP Top 10 2025** this is **A06 Insecure Design**; supply-chain concerns are elevated to **A03 Software Supply Chain Failures**.
- **OWASP SAMM** (Software Assurance Maturity Model) and **OWASP ASVS v5.0.0** (May 2025, ~350 requirements / 17 chapters) — the verification standard your gates should enforce.
- **NIST SSDF (SP 800-218)** — the canonical secure-development framework government and enterprise audits reference.
- **CWE-1053** (Missing Documentation for Design), **CWE-1059** (Insufficient Technical Documentation) — narrowly about *product/design documentation* gaps, which are one symptom of a weak SDLC, not a general weakness-class for all process gaps.

> Edition note: the 2021 Top 10 page still links the 2025 list as a "Release Candidate," while the 2025 pages present it as published. Target **2021 as your baseline** and call out 2025 deltas explicitly.

## Attack Surface & Techniques

### Attack Vectors

The "attack surface" of a *missing* SDLC is the set of defects that slip through because no phase was looking:

- **Missing security requirement** — a feature ships without an abuse case (e.g., an unauthenticated regeneration endpoint, no rate limit). Attacker exploits the unspecified path.
- **Design-level trust-boundary error** — client-side trust of a value the server should validate; a service-role key used where a scoped key belonged. Tools see valid code; the *design* is wrong.
- **Dependency drift** — no SCA gate, so a known-vulnerable transitive dependency lands in production unnoticed.
- **Secret in source/history** — no secret-scanning gate, so a token is committed and indexed by attackers within minutes.
- **Config/IaC drift** — no policy scan, so an open CORS allow-list or a public bucket ships.
- **Gate bypass** — gates exist but are advisory (warn, don't block), or developers `--no-verify` past them. A gate that can't block is documentation.

### Real-World Examples / CVEs

- **CVE-2021-44228 (Log4Shell)** — CWE-502 / CWE-917, CVSS **10.0**. Apache Log4j2 **2.0-beta9 through 2.14.1** allowed remote code execution via JNDI lookup in logged strings. Fixed (incompletely) in **2.15.0**; full mitigation in **2.16.0** (and **2.12.2** for Java 7); a follow-up DoS (**CVE-2021-45105**) led to **2.17.0**, with **2.17.1** recommended. The SDLC lesson is twofold: (1) an SCA gate + SBOM tells you in minutes whether you ship the affected range; (2) the *design* assumption "logging a string is side-effect-free" was never threat-modeled.
- **Insecure-design class (no specific CVE needed)** — countless breaches stem from missing authorization on an internal endpoint or a missing rate limit enabling credential stuffing / cost-amplification. These are A04 design defects; describing the *class* is correct because no CVE is assigned to "we forgot to require authz."

### Threat Model (who, what, severity)

- **Who**: opportunistic attackers scanning for known-CVE dependencies and exposed secrets; targeted attackers probing for missing authz/rate-limit design gaps; malicious insiders exploiting absent change controls.
- **What**: RCE via vulnerable dependency; account takeover/abuse via missing authz; resource/cost exhaustion via missing rate limits; data exfiltration via committed secrets.
- **Severity**: **High** overall — the SDLC is the meta-control. Its absence doesn't cause one vuln; it removes the systematic chance of catching *every* class. STRIDE coverage: a good design-phase model touches all six (Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege).

## Mitigations

### Primary Defenses

- [ ] **Classify data first.** Tag each data store/flow as Public / Internal / Sensitive / Regulated. The classification drives how much SDLC rigor to invest.
- [ ] **Write security requirements as abuse cases** alongside user stories ("As an attacker, I can call `/api/regenerate` without a token" → requirement: bearer + timing-safe compare + rate limit).
- [ ] **Threat-model every new trust boundary** at design time using STRIDE (see [01-threat-modeling-stride] / [03-owasp-top-10]).
- [ ] **Add blocking CI gates**: SAST, SCA (dependency vulns), secret scanning, IaC/config scanning. Gates must *fail the build*, not warn.
- [ ] **Generate and store an SBOM** per build so you can answer "are we affected by X CVE?" instantly.
- [ ] **Enforce signed/verified artifacts** and pin dependencies (lockfiles, integrity hashes).
- [ ] **Require peer review** with a security checklist for changes touching auth, authz, crypto, or data boundaries.
- [ ] **Patch SLA**: define how fast Critical/High dependency vulns must be remediated (e.g., Critical within 72h).
- [ ] **Map gates to OWASP ASVS v5.0.0** so "secure enough" is a defined, testable bar — not a vibe.
- [ ] **Re-model periodically** — threat models are living documents; revisit when architecture changes.

### Secure Code Patterns

Encode the gate where it cannot be skipped. Below: a CI workflow that *blocks* on dependency and secret findings rather than merely reporting.

```yaml
# BAD — security scan that never blocks anything (security theater)
name: ci
on: [pull_request]
jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: npm audit || true        # BAD: `|| true` swallows the failure
      - run: gitleaks detect || echo "secrets found (ignored)"  # BAD: advisory only
```

```yaml
# GOOD — gates fail the build; merge is blocked by branch protection
name: ci-security-gates
on: [pull_request]
permissions:
  contents: read
  security-events: write   # required: CodeQL analyze uploads SARIF to code scanning
  actions: read            # required for private repos so CodeQL can read the workflow
jobs:
  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }          # full history for secret scanning
      - uses: actions/setup-node@v4
        with: { node-version: 20 }
      - run: npm ci
      # GOOD: any High/Critical advisory fails the job (non-zero exit)
      - run: npm audit --audit-level=high
      # GOOD: secret scan over the diff; non-zero exit on any finding
      - uses: gitleaks/gitleaks-action@v2
      # GOOD: SAST — fail on findings, upload SARIF for review
      - uses: github/codeql-action/init@v3
        with: { languages: javascript-typescript }
      - uses: github/codeql-action/analyze@v3
# Combine with a branch-protection rule requiring this job to pass before merge.
```

Encode the data-sensitivity decision so investment is explicit, not implicit:

```typescript
// GOOD — a small, reusable classification helper that drives SDLC rigor.
type Sensitivity = "public" | "internal" | "sensitive" | "regulated";

interface DataFlow {
  name: string;
  sensitivity: Sensitivity;
  internetExposed: boolean;
  regulated: boolean; // GDPR/PCI/etc.
}

// Returns the required minimum SDLC controls for a given flow.
function requiredControls(f: DataFlow): string[] {
  const base = ["sast", "sca", "secret-scan", "peer-review"];
  if (f.internetExposed) base.push("threat-model", "rate-limit", "dast");
  if (f.sensitivity === "sensitive" || f.sensitivity === "regulated")
    base.push("encryption-at-rest", "access-logging", "data-retention-policy");
  if (f.regulated) base.push("dpia", "audit-trail", "asvs-l2-verification");
  return base;
}

// Example: the investing "regenerate" endpoint is internet-exposed → must be
// threat-modeled AND rate-limited (today it is not — a tracked design gap).
const regenerate: DataFlow = {
  name: "POST /api/regenerate",
  sensitivity: "internal",
  internetExposed: true,
  regulated: false,
};
// requiredControls(regenerate) includes "rate-limit" → gap is now visible.
```

For Python services, fail-closed on missing secrets at startup instead of shipping a hardcoded fallback:

```python
# BAD — hardcoded fallback secret (anti-pattern seen in core/config.py)
import os
FRED_API_KEY = os.environ.get("FRED_API_KEY", "a1b2c3realkeyleakedhere")  # BAD
```

```python
# GOOD — fail-closed; secret scanning + this guard make the SDLC enforce it
import os

def required_secret(name: str) -> str:
    val = os.environ.get(name)
    if not val:
        # GOOD: refuse to start rather than run with a baked-in credential
        raise RuntimeError(f"Missing required secret: {name}")
    return val

FRED_API_KEY = required_secret("FRED_API_KEY")
```

### Defense in Depth

No single phase catches everything; layer the activities:

1. **IDE / pre-commit** — fast linters, secret pre-commit hooks. Cheapest feedback, but bypassable, so never the only line.
2. **CI gates (blocking)** — SAST, SCA, secret scan, IaC scan. The enforceable layer.
3. **Pre-deploy** — DAST against staging, manual review for high-risk changes.
4. **Runtime** — WAF, rate limiting, anomaly detection feeding back into the next threat-model iteration.
5. **Governance** — periodic SAMM/ASVS self-assessment to find which layer is weakest.

Each layer assumes the previous one can be bypassed — that's the point.

### Detection & Monitoring

- **Gate coverage metrics** — % of repos/services with blocking SAST/SCA/secret gates. A service with no gate is your real attack surface.
- **Mean-time-to-remediate (MTTR)** for dependency vulns — trend it; a rising MTTR means the patch SLA is being ignored.
- **SBOM freshness** — every deployable artifact must have a current SBOM; alert on stale ones.
- **Threat-model coverage** — track which trust boundaries have a current model. Architecture changes without a model update are a process leak.
- **Drift detection** — alert when gates are disabled, `continue-on-error` is added, or branch protection is removed.

## How to Apply

### Decision Checklist

Use this to decide *how much* SDLC to invest — over-investing on a public, non-sensitive endpoint wastes effort; under-investing on a regulated data flow is negligence.

1. **What's the data sensitivity?** Public marketing copy → minimal. PII / financial / portfolio data → full rigor (encryption, access logging, ASVS L2).
2. **What's the exposure?** Internet-facing → mandatory threat model + rate limit + DAST. Internal-only, single-user CLI → lighter, but still secret-scan and SCA.
3. **What's the regulatory scope?** GDPR/PCI/SOC 2 in play → audit trail, DPIA, evidence retention are non-negotiable.
4. **What's the blast radius if compromised?** Service-role/admin credentials or a write path that bypasses RLS → threat-model explicitly and gate hardest.
5. **What's the team size / velocity?** Solo/small team → favor automated, low-friction gates over heavyweight ceremonies; one good threat-model session beats a 40-page document nobody reads.
6. **Can the gate actually block?** If not, it's documentation — fix branch protection before adding more scanners.

### Common Mistakes

1. **Treating shift-left as "buy a scanner."** Tools find code bugs; they do not find missing controls (A04 Insecure Design). Without design-phase threat modeling you've shifted left only halfway.
2. **Advisory-only gates.** `|| true`, `continue-on-error`, or warnings nobody reads. A gate that can't fail the build changes nothing.
3. **Uniform rigor everywhere.** Applying regulated-data ceremony to a static landing page burns goodwill and slows everyone; under-protecting the sensitive flow is the real risk. Invest proportionally to data/exposure/regulation.
4. **Threat model written once, never updated.** Architecture drifts; a stale model is worse than none because it creates false confidence.
5. **Hardcoded fallback secrets "for convenience."** (e.g., `FRED_API_KEY` default). They leak, and they defeat secret scanning. Fail closed instead.
6. **No SBOM.** When the next Log4Shell drops, you'll spend days grepping repos instead of querying an SBOM in minutes.
7. **Security owned by a separate team only.** DevSecOps means the delivery team owns the gates; a detached security org becomes a bottleneck and gets routed around.
8. **Skipping the patch SLA.** Finding the vuln is worthless without a defined, enforced remediation deadline.

### Integration with Other Topics

- **[01-threat-modeling-stride]** — the design-phase activity that catches Insecure Design; the core of "shift-left."
- **[03-owasp-top-10]** — A04 Insecure Design is the category this whole practice addresses; map your gates to the list.
- **[05-authentication-fundamentals]** and **[06-authorization-access-control]** — security requirements for auth/authz boundaries are written here in the requirements phase.
- **[11-security-headers-csp]** — a design/config control whose enforcement belongs in CI gates.
- **[16-nextjs-middleware-authz]** — the `web/middleware.ts` session/authz boundary is a prime threat-modeling target.
- **[28-supabase-rls]** — RLS policies *are* the authorization design; review them in the design phase, and threat-model the `service_role` bypass path.
- **[39-secrets-management]** and **[40-supply-chain-sca]** — the secret-scanning and SCA gates that make the SDLC enforceable in CI.
- **[52-securing-vibecoded-checklist]** — the lightweight, solo-developer-friendly checklist that operationalizes this file for small projects.
- **[53-security-testing-cicd]** — deeper coverage of wiring SAST/DAST/SCA into pipelines.

## Resources

### Essential Reading

- **OWASP SAMM** (Software Assurance Maturity Model) — measure and improve your SDLC maturity incrementally.
- **OWASP ASVS v5.0.0** (May 2025) — the ~350-requirement verification standard your gates should enforce.
- **NIST SP 800-218 (SSDF)** — the Secure Software Development Framework most audits reference.
- **OWASP Top 10 2021 — A04 Insecure Design** (and the 2025 deltas: A06 Insecure Design, A03 Software Supply Chain Failures).
- **"Threat Modeling: Designing for Security"** — Adam Shostack (the practical STRIDE reference).

### Online Resources

- OWASP SAMM: https://owaspsamm.org/
- OWASP ASVS: https://owasp.org/www-project-application-security-verification-standard/
- OWASP Top 10 2021: https://owasp.org/Top10/2021/
- OWASP Top 10 2025: https://owasp.org/Top10/2025/0x00_2025-Introduction/
- NIST SSDF (SP 800-218): https://csrc.nist.gov/pubs/sp/800/218/final
- Log4Shell (CVE-2021-44228): https://nvd.nist.gov/vuln/detail/cve-2021-44228

### Practice Exercises

1. **Classify your flows.** List every data store/flow in your project and tag each Public/Internal/Sensitive/Regulated. For the investing project, note that `portfolio_state.json` is Sensitive but stored unencrypted — what control does the classification demand?
2. **Threat-model one boundary.** Pick `POST /api/regenerate`. Run STRIDE on it. You should surface the missing rate limit (DoS / cost amplification) as a design defect, not a code bug.
3. **Make a gate block.** Take a repo whose `npm audit` runs with `|| true`. Remove the bypass, add branch protection requiring the job, and confirm a PR with a High advisory is actually blocked.
4. **Fail closed on a secret.** Replace one hardcoded fallback secret (e.g., the `FRED_API_KEY` default) with a startup guard that raises if the env var is missing; add a secret-scanning pre-commit hook.
5. **Generate an SBOM and query it.** Produce an SBOM for one service, then answer in under a minute: "Do we ship any Log4j2 version in the 2.0-beta9–2.14.1 range?" (For a JS project, pick an analogous dependency.)
