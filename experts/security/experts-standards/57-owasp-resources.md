# OWASP Resources Map

> **Category**: experts-standards · **Stack**: Cross · **OWASP/CWE**: OWASP Top 10 (2025), OWASP API Top 10 (2023), OWASP Top 10 for LLM Apps (2025), ASVS 5.0, CWE-1344 (ASVS mapping) · **Severity**: Medium · **Investing-relevance**: ASVS + the three Top 10 lists are the checklist backbone for auditing the Next.js/Worker/Supabase stack; Dependency-Check and ZAP slot straight into CI for the investing repos.

## Profile

### What It Is

OWASP (the Open Worldwide Application Security Project) is a non-profit that publishes the most widely used, vendor-neutral, free application-security guidance in the industry. It is a *catalogue of projects*, not a single document — and the common mistake is to know "OWASP Top 10" and nothing else. This file is a map: what each major project is, when to reach for it, and how the pieces fit together.

The projects fall into four buckets:

- **Awareness / risk lists** — Top 10 (Web), API Security Top 10, Top 10 for LLM Applications. These tell you *what tends to go wrong*. They are awareness documents, not standards — you do not "comply" with a Top 10.
- **Verification standards** — ASVS (the testable requirements catalogue) and WSTG (how to test for them). These are what you actually audit and pen-test against.
- **Guidance / how-to** — Cheat Sheet Series (concrete, code-level fixes) and SAMM (organizational maturity).
- **Tools / training** — Dependency-Check and ZAP (run in CI/CD), Juice Shop and WebGoat (deliberately vulnerable apps for learning and tool-tuning).

### Why It Matters (impact / blast radius)

OWASP is the lingua franca of appsec. Bug-bounty reports, pen-test findings, compliance frameworks (PCI-DSS references it), and security tooling all speak in OWASP terms. If your team cannot map a finding to "this is A01 / API1 / ASVS V8.3," your remediation conversations are slower and your coverage has blind spots.

Concretely: a Top 10 gives you the *80/20* of what to prevent; ASVS gives you a *complete* checklist so you stop at the right depth for your risk tier; the Cheat Sheets give you the *exact* fix so you don't reinvent a CSP or a password-storage scheme (and get it wrong). Skipping the catalogue means re-deriving security knowledge that 30,000 contributors already wrote down for free.

The blast radius of *not* using it is silent under-coverage: a team that only knows the Top 10 will ship code with no logging strategy, no inventory of endpoints, and no resource-consumption limits, because those categories are easy to read past.

### Where It Appears (affected stacks/components)

OWASP resources are cross-stack by design. For the *investing* stack the mapping is:

- **Next.js 15 frontend / middleware** → Top 10 Web 2025 (A01 access control, A02 misconfig, A07 auth), ASVS V3 (session), V4 (access control), Cheat Sheets for CSP and auth.
- **Cloudflare Workers + Hono API** → API Security Top 10 (BOLA, BFLA, unrestricted resource consumption — the un-rate-limited POST endpoints), WSTG for endpoint testing, ZAP for DAST.
- **Supabase / Postgres RLS** → API Top 10 (BOLA/BOPLA map to RLS gaps), ASVS V4 access control.
- **Python CLI** → Dependency-Check / Cheat Sheets for dependency and secrets handling.
- **Any LLM feature** (analysis summaries, agentic tooling) → Top 10 for LLM Applications.

### Key References (OWASP/CWE/CVE IDs)

- OWASP Top 10 Web (2025): https://owasp.org/Top10/2025/
- OWASP API Security Top 10 (2023): https://owasp.org/API-Security/editions/2023/en/0x11-t10/
- OWASP Top 10 for LLM Applications (2025): https://genai.owasp.org/llm-top-10/
- OWASP ASVS 5.0 (May 2025): https://owasp.org/www-project-application-security-verification-standard/
- OWASP Cheat Sheet Series: https://cheatsheetseries.owasp.org/
- OWASP WSTG: https://owasp.org/www-project-web-security-testing-guide/
- OWASP SAMM: https://owaspsamm.org/
- CWE = MITRE weakness taxonomy that the OWASP lists map into (see file 58, the standards/frameworks reference).

## Attack Surface & Techniques

Note: this is a *meta* file — the "attack surface" here is the gap between what OWASP documents and what teams actually use. The techniques section is therefore "how each project covers the real attack surface," not a single vuln class.

### Attack Vectors

What each list covers, current editions:

**OWASP Top 10 — Web (2025 edition; the current published, authoritative Web list, superseding 2021 — https://owasp.org/Top10/2025/):**

- A01 Broken Access Control (now absorbs SSRF) · A02 Security Misconfiguration · A03 Software Supply Chain Failures (broadened from the old "Vulnerable & Outdated Components") · A04 Cryptographic Failures · A05 Injection · A06 Insecure Design · A07 Authentication Failures · A08 Software or Data Integrity Failures · A09 Security Logging & Alerting Failures · A10 Mishandling of Exceptional Conditions (new).
- Note vs the prior 2021 edition: A02 (Misconfiguration) and A03 (Supply Chain) moved up, the standalone A10 SSRF category folded into A01, and A10 Mishandling of Exceptional Conditions is brand new — so always re-state the year when citing a category number.

**OWASP API Security Top 10 (2023 — current):**

- API1 Broken Object Level Authorization (BOLA) · API2 Broken Authentication · API3 Broken Object Property Level Authorization (BOPLA) · API4 Unrestricted Resource Consumption · API5 Broken Function Level Authorization (BFLA) · API6 Unrestricted Access to Sensitive Business Flows · API7 SSRF · API8 Security Misconfiguration · API9 Improper Inventory Management · API10 Unsafe Consumption of APIs. (Detail in file 34.)

**OWASP Top 10 for LLM Applications (2025 — under the OWASP Gen AI Security Project):**

- LLM01 Prompt Injection · LLM02 Sensitive Information Disclosure · LLM03 Supply Chain · LLM04 Data & Model Poisoning · LLM05 Improper Output Handling · LLM06 Excessive Agency · LLM07 System Prompt Leakage · LLM08 Vector & Embedding Weaknesses · LLM09 Misinformation · LLM10 Unbounded Consumption. (Detail in file 50.)

The verification and tooling projects that *exercise* this surface:

- **ASVS 5.0** — released May 2025 (Global AppSec Barcelona); ~350 testable requirements across 17 chapters; supersedes 4.0.3. Three verification levels: **L1** (baseline, black-box testable), **L2** (most apps, standard target), **L3** (high-value / high-assurance). Each requirement is a single assertion you can pass/fail.
- **WSTG (Web Security Testing Guide)** — the procedural counterpart: *how* to test for each weakness, organized by category (information gathering, authentication, session, input validation, etc.) with a stable WSTG-xxxx-NN ID per test.
- **SAMM (Software Assurance Maturity Model)** — measures and improves your *program*, not your app: five business functions (Governance, Design, Implementation, Verification, Operations), three maturity levels each.
- **Cheat Sheet Series** — ~90 focused, code-level how-to documents (Password Storage, CSP, SQL Injection Prevention, JWT, Authentication, etc.). This is where you go for the *actual fix*.

### Real-World Examples / CVEs

OWASP categories are not abstract — they are how high-profile incidents are classified:

- **CVE-2021-44228 (Log4Shell)** — Apache Log4j2 JNDI RCE; affected 2.0-beta9 → 2.14.1, fully fixed in **2.17.1** (2.15.0/2.16.0/2.17.0 were partial; related CVE-2021-45046, CVE-2021-45105). Classifies as **A03:2025 Software Supply Chain Failures** (the 2021 "A06 Vulnerable & Outdated Components" was broadened into this 2025 category) — exactly the category OWASP Dependency-Check exists to catch.
- **CVE-2024-3094 (XZ Utils backdoor)** — liblzma SSH-adjacent RCE supply-chain attack; affected **5.6.0 and 5.6.1**; CVSS 10.0; discovered by Andres Freund (Mar 2024). Maps to **A03:2025 Software Supply Chain Failures** (a compromised build/distribution pipeline — and LLM03 / supply-chain thinking generally; under the 2021 list it was framed as A08 Software & Data Integrity Failures).
- **BOLA / IDOR breaches** (the Top API risk year over year) — iterate an object ID, walk the dataset. This is **API1**, and OWASP's framing is why pen-testers test it first.

These are useful precisely because everyone — auditors, insurers, the press — already labels them in OWASP terms.

### Threat Model (who, what, severity)

- **Who:** the consumers of OWASP are *your own team and auditors*; the implicit adversary is anyone exploiting a category you failed to cover.
- **What:** the realistic failure is **partial coverage** — using the Top 10 as if it were exhaustive. The Top 10 is the *most common* risks, not *all* risks; ASVS is the exhaustive list.
- **Severity (of mis-use):** Medium. Not using OWASP well rarely *causes* a single critical bug, but it systematically widens your blind spots, which is where the criticals hide. The tools (ZAP, Dependency-Check) directly reduce real Critical/High exposure when wired into CI.

## Mitigations

Here "mitigation" = how to *use the catalogue correctly* so it actually reduces risk.

### Primary Defenses

- [ ] Pick **ASVS as your standard** (choose L1 or L2 by risk tier), and use the relevant **Top 10** as the awareness/triage lens — not the other way around.
- [ ] Wire **OWASP Dependency-Check** (or an equivalent SCA) into CI to fail builds on known-vulnerable dependencies (covers A03:2025 Software Supply Chain Failures, the 2021 "A06").
- [ ] Run **OWASP ZAP** as a DAST stage against a deployed preview environment (baseline scan in CI, full active scan on a schedule).
- [ ] Adopt the relevant **Cheat Sheets** as the canonical "how we fix X" — link them in PR templates and ADRs instead of ad-hoc fixes.
- [ ] Use **WSTG** to write your pen-test / security-review checklist so coverage is systematic, not vibes-based.
- [ ] Track **all three Top 10 lists** if you ship web + API + LLM features (the investing stack ships all three).
- [ ] Always cite the **edition/version** (Top 10 2025, API 2023, LLM 2025, ASVS 5.0) — editions change category numbering (the 2025 Web list renumbered several categories and added a new A10).

### Secure Code Patterns

The most common real-world integration: SCA in CI. Bad version pins a tool to nothing and never blocks; good version fails the build on real CVEs.

GitHub Actions — OWASP Dependency-Check as a blocking gate:

```yaml
# BAD — runs the scan but never fails the build; report is ignored, A03 supply-chain risk ships freely
- name: Dependency scan
  run: dependency-check --scan . --format JSON || true   # BAD: `|| true` swallows findings
```

```yaml
# GOOD — fails CI when a dependency has a CVSS >= 7 vuln; report uploaded for triage
- name: OWASP Dependency-Check
  uses: dependency-check/Dependency-Check_Action@main
  with:
    project: investing-api
    path: .
    format: SARIF
    args: >-
      --failOnCVSS 7
      --enableExperimental
- name: Upload results
  uses: github/codeql-action/upload-sarif@v3
  with:
    sarif_file: reports/dependency-check-report.sarif
```

ZAP baseline scan against a Cloudflare preview deployment (TypeScript-adjacent CI, but the pattern is language-agnostic):

```yaml
# GOOD — DAST against the deployed preview URL, with a tuned rules file to manage false positives
- name: ZAP Baseline Scan
  uses: zaproxy/action-baseline@v0.12.0
  with:
    target: ${{ steps.deploy.outputs.preview_url }}
    rules_file_name: .zap/rules.tsv   # tune noisy alerts here, do not disable globally
    fail_action: true                  # GOOD: a new High finding blocks the merge
```

Mapping a finding to ASVS in code review — keep the reference explicit:

```ts
// GOOD — security-relevant fix annotated with the standard it satisfies, so reviewers can verify coverage
// ASVS 5.0 V4 (Access Control): authorization is enforced server-side, not by hiding the route.
// OWASP API Top 10: API5 (BFLA). Cheat Sheet: Authorization_Cheat_Sheet.
export async function regenerate(req: Request, env: Env) {
  if (!isAuthorized(req, env)) return new Response("Forbidden", { status: 403 });
  // ...
}
```

### Defense in Depth

No single OWASP project is sufficient alone; layer them:

1. **SAMM** sets program-level expectations (do we even *do* threat modeling?).
2. **ASVS** defines per-app requirements at the chosen level.
3. **Top 10 lists** keep the team's mental model current on what's hot.
4. **Cheat Sheets** provide the implementation.
5. **WSTG + ZAP + Dependency-Check** verify it shipped correctly.
6. **Juice Shop / WebGoat** train the humans and let you validate that your scanners actually catch what they claim.

### Detection & Monitoring

- Use **OWASP Dependency-Check** continuously (not once) — new CVEs land against already-shipped dependencies daily; schedule a nightly scan in addition to per-PR.
- Run **ZAP** automated scans on a schedule against staging; treat new alerts as regressions.
- Map your logging/alerting against **A09:2025 (Security Logging & Alerting Failures)** — the one Top 10 category that is itself about detection. If you can't detect an attack, you've failed A09 regardless of the rest.
- Use **Juice Shop** as a known-vulnerable target to verify your scanners and WAF rules detect the things they should before trusting them on production.

## How to Apply

### Decision Checklist

- **Need a checklist to audit/pen-test against?** → ASVS (pick L1/L2/L3 by risk) + WSTG for procedure.
- **Need to brief the team / triage findings?** → the matching Top 10 (Web / API / LLM).
- **Need the actual fix for a specific problem?** → Cheat Sheet Series.
- **Need to assess/improve the security *program*?** → SAMM.
- **Need to block vulnerable dependencies?** → Dependency-Check in CI.
- **Need automated dynamic testing?** → ZAP (baseline in CI, full scan scheduled).
- **Need to train people or validate tooling?** → Juice Shop (modern, JS) or WebGoat (Java, lesson-based).
- **Shipping LLM/agent features?** → Top 10 for LLM Applications + its companion guides under the Gen AI Security Project.

### Common Mistakes

1. **Treating the Top 10 as a complete checklist.** It is an awareness list of the *most common* risks. Use ASVS for completeness; the Top 10 will never mention dozens of requirements your app needs.
2. **Citing an edition that no longer exists or the wrong one.** Category numbers move between editions (A03 was "Injection" in 2021 but is "Software Supply Chain Failures" in 2025; SSRF was its own A10 in 2021 but folded into A01 in 2025). Always state the year/version.
3. **Confusing the three Top 10 lists.** Web, API, and LLM are *different* projects with different categories. An API team that audits against the Web list misses BOLA framing.
4. **Running ZAP/Dependency-Check but never failing the build** (the `|| true` anti-pattern). A scan whose findings are ignored is theater.
5. **Reading the Top 10 as a standard you "comply" with.** You comply with ASVS; you raise awareness with the Top 10.
6. **Ignoring A09 / logging** because it's not a flashy injection bug — it's the category that determines whether you ever find out you were breached.
7. **Practicing on Juice Shop on a network you don't own / unsandboxed** — it is *deliberately vulnerable*; run it locally or in an isolated container only.
8. **Still citing the 2021 Web Top 10 as current.** The **2025 edition is now the published, authoritative Web list** (https://owasp.org/Top10/2025/) and supersedes 2021 — using the old A01–A10 numbering (e.g., calling A03 "Injection" or treating SSRF as a standalone A10) is now out of date.

### Integration with Other Topics

- **58-standards-frameworks** — how OWASP categories map into the underlying CWE/CVE/CVSS taxonomy and the broader framework landscape (NIST CSF/SSDF, ISO 27001, CIS), and where OWASP fits among them.
- **59-security-researchers** — the people and bodies (MITRE, NVD, prominent researchers) behind the advisories and taxonomies the OWASP lists draw on.
- **34-owasp-api-top-10** — deep dive on the API Security Top 10 (BOLA/BFLA against the Worker endpoints).
- **50-owasp-llm-top-10** — deep dive on the LLM Top 10 for any AI features.
- **40-dependency-supply-chain** / **41-cicd-security** — where Dependency-Check and ZAP actually run.
- **11-security-headers-csp** — backed by the OWASP CSP / Secure Headers Cheat Sheets.
- **16-nextjs-middleware-authz** / **28-supabase-rls** — the access-control surfaces ASVS V4 and Top 10 A01 / API1 target in the investing stack.
- **52-securing-vibecoded-checklist** — uses ASVS/Top 10 framing as the audit baseline for AI-generated code.
- **53-sast-dast-tools** — WSTG and ZAP as the testing methodology source.

## Resources

### Essential Reading

- OWASP Top 10 (2025): https://owasp.org/Top10/2025/
- OWASP API Security Top 10 (2023): https://owasp.org/API-Security/editions/2023/en/0x11-t10/
- OWASP Top 10 for LLM Applications (2025): https://genai.owasp.org/llm-top-10/
- OWASP ASVS 5.0: https://owasp.org/www-project-application-security-verification-standard/
- OWASP Cheat Sheet Series: https://cheatsheetseries.owasp.org/
- OWASP Web Security Testing Guide (WSTG): https://owasp.org/www-project-web-security-testing-guide/
- OWASP SAMM: https://owaspsamm.org/

### Online Resources

- OWASP Dependency-Check: https://owasp.org/www-project-dependency-check/
- OWASP ZAP: https://www.zaproxy.org/
- OWASP Juice Shop: https://owasp.org/www-project-juice-shop/
- OWASP WebGoat: https://owasp.org/www-project-webgoat/
- OWASP Gen AI Security Project (LLM Top 10 home): https://genai.owasp.org/
- OWASP project inventory (full catalogue): https://owasp.org/projects/

### Practice Exercises

1. **Map one real finding three ways.** Take a recent pen-test/bug-bounty finding and label it with the correct Top 10 category, the matching ASVS requirement ID, and the relevant Cheat Sheet. If you can't, your team's coverage has a gap.
2. **Pick an ASVS level and gap-analyze.** Choose L1 (or L2) and walk the investing API's auth/access-control chapters; list every requirement you currently fail.
3. **Wire Dependency-Check into one repo** with `--failOnCVSS 7`, then deliberately pin a known-vulnerable version (e.g., an old Log4j-equivalent in a Java project) and confirm the build fails.
4. **Run ZAP baseline** against a Juice Shop instance, then against a preview deploy of the real app; compare the alert classes and tune a `rules.tsv`.
5. **Solve five Juice Shop challenges** spanning different Top 10 categories (one access-control, one injection, one auth) and write the ASVS requirement each one violates.
