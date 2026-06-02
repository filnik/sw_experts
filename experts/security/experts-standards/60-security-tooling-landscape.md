# Security Tooling Landscape

> **Category**: experts-standards · **Stack**: Cross · **OWASP/CWE**: OWASP A06:2021 (Vulnerable & Outdated Components), A05:2021 (Security Misconfiguration), A09:2021 (Security Logging & Monitoring Failures) · CWE-1395 (Dependency on Vulnerable Third-Party Component), CWE-798 (Hard-coded Credentials), CWE-1059 (Insufficient Technical Documentation) · **Severity**: High · **Investing-relevance**: Picking the right 3-4 tools (SCA + secret scanning + a SAST linter + Cloudflare WAF) gives the investing stack 80% of the coverage for near-zero recurring cost.

## Profile

### What It Is

The security tooling ecosystem is a crowded market of overlapping acronyms. This file is the **map and buyer's guide**: what each category does, where the categories overlap, how to choose, and what the realistic minimum viable stack is for a small team. It is the landscape view; the deep dive on running SAST/DAST/SCA in CI lives in `53-sast-dast-tools`.

The categories that matter:

- **SAST (Static Application Security Testing)** — reads source/bytecode without executing it. Traces data flow to find injection sinks, hardcoded secrets, unsafe deserialization, weak crypto. Shifts left; high false-positive rate. *Semgrep, CodeQL, Bandit, `eslint-plugin-security`.*
- **DAST (Dynamic Application Security Testing)** — attacks a running app from the outside with no source access. Finds runtime-only bugs: missing headers, auth bypass, reflected XSS, SSRF. Slow, needs a deployed target. *OWASP ZAP, Burp Suite, Nuclei.*
- **SCA (Software Composition Analysis)** — inventories dependencies and matches them to vulnerability databases (NVD, GHSA, OSV). Highest ROI per dollar because most of a modern app is third-party code. *Snyk, Dependabot, `pip-audit`, `npm audit`, OWASP Dependency-Check, Trivy.*
- **Secret scanning** — finds API keys, tokens, and credentials in source, git history, and CI logs. *TruffleHog, Gitleaks, GitHub Secret Protection (push protection).*
- **WAF (Web Application Firewall)** — inline reverse proxy that filters HTTP requests against attack signatures and rules (OWASP CRS) before they reach the app. Network-layer defense, not a code fixer. *Cloudflare WAF, AWS WAF, ModSecurity + CRS.*
- **Secrets manager / vault** — central encrypted store that issues, rotates, and audits secrets at runtime instead of baking them into env files. *HashiCorp Vault, AWS/GCP Secrets Manager, Cloudflare Workers Secrets, Doppler, 1Password.*
- **RASP (Runtime Application Self-Protection)** — an agent inside the running process that observes data flow and blocks attacks (SQLi, deserialization) in real time. Lower false positives than WAF because it sees app context; adds runtime overhead and language coupling.

Adjacent families you will meet: **IAST** (instrumented testing — SAST accuracy at DAST coverage), **container/image scanning** (Trivy, Grype), **IaC scanning** (Checkov, tfsec), **CSPM** (cloud posture), and **ASPM** (the aggregation layer that de-dupes and prioritizes findings across all of the above).

### Why It Matters (impact / blast radius)

Tooling is leverage: it turns expert review (scarce, expensive, slow) into a CI gate (cheap, repeatable, fast). The blast radius of **getting the selection wrong** is two-sided:

- **Too little** — a vulnerable transitive dependency reaches production undetected. **CVE-2021-44228 (Log4Shell)** is the canonical case: CVSS 10.0 RCE triggered by a log line, sitting in a transitive dep. SCA flags it the moment it lands in the lockfile; no SCA and you find out from the attacker.
- **Too much** — alert fatigue. A team that buys five overlapping scanners gets thousands of unprioritized, duplicated findings, ignores all of them, and is *less* safe than one with a tuned three-tool stack. The tooling that ships is worth more than the tooling that scores best on a vendor sheet.

For the `investing` project, the right minimal stack is almost free: Dependabot/`npm audit` + `pip-audit` (SCA), Gitleaks or GitHub push protection (would have caught the hardcoded `FRED_API_KEY` fallback in `core/config.py`), Semgrep/Bandit (SAST), and the Cloudflare WAF already in front of Pages/Workers. RASP and a paid vault are overkill at this scale.

### Where It Appears (affected stacks/components)

| Stack component | Tooling that applies |
|---|---|
| Next.js 15 / React 19 (Cloudflare Pages) | `eslint-plugin-security`, Semgrep, CodeQL, `npm audit`/Dependabot (SCA), ZAP/Burp/Nuclei (DAST), **Cloudflare WAF** |
| Cloudflare Workers + Hono (`api.stockpickers.app`) | Semgrep, CodeQL, `npm audit`, ZAP/Burp against live endpoints, **Cloudflare WAF + rate limiting** |
| Python CLI (`investing.py`, `container.py`) | Bandit, Semgrep, `pip-audit`, Snyk |
| Supabase migrations / SQL / RLS | Semgrep custom rules, secret scanning on connection strings, manual policy review |
| Secrets (`.env`, `FULLSCAN_SECRET`, `GEOMONITOR_TOKEN`) | Gitleaks/TruffleHog (detect), **Cloudflare Workers Secrets / Doppler** (manage), GitHub push protection (prevent) |
| Container/daemon (launchd, any image) | Trivy, Grype (image scan), Checkov (IaC) |

### Key References (OWASP/CWE/CVE IDs)

- **OWASP A06:2021** Vulnerable & Outdated Components → driven by SCA. **A05:2021** Security Misconfiguration → DAST + IaC scanning. **A09:2021** Security Logging & Monitoring → observability tooling. (The 2021 list is authoritative; a 2025 web refresh is in draft.)
- **CWE-1395** Dependency on Vulnerable Third-Party Component (SCA); **CWE-798** Hard-coded Credentials (secret scanning); **CWE-89/79** Injection/XSS (SAST/DAST/WAF/RASP).
- **CVE-2021-44228 (Log4Shell)** — the SCA poster child. **CVE-2024-3094 (XZ Utils backdoor)** — the case where *no scanner caught it*; see threat model.

## Attack Surface & Techniques

### Attack Vectors

Tooling reduces attack surface, but the tooling itself and its gaps are part of the threat model:

- **Coverage gaps** — buying SAST but no SCA leaves the largest surface (dependencies) unmonitored. Each category covers a different vector; gaps are where attackers live.
- **Tool-as-attack-surface** — security scanners run with broad repo access and CI credentials. A compromised scanner action or malicious Semgrep/CodeQL rule can exfiltrate source or secrets. Pin and review third-party CI actions.
- **Suppression abuse** — `# nosec`, `// eslint-disable`, `.semgrepignore`, and Dependabot ignore entries are real attack-enabling actions when used to silence a true positive. Treat suppressions as code review events.
- **WAF/RASP bypass** — signature-based WAFs are bypassable via encoding, fragmentation, and protocol abuse (HTTP request smuggling, per James Kettle's research). A WAF is a speed bump, never the fix.
- **Stale vuln databases** — an SCA tool is only as current as its feed. A tool that hasn't synced NVD/OSV in days will miss a fresh CVE.

### Real-World Examples / CVEs

- **CVE-2021-44228 (Log4Shell)** — Apache Log4j2 JNDI lookup RCE. Affected **2.0-beta9 → 2.14.1**; fully fixed in **2.17.1** (2.15.0/2.16.0/2.17.0 were partial, with follow-ups CVE-2021-45046 and CVE-2021-45105). The tooling lesson: SCA detects it instantly *if* you scan the full transitive tree, not just direct dependencies.
- **CVE-2024-3094 (XZ Utils backdoor)** — a malicious maintainer planted an SSH RCE in liblzma, affecting **5.6.0 and 5.6.1**; CVSS 10.0. Discovered by Andres Freund (March 2024) via a *performance anomaly*, not by any scanner. The lesson: SCA matches *known* CVEs; it does not detect a novel supply-chain implant. Defense in depth (reproducible builds, provenance/SLSA, behavioral monitoring) covers what scanners cannot.

### Threat Model (who, what, severity)

| Actor | Goal | Where tooling helps / fails | Severity |
|---|---|---|---|
| Opportunistic scanner-driven attacker | Mass-exploit a known CVE (e.g. Log4Shell) | SCA + WAF virtual patch — **strong** | Critical |
| Credential harvester | Find leaked keys in public repos | Secret scanning + push protection — **strong** | High |
| Supply-chain implanter | Plant a backdoor in a dependency (XZ-style) | SCA — **weak**; needs provenance + behavioral monitoring | Critical |
| Insider / careless dev | Suppress a finding, hardcode a secret | Secret scanning + PR review of suppressions — **medium** | High |
| Advanced web attacker | Bypass WAF via smuggling/encoding | WAF — **weak**; fix the code (SAST/manual) | High |

## Mitigations

### Primary Defenses

- [ ] **Cover every category before deepening any one.** Breadth beats depth: SCA + secret scanning + one SAST + WAF before you buy a second SAST.
- [ ] **Make SCA non-negotiable and transitive.** Scan the full dependency tree (lockfile), not just direct deps. Gate CI on new high/critical CVEs.
- [ ] **Enable push protection** (GitHub Secret Protection or a pre-commit Gitleaks hook) so secrets are blocked *before* commit, not detected after.
- [ ] **Run SAST in CI but tune it.** Start with a curated ruleset (Semgrep `p/owasp-top-ten`, Bandit defaults), triage to near-zero false positives, then gate.
- [ ] **Put a managed WAF in front of every public surface** (Cloudflare WAF for Pages/Workers) and turn on rate limiting — the investing API currently has none on its POST endpoints.
- [ ] **Move secrets into a manager** (Cloudflare Workers Secrets / Doppler / Vault); delete env-file and hardcoded fallbacks.
- [ ] **Aggregate and de-duplicate findings** (GitHub code scanning, DefectDojo, or an ASPM) so one issue is one ticket, not five.
- [ ] **Pin and review CI security actions** — the scanner is a privileged dependency too.

### Secure Code Patterns

Treat tool configuration as code. Example: a CI gate that fails only on *new* high-severity issues rather than drowning the team.

```yaml
# .github/workflows/security.yml — GOOD: layered, gated, tuned
name: security
on: [pull_request]
jobs:
  sca:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: npm audit --audit-level=high          # fail build on high/critical deps
      - run: pip-audit -r requirements.txt          # Python SCA
  sast:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: semgrep/semgrep-action@v1             # pinned, curated ruleset
        with: { config: "p/owasp-top-ten" }
  secrets:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }                     # full history for git scan
      - uses: gitleaks/gitleaks-action@v2
```

Anti-pattern: buying tools you never gate or tune.

```yaml
# BAD: scanner runs but never blocks, and findings are auto-ignored
- run: npm audit || true                            # never fails — pure theater
- run: semgrep --config auto                        # untuned 'auto' → alert fatigue
# .gitleaksignore with 40 blanket entries committed "to make the build pass"
```

Treat suppressions as reviewable security decisions, not noise removal:

```python
# BAD: silencing a real finding to ship
password_hash = hashlib.md5(pw.encode()).hexdigest()  # nosec  <-- hides a true positive

# GOOD: fix it; if you must suppress, justify and link a ticket
import bcrypt
password_hash = bcrypt.hashpw(pw.encode(), bcrypt.gensalt())
# Suppressions require: reason + ticket link + reviewer approval in PR
```

### Defense in Depth

No single layer is sufficient; map tools to the lifecycle so a miss in one is caught by the next:

| Lifecycle stage | Primary tool | Catches what the previous misses |
|---|---|---|
| **Author** (IDE/pre-commit) | `eslint-plugin-security`, Gitleaks hook | Secrets and obvious bugs before commit |
| **Build / CI** | SAST + SCA + secret scan | Injection sinks, vulnerable deps, leaked keys |
| **Pre-deploy** | DAST / IAST against staging | Runtime config, auth bypass, headers |
| **Runtime** | WAF + RASP + rate limiting | Live exploitation of unknown bugs |
| **Continuous** | SCA re-scan + dependency monitoring | *New* CVEs in code that already shipped (Log4Shell scenario) |

The XZ lesson reinforces the bottom row: pair known-CVE scanning with **provenance** (signed artifacts, SLSA, SBOM) and **behavioral monitoring**, because the next supply-chain backdoor will be novel.

### Detection & Monitoring

- Route all scanner output into one place (GitHub code scanning / SARIF, or DefectDojo) so trends and MTTR are measurable.
- Alert on **new** critical findings, not the full backlog — backlog alerts are ignored alerts.
- Monitor WAF block events and rate-limit triggers; a spike is reconnaissance.
- Track tool freshness: SCA feed sync time, last successful scan per repo. A silently broken scanner is worse than none because it creates false confidence.
- Audit suppressions periodically — count `# nosec` / `eslint-disable` / ignore entries and review growth.

## How to Apply

### Decision Checklist

A compact selection guide. Pick the **highest-leverage, lowest-friction** tool per category first; buy a paid/enterprise option only when free hits a real wall.

| Category | Free / OSS default | When to upgrade (paid) | Skip if… |
|---|---|---|---|
| **SCA** | Dependabot, `npm audit`, `pip-audit`, Trivy | Need reachability analysis, license compliance, fix PRs at scale → Snyk | Never skip — highest ROI |
| **Secret scanning** | Gitleaks, TruffleHog, GitHub push protection | Org-wide enforcement + validity checks → GitHub Secret Protection / GitGuardian | Never skip |
| **SAST** | Semgrep CE, CodeQL (free for public), Bandit, ESLint security | Custom org rules, large monorepo, triage workflow → Semgrep/Snyk/Checkmarx | Tiny static site with no backend |
| **DAST** | OWASP ZAP, Nuclei | Authenticated complex flows, deep crawl → Burp Suite Pro | Pre-launch with no deployed target yet |
| **WAF** | ModSecurity + OWASP CRS | Managed, low-ops, edge-native → **Cloudflare WAF**, AWS WAF | No public HTTP surface |
| **Secrets manager** | `.env` + platform secrets (Workers Secrets) | Dynamic secrets, rotation, fine-grained audit → Vault, Doppler | Solo project, few static secrets |
| **RASP** | (none mainstream OSS) | High-value app needing runtime blocking → commercial RASP | Most teams — start with WAF + SAST |

Selection principles:
1. **Coverage over depth** — one tool in each needed category beats three in one.
2. **Friction kills adoption** — a tuned tool that runs every PR beats a perfect tool run quarterly.
3. **Buy down false positives, not just features** — triage cost is the real cost.
4. **Edge-native where the app is edge-native** — Cloudflare WAF/Secrets fit the investing stack better than bolt-on alternatives.

### Common Mistakes

1. **Buying SAST and calling it done.** SAST sees ~your code; most risk is in dependencies (SCA) and runtime config (DAST). Single-category coverage is a false sense of security.
2. **Running scanners without gating or triage.** `|| true`, `--audit-level` unset, and `--config auto` produce theater: noise nobody reads, nothing blocked.
3. **Treating the WAF as the fix.** A WAF buys time (virtual patching); it does not fix the vulnerable code, and it is bypassable. Patch behind it.
4. **Confusing secret *detection* with secret *management*.** Gitleaks finds leaks; it does not rotate or store secrets. You need both a scanner and a manager.
5. **Ignoring the tool's own attack surface.** Unpinned scanner actions with repo + secret access are a supply-chain risk; pin and review them.
6. **Expecting SCA to stop a novel supply-chain attack.** SCA matches *known* CVEs. XZ Utils slipped past every scanner — pair with provenance/SBOM and behavioral monitoring.
7. **Tool sprawl without aggregation.** Five scanners, five dashboards, five copies of every finding → alert fatigue and lower real security than a focused three-tool stack.

### Integration with Other Topics

- **`53-sast-dast-tools`** — the operational deep dive on running SAST/DAST/SCA/IAST in CI; this file is the landscape/selection layer above it.
- **`39-secrets-management`** and **`42-secrets-detection`** — the detect (scanner) vs manage (vault) split this file frames.
- **`40-dependency-supply-chain`** and **`41-cicd-security`** — SCA, SBOM/provenance, and the CI-as-attack-surface concerns.
- **`11-security-headers-csp`** — the misconfigurations DAST flags on the Next.js edge.
- **`16-nextjs-middleware-authz`** and **`28-supabase-rls`** — authz logic that DAST probes and SAST cannot fully verify.
- **`43-cloud-edge-security`** — Cloudflare WAF and rate limiting placement for Pages/Workers.
- **`52-securing-vibecoded-checklist`** — the minimum tool gate for AI-generated code before it ships.
- **`57`/`58`/`59` (experts-standards)** and **`synthesis/security-decision-matrix.md`** — the standards (OWASP/NIST/CVSS) and cross-panel trade-off table this tooling map ties into.

## Resources

### Essential Reading

- OWASP — *Vulnerability Scanning Tools* and *Source Code Analysis Tools* catalogues (community-maintained category lists).
- OWASP **WSTG** (Web Security Testing Guide) — methodology that grounds DAST.
- OWASP **Dependency-Check** and **ZAP** documentation — the reference OSS SCA and DAST projects.
- **CWE Top 25 (2024 edition)** — the weakness classes your tooling should map to (XSS CWE-79, Out-of-Bounds Write CWE-787, SQLi CWE-89 lead the list); verify the current annual edition before citing.
- **NIST SSDF SP 800-218 v1.1** — where automated testing fits in a secure development lifecycle.

### Online Resources

- https://owasp.org/www-community/Vulnerability_Scanning_Tools
- https://owasp.org/www-project-dependency-check/
- https://www.zaproxy.org/
- https://semgrep.dev/explore — Semgrep rule registry
- https://cwe.mitre.org/top25/
- https://portswigger.net/research — WAF/desync bypass research (James Kettle)
- https://owasp.org/www-project-devsecops-guideline/ — where each tool slots into the pipeline

### Practice Exercises

1. **Build the minimal stack.** On the investing repo, wire Dependabot + `pip-audit` (SCA), Gitleaks (secrets), and Semgrep `p/owasp-top-ten` (SAST) into one PR-gated workflow. Confirm the hardcoded `FRED_API_KEY` fallback is caught.
2. **Prove SCA value.** Add a deliberately old `log4j-core` (or a known-vulnerable npm dep) to a test branch and watch SCA flag the CVE; then bump to the fixed version and watch it clear.
3. **Test the suppression discipline.** Introduce a `# nosec` over an MD5 password hash, then write a CI check that fails on new suppressions lacking a ticket reference.
4. **Bypass your own WAF.** Stand up ZAP against a staging endpoint behind Cloudflare WAF, find a payload the rules block, then encode/fragment it to slip through — internalize why the WAF is not the fix.
5. **Map tools to a matrix.** Fill the Decision Checklist table for a second hypothetical app (a public marketing site, a fintech API) and justify each include/skip decision.
