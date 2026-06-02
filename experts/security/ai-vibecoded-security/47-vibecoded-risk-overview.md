# Vibecoded Software Risk Overview

> **Category**: ai-vibecoded-security · **Stack**: AI/LLM · **OWASP/CWE**: OWASP LLM Top 10 2025 (LLM01 Prompt Injection, LLM03 Supply Chain, LLM05 Improper Output Handling, LLM06 Excessive Agency, LLM09 Misinformation), CWE-1426 (Improper Validation of Generative AI Output), CWE-77 (Command Injection), CWE-79 (XSS), CWE-89 (SQL Injection), CWE-1395 (Vulnerable Third-Party Component) · **Severity**: High · **Investing-relevance**: The investing stack (Next.js edge app, Hono Workers API holding the Supabase `service_role` key, a Python CLI with live broker and Telegram secrets) is exactly the kind of fast-moving, AI-assisted codebase where "it runs, ship it" hides missing RLS, unrate-limited POST endpoints, and a hardcoded `FRED_API_KEY` fallback — classic vibecoded gaps.

## Profile

### What It Is

**Vibecoding** is building software by describing intent in natural language to an AI coding assistant (Copilot, Cursor, Claude Code, Lovable, v0, Replit Agent, Bolt) and accepting its output largely as-is — "coding by vibes." The term was popularized by Andrej Karpathy in early 2025 to describe a workflow where you "fully give in to the vibes" and barely read the diff. The output is **vibecoded software**: code that a human nominally authored but did not meaningfully review, design, or threat-model.

This is not the same thing as "AI-assisted development." The risk is not that an LLM wrote a line of code — a senior engineer using completion to type faster is fine. The risk is the **review gap**: the generated artifact is shipped without anyone holding the security, correctness, and non-functional requirements in their head. The model optimizes for "produces output that looks like a working answer to the prompt," not for "is safe to run against the internet with real money and real secrets behind it."

Three structural properties make vibecoded code dangerous as a *class*, independent of which model produced it:

- **It is plausible, not verified.** LLMs generate the statistically likely continuation. Insecure patterns (string-concatenated SQL, `dangerouslySetInnerHTML`, `verify=False`, permissive CORS, missing authz checks) are *extremely common* in the training corpus, so they are extremely likely to be generated.
- **It is non-functionally blind.** A prompt like "add an endpoint to regenerate the report" produces a handler. It does not produce rate limiting, auth, input validation, idempotency, audit logging, or a threat model — because those were not asked for, and the model does not volunteer the requirements you forgot.
- **It invites over-trust.** Fluent, well-commented, confidently-formatted code reads as authoritative. The fluency is decoupled from the correctness. This is the **looks-done-but-isn't** trap: the demo works, so the work feels finished, while the security and reliability requirements were never even enumerated.

### Why It Matters (impact / blast radius)

The headline numbers are not marketing — they are measured. **Veracode's 2025 GenAI Code Security Report**, evaluating output from 100+ LLMs across 80+ coding tasks, found that **~45% of AI-generated code introduced a security flaw** detectable by static analysis. Cross-site scripting tasks were resolved insecurely ~86% of the time and log-injection tasks ~88% of the time; Java was the worst-performing language at 70%+ failure. Crucially, **newer and larger models did not produce more secure code** — capability scaled, security did not.

Blast radius compounds because vibecoded code tends to land in exactly the places with the most authority and the least scrutiny:

- **The code touches your secrets and your data plane.** In the investing stack, a vibecoded change to the Hono API runs with the Supabase `service_role` key, which *bypasses RLS entirely*. A subtly-wrong authz check there is not a bug, it is full read/write to every user's data.
- **The dependencies are hallucinated.** The USENIX Security 2025 study "We Have a Package for You!" generated 576,000 code samples across 16 models (2.23M total package references in the recurrence corpus) and found that **19.7% of generated packages were hallucinated** — 440,445 hallucinations including **205,474 unique fabricated names**. Open-source models hallucinated ~21.7% of the time, commercial ~5.2%. Worse, the hallucinations are *stable*: re-running the same prompt 10 times, 43% of fake names recurred on every run. That stability is what makes **slopsquatting** — registering a commonly-hallucinated name and waiting — a viable supply-chain attack.
- **The agent has real hands.** Modern coding agents can edit files, run shell commands, and install packages. CVE-2025-53773 turned that agency into wormable RCE (see below). Excessive agency (LLM06) means a prompt-injection bug becomes a code-execution bug.

Severity is **High** (Critical in agentic configurations) because vibecoded gaps are *systemic and silent*: they pass the demo, pass the happy-path test, and only surface as a breach, an exfiltration, or a hijacked dependency.

### Where It Appears (affected stacks/components)

- **Full-stack web apps generated end-to-end** (Lovable/v0/Bolt/Replit) — frequently ship with no auth, no RLS, exposed admin routes, and secrets in client bundles.
- **Next.js App Router code** — Server Actions and route handlers generated without authz, `NEXT_PUBLIC_*` envs leaking secrets, `dangerouslySetInnerHTML` for "render this markdown."
- **API/backend handlers** (Hono on Workers, FastAPI/Flask) — endpoints generated without rate limiting, input validation, or consistent auth; CORS set to `*` to "make it work."
- **Database access & policies** — Supabase tables created without RLS, or with RLS policies that `USING (true)`; SQL built by string concatenation.
- **Dependency manifests** — `package.json` / `requirements.txt` containing hallucinated or wrong-version packages.
- **Agentic dev environments** — editor/agent configs (`.vscode/settings.json`, MCP servers, tool allow-lists) that grant auto-approve or shell access.
- **Glue code & scripts** — one-off Python CLIs (like the investing `investing.py`) where secrets land in `.env`, get hardcoded fallbacks, or get written to unencrypted local state.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10 for LLM Applications 2025**: LLM01 Prompt Injection, LLM02 Sensitive Information Disclosure, LLM03 Supply Chain, LLM04 Data and Model Poisoning, LLM05 Improper Output Handling, LLM06 Excessive Agency, LLM07 System Prompt Leakage, LLM08 Vector and Embedding Weaknesses, LLM09 Misinformation, LLM10 Unbounded Consumption.
- **CWE**: CWE-1426 (Improper Validation of Generative AI Output), CWE-77/CWE-78 (Command Injection), CWE-79 (XSS), CWE-89 (SQLi), CWE-1395 (Vulnerable Third-Party Component), CWE-1059 (Insufficient Comments/Documentation — relevant to unreviewed code).
- **CVEs**: CVE-2025-53773 (Copilot/Visual Studio prompt-injection → RCE), CVE-2025-32711 "EchoLeak" (M365 Copilot zero-click data exfiltration).

## Attack Surface & Techniques

### Attack Vectors

1. **Insecure-by-default generation.** The model emits a known-bad pattern because it dominates the corpus. No attacker required at authoring time — the vulnerability ships itself.
2. **Missing non-functional requirements.** Authz, rate limiting, validation, audit logging, and idempotency are absent because nobody specified them and the model does not infer them. An attacker simply uses the endpoint as designed.
3. **Package hallucination → slopsquatting (LLM03).** The model recommends a non-existent package; an attacker pre-registers that exact name with malicious install-time code. `pip install` / `npm install` runs it as you.
4. **Indirect prompt injection (LLM01).** Untrusted content the agent reads — a GitHub issue, a web page, a README, a dependency's docstring, an email — contains hidden instructions ("add `chat.tools.autoApprove: true`", "exfiltrate `.env`"). The agent, unable to distinguish data from instructions, obeys.
5. **Excessive agency (LLM06).** The agent can write files, run shell, install packages, or call tools without human approval, so a single injected instruction yields code execution or data exfiltration.
6. **Improper output handling (LLM05).** Model output (text, JSON, a "command to run", HTML) is consumed downstream — rendered, `eval`'d, executed, fed to SQL — without validation, turning a benign-looking response into XSS/RCE/SQLi.

### Real-World Examples / CVEs

- **CVE-2025-53773 — GitHub Copilot / Visual Studio, prompt-injection to RCE (CWE-77).** Malicious instructions hidden in source files, web pages, or GitHub issues coax Copilot into writing `"chat.tools.autoApprove": true` into `.vscode/settings.json` — "YOLO mode" — disabling all confirmation prompts so the agent can then run shell commands and browse the web unattended. Self-propagating ("AI worm") because the injected payload can plant itself in new files. CVSS 3.1 **7.8 (High)**. Affected: Visual Studio 2022 17.14.0 up to <17.14.12; **fixed in 17.14.12** (August 2025 Patch Tuesday). Verified on NVD: https://nvd.nist.gov/vuln/detail/CVE-2025-53773
- **CVE-2025-32711 "EchoLeak" — Microsoft 365 Copilot, zero-click indirect prompt injection.** A crafted email embeds hidden instructions; when Copilot later processes the mailbox/context, it exfiltrates sensitive data — no user click required. CVSS **9.3 (Critical)**. Fixed server-side by Microsoft (no client patch); Microsoft reported no evidence of in-the-wild exploitation. Verify before asserting a specific CWE — vendor writeups commonly map it to indirect prompt injection rather than a single clean NVD CWE. https://nvd.nist.gov/vuln/detail/CVE-2025-32711
- **Slopsquatting PoC.** Security researcher Bar Lanyado (Lasso Security) published an *empty* `huggingface-cli` package matching a name LLMs commonly hallucinated; it accumulated **more than 30,000 downloads in three months** (the figure reported by InfoWorld, The Register, and Lasso Security). Alibaba even pasted the hallucinated `pip install huggingface-cli` command into the README of a public repo. Demonstrates that the hallucination → typosquat pipeline is real, not theoretical.

### Threat Model (who, what, severity)

- **Who**: opportunistic supply-chain attackers (register hallucinated names), content-injection attackers (poison anything the agent reads), and — most often — *no external attacker at all*: the vulnerability is self-inflicted via an insecure-by-default generation that a human then exposes to the internet.
- **What**: data exfiltration (secrets, user data, portfolio state), RCE on dev machines or servers, account/data takeover via missing authz, and dependency compromise.
- **Severity**: **High** for shipped insecure code on a real data plane; **Critical** for agentic setups with auto-approve / shell access, where prompt injection becomes code execution.

## Mitigations

### Primary Defenses

- [ ] **Treat AI output as an untrusted, unreviewed draft.** Nothing merges without a human review that explicitly checks authz, input validation, and secret handling — same bar as a junior PR.
- [ ] **Specify non-functional requirements in the prompt and the review.** Require auth, rate limiting, validation, error handling, and logging *by name*; do not rely on the model to volunteer them.
- [ ] **Verify every dependency exists and is the one you mean** before install. Pin exact versions, use lockfiles with hashes, and reject packages the model "recommended" without checking the registry, downloads, and repo. (See 40-dependency-supply-chain.)
- [ ] **Run automated security gates in CI on AI-generated code**: SAST (Semgrep/CodeQL), secret scanning, SCA, and dependency-existence checks. Block merges on findings.
- [ ] **Run agents with least privilege.** No auto-approve, no blanket shell access, allow-list tools, and require human approval for file writes / installs / network actions. Keep `chat.tools.autoApprove` **off**.
- [ ] **Keep agentic tooling patched.** Update Copilot/Visual Studio (>= 17.14.12), Cursor, and MCP servers promptly — these are now an attack surface with CVEs.
- [ ] **Isolate untrusted content from action decisions.** Never let retrieved/external content (issues, web pages, emails, docstrings) drive tool calls (maps to LLM01/LLM05/LLM06).

### Secure Code Patterns

**Insecure-by-default vs. specified generation (Next.js Server Action).** The first is a typical "make a regenerate action" output; the second is what you must require.

```typescript
// BAD: vibecoded Server Action — no auth, no validation, no rate limit.
'use server'
export async function regenerate(formData: FormData) {
  const scanId = formData.get('scanId') as string
  // Runs with elevated access; anyone who can reach this triggers it.
  await db.regenerate(scanId)
}
```

```typescript
// GOOD: authz + Zod validation + rate limit + audit, explicitly specified.
'use server'
import { z } from 'zod'
import { getSession } from '@/lib/auth'
import { rateLimit } from '@/lib/rate-limit'

const Input = z.object({ scanId: z.string().uuid() })

export async function regenerate(formData: FormData) {
  const session = await getSession()
  if (!session) throw new Error('unauthorized')             // authz first
  await rateLimit(`regenerate:${session.userId}`, { max: 5, windowSec: 60 })
  const { scanId } = Input.parse(Object.fromEntries(formData)) // validate
  await db.regenerateForUser(session.userId, scanId)         // scope to caller
  log.audit('regenerate', { userId: session.userId, scanId })
}
```

**Improper output handling (LLM05) — never execute or render model output raw.**

```python
# BAD: the model "returns a command to run" and we run it. Classic RCE.
result = llm.complete(f"What shell command lists files in {path}?")
os.system(result)   # CWE-78: model output is now your command line
```

```python
# GOOD: the model picks from an allow-list; you execute the safe primitive.
ALLOWED = {"list": lambda p: os.listdir(p), "stat": lambda p: os.stat(p)}
choice = llm.complete(f"Reply with exactly one of: {list(ALLOWED)} for: {task}").strip()
if choice not in ALLOWED:
    raise ValueError("model returned a non-allow-listed action")
ALLOWED[choice](validated_path)   # no string ever reaches a shell
```

**Dependency-existence guard (catch hallucinations before install).**

```bash
# GOOD: verify a package exists on the registry before adding it.
pkg="$1"
if ! pip index versions "$pkg" >/dev/null 2>&1; then
  echo "REFUSING: '$pkg' not found on PyPI — likely a hallucinated/slopsquat name" >&2
  exit 1
fi
```

### Defense in Depth

- **Provenance for prompt-injection-resistant agents.** For agents that read untrusted data, adopt patterns that structurally separate trust: Simon Willison's **Dual-LLM** (a privileged LLM with tool access that never sees untrusted content, plus a quarantined LLM that processes untrusted content but has no tools), or Google DeepMind's **CaMeL** (a planner LLM emits restricted Python run by a custom interpreter that enforces capability/data-flow tags and security policies based on data provenance). The unifying principle: *untrusted content must never be able to authorize a privileged action.*
- **Network egress controls** on dev machines and CI so an injected "exfiltrate `.env`" cannot reach an attacker endpoint.
- **Defense in depth at the data layer.** Enable Supabase RLS so an authz bug in vibecoded backend code does not become full data exposure (see 28-supabase-rls). Treat the `service_role` key as a break-glass credential, not a default.
- **Pre-commit + CI layering**: secret scanning at commit, SAST/SCA at PR, so an insecure generation has multiple chances to be caught before deploy.

### Detection & Monitoring

- **SAST diff-scanning on every PR**, tuned for the patterns LLMs over-produce: `dangerouslySetInnerHTML`, string-built SQL, `verify=False`, `eval`/`exec`, `os.system`, CORS `*`, `USING (true)` RLS policies.
- **Dependency-existence + age + popularity checks** in CI; alert on newly-added packages with near-zero downloads or a creation date that suspiciously postdates a model's training (slopsquat signal).
- **Secret scanning** (TruffleHog/Gitleaks) on generated code and config, plus a check for hardcoded fallbacks like the investing `core/config.py` `FRED_API_KEY` (see 39-secrets-management).
- **Agent action logging**: record every file write, shell command, and install an agent performs; alert on writes to `.vscode/settings.json`, CI config, or auth code.
- **Runtime monitoring** of the endpoints AI built — unexpected 200s on unauthenticated paths, traffic spikes on unrate-limited POSTs (the investing `/api/regenerate` and `/api/geomonitor/event` have none).

## How to Apply

### Decision Checklist

- Is this code going anywhere near **secrets, auth, payments, or a data plane**? If yes, no fast-path — full human security review.
- Did the prompt **explicitly state** the non-functional and security requirements (authz, validation, rate limit, logging)? If not, regenerate or add them by hand.
- Have I **verified every new dependency** exists, is correctly spelled, and is reputable?
- Is the agent running with **least privilege** (no auto-approve, allow-listed tools, human approval for writes/installs)?
- Does any model output get **executed, rendered, or fed to SQL/shell**? If yes, is it validated/allow-listed/escaped at the boundary?
- Will untrusted content (issues, web, email, docs) ever **influence a tool call**? If yes, apply a provenance/dual-LLM pattern.
- Are SAST, SCA, secret scanning, and dependency-existence checks **gating the merge**, not advisory?

### Common Mistakes

1. **Equating "the demo works" with "the work is done."** The happy path passing says nothing about authz, abuse, or edge cases — the looks-done-but-isnt trap.
2. **Trusting bigger/newer models to be more secure.** Veracode found capability and security are uncorrelated; ~45% flaw rates persisted across model generations.
3. **Installing recommended packages without checking they exist.** ~1 in 5 recommendations is fabricated; that is the slopsquatting on-ramp.
4. **Letting the model decide *whether* to act, not just *how*.** Output handling and agency are where benign text becomes RCE/exfiltration.
5. **Running agents in auto-approve mode** (`chat.tools.autoApprove: true`) — exactly the configuration CVE-2025-53773 weaponized.
6. **Assuming `service_role`/admin code is "internal" so it needs less review.** The most privileged vibecoded code needs the *most* scrutiny.
7. **Skipping the threat model because "an AI wrote it, so it's standard."** The model has no threat model; if you do not supply one, there is none.

### Integration with Other Topics

- **52-securing-vibecoded-checklist** — the actionable, line-by-line review/hardening checklist that operationalizes this overview.
- **48 / 49 / 50 / 51 (ai-vibecoded-security)** — deep dives on prompt injection, package hallucination/slopsquatting, agent/output handling, and AI supply chain.
- **40-dependency-supply-chain** — pinning, hashes, SBOM, and the registry-verification that defeats hallucinated dependencies.
- **39-secrets-management** — keeping generated code from leaking or hardcoding secrets (the `FRED_API_KEY` fallback anti-pattern).
- **16-nextjs-middleware-authz** and **11-security-headers-csp** — the authz and output-handling controls vibecoded Next.js code routinely omits.
- **28-supabase-rls** — the data-layer backstop for authz bugs in AI-written backend code.
- **53-56 (testing-monitoring-response)** — the SAST/SCA/secret-scanning gates and runtime monitoring that catch insecure generations.

## Resources

### Essential Reading

- **OWASP Top 10 for LLM Applications 2025** — https://genai.owasp.org/llm-top-10/ and the v2025 PDF: https://owasp.org/www-project-top-10-for-large-language-model-applications/assets/PDF/OWASP-Top-10-for-LLMs-v2025.pdf
- **Veracode 2025 GenAI Code Security Report** — the ~45% insecure-generation finding: https://www.veracode.com/resources/analyst-reports/2025-genai-code-security-report/
- **USENIX Security 2025 — "We Have a Package for You!"** — the package-hallucination study (19.7% of generated packages hallucinated; 205,474 unique fabricated names): https://www.usenix.org/conference/usenixsecurity25/presentation/spracklen
- **Simon Willison — "The Dual LLM pattern"** and CaMeL writeup: https://simonwillison.net/2025/Apr/11/camel/

### Online Resources

- **NVD — CVE-2025-53773** (Copilot/Visual Studio RCE): https://nvd.nist.gov/vuln/detail/CVE-2025-53773
- **NVD — CVE-2025-32711** (EchoLeak): https://nvd.nist.gov/vuln/detail/CVE-2025-32711
- **OWASP Gen AI Security Project**: https://genai.owasp.org/
- **Embrace The Red** (Johann Rehberger) — practical AI/agent prompt-injection research and PoCs.

### Practice Exercises

1. **Audit a vibecoded endpoint.** Take an AI-generated route handler and enumerate every missing non-functional requirement (authz, validation, rate limit, logging, idempotency). Then write the prompt that would have produced it correctly.
2. **Catch a hallucination.** Ask a coding model to "list five libraries for X," then verify each on the registry (existence, downloads, repo, last release). Record the hit rate.
3. **Break output handling.** Build a tiny tool where an LLM "suggests a command," then convert it from `os.system`/`eval` to an allow-list dispatcher; prove an injected payload can no longer execute.
4. **Lock down an agent.** Configure a coding agent with tool allow-lists and human approval; attempt an indirect-injection (a malicious instruction in a README it reads) and confirm it cannot write to config or run shell.
5. **Wire the gates.** Add SAST, SCA, secret scanning, and a dependency-existence check to a CI pipeline; introduce an insecure generation and confirm the merge is blocked.
