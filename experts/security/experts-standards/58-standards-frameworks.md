# Security Standards & Frameworks

> **Category**: experts-standards · **Stack**: Cross · **OWASP/CWE**: NIST CSF 2.0, NIST SSDF SP 800-218 v1.1, ISO/IEC 27001:2022, CIS Controls v8.1, MITRE ATT&CK, CWE Top 25, CVSS v4.0, OWASP A05:2021 (Security Misconfiguration as the "no baseline" failure mode) · **Severity**: Medium · **Investing-relevance**: A solo / small-team project like investing has no formal compliance obligation today, but the moment it stores user portfolios, takes payment, or seeks a B2B customer, SOC 2 / PCI-DSS / GDPR questionnaires arrive — and the cheap move is to adopt a *subset* of CIS Controls and SSDF practices now (lockfiles, RLS, secrets hygiene, logging) so the eventual audit is a documentation exercise, not a rebuild.

## Profile

### What It Is

Security standards and frameworks are the shared vocabulary and checklists the industry uses to *organize* security work, *measure* it, and *prove* it to third parties. They are not attacks or defenses themselves — they are the scaffolding that tells you which attacks and defenses to care about, in what order, and how to demonstrate you handled them.

It helps to split them into four kinds, because people constantly confuse them:

- **Programmatic frameworks** — *how to run a security program*. NIST CSF 2.0 (Govern/Identify/Protect/Detect/Respond/Recover), ISO/IEC 27001:2022 (a certifiable ISMS), CIS Controls v8.1 (a prioritized list of 18 control families). These answer "are we doing the right *categories* of things?"
- **Practice / SDLC standards** — *how to build software securely*. NIST SSDF SP 800-218, OWASP SAMM. These answer "is our development lifecycle producing secure software?"
- **Configuration baselines** — *exact settings for a specific system*. CIS Benchmarks (e.g., the AWS Foundations Benchmark, the Kubernetes Benchmark). These answer "is *this server / cluster / cloud account* hardened?"
- **Identifiers & taxonomies** — *a common language for weaknesses, instances, severity, and adversary behavior*. CWE (weakness classes), CVE (specific public vulnerabilities), CVSS (severity score), MITRE ATT&CK (adversary tactics/techniques). These answer "what exactly are we talking about, and how bad is it?"

Then there are **compliance regimes** — PCI-DSS, SOC 2, GDPR — which are *obligations* imposed by card networks, customers, or law. They borrow heavily from the frameworks above but add audit, attestation, and legal teeth.

### Why It Matters (impact / blast radius)

Standards matter for three concrete, non-bureaucratic reasons:

1. **They prevent you from forgetting whole categories.** The reason CSF 2.0 added **Govern** as a first-class function in 2024 is that countless breaches trace to absent ownership, not absent tooling. A checklist is cheap insurance against the failure of imagination.
2. **They gate revenue.** Enterprise customers will not buy without a SOC 2 report; you cannot touch a card number without PCI-DSS scope; you cannot legally process EU personal data without a GDPR basis. The standard *is* the sales blocker. Adopting controls late, under deal pressure, is 10x the cost of adopting them early.
3. **They give incidents a shared language.** When a CVE drops, "CVSS 10.0, CWE-502 deserialization, ATT&CK T1190 exploit-public-facing-app" tells a responder more in one line than a paragraph of prose. Consistent identifiers are what make automation (SCA tools, SIEM rules, vuln management) possible.

Blast radius of *getting this wrong* is reputational and financial, not a single popped server: failed audits lose deals, GDPR fines scale to 4% of global turnover, and PCI non-compliance fines plus forced re-validation follow any card breach.

### Where It Appears (affected stacks/components)

- **Governance & policy docs** — risk register, access policy, incident response plan (ISO 27001 / CSF Govern).
- **The SDLC** — code review gates, dependency scanning, threat modeling, signed releases (SSDF, SAMM).
- **Infrastructure config** — every cloud account, container image, OS, and database benchmarked against CIS.
- **Vulnerability management** — the pipeline that ingests CVEs, scores them with CVSS, maps them to CWE classes, and tracks remediation SLAs.
- **Detection engineering** — SIEM/EDR rules mapped to MITRE ATT&CK technique IDs for coverage gap analysis.
- **The investing stack specifically** — Cloudflare account hardening (CIS cloud benchmark spirit), Supabase RLS and least-privilege keys (an access-control control in any framework), npm/pip lockfiles + SCA (SSDF PW.4 / supply-chain controls), and the absence of rate limiting and full request logging (gaps a SOC 2 readiness review would flag immediately).

### Key References (OWASP/CWE/CVE IDs)

- **NIST CSF 2.0** — https://www.nist.gov/cyberframework (Feb 2024; 6 functions, 22 categories, 106 subcategories).
- **NIST SSDF SP 800-218 v1.1** — https://csrc.nist.gov/pubs/sp/800/218/final (Feb 2022; AI profile is SP 800-218A).
- **CVSS v4.0** — https://www.first.org/cvss/v4.0/ (Nov 2023; supersedes v3.1).
- **CWE** — https://cwe.mitre.org (the annual **CWE Top 25 Most Dangerous Software Weaknesses** — verify the current edition before quoting specific ranks).
- **CVE / NVD** — https://nvd.nist.gov (specific instances, e.g., CVE-2021-44228 Log4Shell).
- **MITRE ATT&CK** — https://attack.mitre.org.
- **ISO/IEC 27001:2022** — current ISMS certification standard (purchasable from ISO; Annex A has 93 controls).
- **CIS Controls v8.1 (2024) & CIS Benchmarks** — https://www.cisecurity.org.

## Attack Surface & Techniques

This file is about *frameworks*, so the "attack surface" is really the **failure modes of misusing or ignoring them** — plus how attackers exploit the gaps standards exist to close.

### Attack Vectors

1. **No baseline at all** — undocumented, snowflake configuration. Nothing to audit against, so drift is invisible and every host is subtly different. This is the practical meaning of OWASP A05:2021 Security Misconfiguration.
2. **Checkbox compliance** — passing the audit while remaining insecure: the classic PCI "we encrypt at rest" that decrypts everything with one always-available key. The standard is satisfied; the threat is not.
3. **Scope gaming** — drawing the PCI/SOC 2 boundary to *exclude* the risky system. Works on the auditor, not on the attacker, who pivots from the "out of scope" box.
4. **Stale CVSS triage** — treating the base score as gospel. A CVSS 9.8 on an internal-only component with no exploit may be lower priority than a CVSS 6.5 on your edge auth path; ignoring environmental/threat metrics misallocates remediation.
5. **CWE/CVE confusion in tooling** — deduping by CVE only and missing the *class* (CWE) that recurs across many of your own files; or chasing CVEs in dependencies while ignoring the same weakness in first-party code.
6. **ATT&CK coverage theater** — claiming detection "coverage" of a technique because one narrow rule exists, while the realistic procedure variant sails through.

### Real-World Examples / CVEs

- **CVE-2021-44228 — Log4Shell (Dec 2021).** Apache Log4j2 JNDI lookup → remote code execution. Affected **2.0-beta9 through 2.14.1**; **2.15.0 / 2.16.0 / 2.17.0 were partial fixes** (related CVE-2021-45046, CVE-2021-45105) and the issue was **fully resolved in 2.17.1**. CVSS v3.1 **10.0**, CWE-502 (deserialization) / CWE-917 (expression-language injection). The canonical case for *why CVE/CVSS/CWE identifiers and an SBOM matter*: organizations that could answer "do we ship Log4j, and where?" patched in hours; everyone else spent weeks grepping. Maps to ATT&CK **T1190** (Exploit Public-Facing Application).
- **CVE-2024-3094 — XZ Utils backdoor (Mar 2024).** A malicious co-maintainer planted an obfuscated `sshd` RCE backdoor in `liblzma` release tarballs **5.6.0 and 5.6.1**; CVSS **10.0**, discovered by Andres Freund. Fixed in 5.6.2. The case study behind SSDF's emphasis on provenance and the supply-chain controls now appearing in every framework.
- **The recurring non-CVE example** — a company "SOC 2 compliant" on paper whose service-role database key is shared in plaintext across all engineers (no key rotation, no per-service scoping). No single CVE; a wholesale failure of the *access control* and *least privilege* controls every framework mandates. This is the shape most real small-team gaps take — including investing's `service_role` key usage and hardcoded `FRED_API_KEY` fallback.

### Threat Model (who, what, severity)

| Who | Goal | Technique against the *framework* gap | Severity |
| --- | --- | --- | --- |
| Opportunistic attacker | Mass exploitation | Hit a known CVE you never tracked (no vuln-mgmt process) | High |
| Targeted attacker | Lateral movement | Exploit the "out of scope" / un-benchmarked host | High |
| Insider / compromised laptop | Data exfil | Abuse over-privileged keys no least-privilege control caught | High |
| Regulator / card network | Penalty | GDPR/PCI finding after a breach | High (financial/legal) |
| Enterprise buyer | Risk transfer | SOC 2 questionnaire you cannot answer → lost deal | Medium (revenue) |

Inherent severity here is **Medium**: frameworks rarely cause the breach, but their absence removes the early-warning and the proof you needed.

## Mitigations

### Primary Defenses

- [ ] **Pick one programmatic framework as your spine.** For most startups: **NIST CSF 2.0** (free, function-oriented, maps to everything else). Pursue **ISO 27001** certification only when a customer requires it.
- [ ] **Adopt CIS Controls v8.1 Implementation Group 1 (IG1)** as your minimum viable security program — it is explicitly designed for small orgs and covers the high-leverage basics (inventory, secure config, access control, logging, backups).
- [ ] **Apply the relevant CIS Benchmark** to each platform you run (Cloudflare/AWS account, container base images, Postgres). Automate the check; do not do it by hand once.
- [ ] **Stand up vulnerability management with consistent identifiers.** Every finding gets a **CVE** (if public), a **CWE** class, and a **CVSS v4.0** score; remediation SLAs keyed to severity.
- [ ] **Embed SSDF practices in CI** — lockfiles + pinning, SCA on every PR, secret scanning, signed/provenanced releases, threat modeling on new features (SSDF PO/PS/PW/RV groups).
- [ ] **Map detections to MITRE ATT&CK** so you can see coverage gaps instead of counting alerts.
- [ ] **Know which compliance regime applies before you need it** (see the Decision Checklist) and pre-stage the evidence (logs, access reviews, policies).

### Secure Code Patterns

Frameworks become real when they show up as *automatable gates*, not PDFs. Encode a CVSS-aware vulnerability-management policy and a CIS-style config check in code.

A CVSS v4.0–aware triage helper (Python) — turning a raw score into an action with an SLA, instead of treating every "9.8" identically:

```python
# GOOD: severity drives a concrete, auditable remediation SLA.
# CVSS gives the score; *you* own the environmental context and the deadline.
from dataclasses import dataclass
from datetime import date, timedelta

# FIRST CVSS v4.0 qualitative bands
SLA_DAYS = {"CRITICAL": 1, "HIGH": 7, "MEDIUM": 30, "LOW": 90}

def band(score: float) -> str:
    if score >= 9.0: return "CRITICAL"
    if score >= 7.0: return "HIGH"
    if score >= 4.0: return "MEDIUM"
    if score > 0.0:  return "LOW"
    return "NONE"

@dataclass
class Finding:
    cve: str            # e.g. "CVE-2021-44228"
    cwe: str            # weakness class, e.g. "CWE-502"
    cvss_base: float    # vendor/NVD base score
    internet_facing: bool

    def due_date(self, found: date) -> date:
        sev = band(self.cvss_base)
        # Environmental adjustment: an edge-exposed CRITICAL is non-negotiable.
        if self.internet_facing and sev in ("HIGH", "MEDIUM"):
            sev = "CRITICAL" if sev == "HIGH" else "HIGH"
        return found + timedelta(days=SLA_DAYS[sev])
```

```python
# BAD: "we'll patch it eventually." No identifier, no score, no deadline.
# Nothing is auditable; nothing can be enforced in CI; Log4Shell sits for weeks.
def handle_vuln(description):
    print("found something:", description)  # untracked, unscored, unowned
```

A CIS-Benchmark-style assertion as an automated check (this is how a benchmark becomes a test, not a wiki page) — here the spirit of "deny by default, least privilege" expressed as a Supabase RLS policy:

```sql
-- GOOD: explicit, benchmarkable least-privilege control.
-- Anonymous users read picks ONLY through a public scan run; everything else denied.
alter table public.picks enable row level security;

create policy "anon reads picks of public scans only"
on public.picks for select to anon
using (
  exists (
    select 1 from public.scan_runs sr
    where sr.id = picks.scan_run_id
      and sr.is_public = true
  )
);
-- No INSERT/UPDATE/DELETE policy for anon => those are implicitly denied.
```

```sql
-- BAD: RLS off. There is no baseline, nothing to audit, nothing to assert.
-- A SOC 2 / CIS access-control review fails this on sight.
-- alter table public.picks disable row level security;  -- never ship this
```

### Defense in Depth

- **Framework on top of framework**: CSF for the program → CIS Controls for the prioritized "what" → CIS Benchmarks for the per-system "exact settings" → SSDF for the build pipeline. They nest; pick the layer you can act on now.
- **Identifiers everywhere**: tag tickets, alerts, and SBOM entries with CWE/CVE so cross-tool correlation is free.
- **Map, don't migrate**: keep your CSF profile and let mapping tables translate it into ISO 27001 Annex A or SOC 2 Trust Services Criteria when an auditor asks — don't maintain three parallel programs.
- **IG1 floor, raise over time**: implement CIS IG1 fully before touching IG2/IG3; a complete cheap layer beats a partial expensive one.

### Detection & Monitoring

- **Coverage matrix vs. ATT&CK**: build (or use the open-source ATT&CK Navigator) a heat map of which techniques your logging/EDR can actually catch; the white space is your detection backlog.
- **CVE feed automation**: subscribe your SBOM to **OSV.dev** / the GitHub Advisory Database so a new CVE against a shipped dependency opens a ticket automatically (the Log4Shell lesson).
- **Config drift alarms**: re-run CIS Benchmark checks on a schedule; alert on regressions, not just at provisioning time.
- **Audit-evidence as telemetry**: access reviews, key rotations, and policy acknowledgments should emit events you can later hand an auditor — collected continuously, not reconstructed the week before.

## How to Apply

### Decision Checklist

Use this to decide *which* standard actually applies — the most common real question:

- **Do you (or a processor on your behalf) store, process, or transmit cardholder data?** → **PCI-DSS** is mandatory. Cheapest path: don't touch the PAN — use Stripe/Checkout so the card data never enters your scope.
- **Do enterprise customers ask for your security posture before buying?** → **SOC 2** (Type II is what they actually want). It is an *attestation* by an auditor, not a certification; Trust Services Criteria (Security is mandatory; Availability/Confidentiality/Processing Integrity/Privacy optional).
- **Do you process personal data of people in the EU/UK (even just emails, even just analytics)?** → **GDPR** (and UK GDPR) apply regardless of where you're based. Establish a lawful basis, honor data-subject rights, breach-notify within 72 hours.
- **Do you sell into regulated industries / EU enterprises / governments?** → they'll often demand **ISO 27001** certification. Budget months and external auditor cost.
- **None of the above, just want to be genuinely secure and audit-ready?** → start with **NIST CSF 2.0 + CIS Controls IG1 + SSDF in CI**. Free, mappable later, and exactly what an early-stage investing app should do.
- **Scoring a specific vulnerability?** → **CVSS v4.0** for severity, **CWE** for the class, **CVE** for the instance, **ATT&CK** for how an adversary would use it.

### Common Mistakes

1. **Confusing the four kinds.** Calling CVSS a "framework," or expecting ISO 27001 to tell you a specific firewall rule. Frameworks set the *what*; benchmarks set the *settings*; identifiers describe *findings*.
2. **Chasing certification before doing the work.** ISO/SOC 2 attest that your controls exist and operate — buying the badge without the controls is fraud that the audit (Type II especially) is designed to catch.
3. **Treating the CVSS base score as the priority.** Ignoring environmental/threat context over- and under-prioritizes; an internet-facing path beats a higher score buried internally.
4. **Deduping findings by CVE and missing the CWE pattern.** If three CVEs are all CWE-89, your problem is "we don't parameterize queries," not three unrelated patches.
5. **Scoping compliance to dodge the risky system.** Auditors may accept it; attackers pivot through the excluded box and the breach is in scope no matter what the paperwork said.
6. **Adopting all of CIS IG1/IG2/IG3 at once and finishing none.** A complete IG1 is worth more than a half-built IG3.
7. **Forgetting GDPR applies to *you*.** "We're a US/solo project" is not an exemption if EU residents' data flows in. Analytics, waitlist emails, and OAuth profiles all count.

### Integration with Other Topics

- **52-securing-vibecoded-checklist** — that checklist is, in effect, a tiny project-specific framework; this file explains the industry standards it derives from.
- **40-dependency-supply-chain** & **41-cicd-security** — the SSDF supply-chain and provenance practices, and the CVE/SBOM machinery (Log4Shell, XZ) live there.
- **28-supabase-rls** — the least-privilege/access-control controls every framework requires, expressed as Postgres policy.
- **16-nextjs-middleware-authz** & **11-security-headers-csp** — concrete CIS-Benchmark-style hardening for the web tier.
- **39-secrets-management** — key rotation and least-privilege key scoping (the SOC 2 / PCI access-control evidence you'll be asked for).
- **53-sast-dast-tools** & **54-/55- testing-monitoring-response** — where CVSS scoring, ATT&CK-mapped detection, and audit telemetry actually get implemented.
- **01-06 foundations** — the threat-modeling and least-privilege principles these frameworks codify.

## Resources

### Essential Reading

- **NIST CSF 2.0** (NIST, 2024) — the reference profile and the six functions; start with the Quick Start Guides for small business.
- **NIST SSDF SP 800-218 v1.1** — the secure-software-development practices, group by group (PO/PS/PW/RV); pair with **SP 800-218A** for AI.
- **CIS Controls v8.1 & the Implementation Groups** — the single most actionable prioritized list for a small team; do IG1 end to end.
- **FIRST CVSS v4.0 Specification & User Guide** — how to score, and crucially how to use the Environmental/Threat metrics most people skip.
- **MITRE ATT&CK** — read the tactics narrative, then use ATT&CK Navigator for coverage mapping.
- **ISO/IEC 27001:2022 + Annex A** — only when certification is on the table; budget for the standard purchase and an external auditor.

### Online Resources

- https://www.nist.gov/cyberframework — CSF 2.0 hub and reference tool.
- https://csrc.nist.gov/pubs/sp/800/218/final — SSDF.
- https://www.cisecurity.org — CIS Controls + downloadable Benchmarks.
- https://www.first.org/cvss/v4.0/ — CVSS v4.0 calculator and spec.
- https://cwe.mitre.org and https://attack.mitre.org — weakness taxonomy and adversary knowledge base.
- https://nvd.nist.gov and https://osv.dev — CVE data and machine-readable advisories.

### Practice Exercises

1. **Map one feature to CSF 2.0.** Take investing's `POST /api/regenerate` endpoint and place its controls into Identify/Protect/Detect/Respond/Recover. The empty cells (no rate limiting, no request logging) are your backlog.
2. **Score a real CVE with CVSS v4.0.** Re-score CVE-2021-44228 for *your* environment using the Environmental and Threat metric groups; justify why your adjusted score differs from the NVD 10.0.
3. **Run a CIS Benchmark check.** Pick your Cloudflare account or a container base image, find the relevant benchmark section, and automate one assertion (e.g., "no plaintext secrets in env exposed to the client" → verify only `NEXT_PUBLIC_*` are public).
4. **Build a CWE pattern report.** Group your last 20 SAST/SCA findings by CWE and identify the top class; fix the *pattern*, not just the instances.
5. **Draft an ATT&CK coverage heat map.** List the techniques an attacker would use against your edge auth path (start with T1190) and mark which you can currently detect.
6. **Answer a SOC 2 questionnaire cold.** Take a public sample SOC 2 / vendor security questionnaire and try to answer it for investing today — every "no" is a prioritized task.
