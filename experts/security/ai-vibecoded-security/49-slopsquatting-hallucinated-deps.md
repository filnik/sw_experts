# Slopsquatting & Hallucinated Dependencies

> **Category**: ai-vibecoded-security · **Stack**: AI/LLM · **OWASP/CWE**: OWASP LLM09:2025 Misinformation, OWASP LLM03:2025 Supply Chain, OWASP A03:2025 Software Supply Chain Failures, CWE-829 (Inclusion of Functionality from Untrusted Control Sphere), CWE-1395 (Dependency on Vulnerable Third-Party Component) · **Severity**: High · **Investing-relevance**: When you let an assistant scaffold the Next.js/Hono npm trees or the Python CLI's many financial/social API clients, a single hallucinated `pip install`/`npm install` line — pre-registered by an attacker — runs install-time code on a host holding the Supabase `service_role` key, Alpaca, Telegram, and Finnhub credentials.

## Profile

### What It Is

Slopsquatting is the supply-chain attack that exists *because* developers paste LLM output into a terminal. Code assistants confidently emit `import` statements and install commands for packages that **do not exist** — plausible-sounding names invented from training-data patterns ("hallucinated dependencies"). When that fabricated name is reliably reproducible, an attacker registers it on npm or PyPI first, fills it with a credential-stealer, and waits. The next person whose assistant suggests the same name runs `npm install` or `pip install` and executes the attacker's install-time code.

The name is a play on **typosquatting**: where typosquatting preys on human fat-fingers (`requets` for `requests`), slopsquatting preys on machine "slop" — the LLM's hallucinated output. The term was coined by Seth Larson (Python Software Foundation security developer-in-residence) in 2025. It is distinct from typosquatting in two important ways: (1) the victim never makes a typo — they faithfully follow correct-looking instructions; and (2) the bad name is *generated*, often consistently, by a tool the victim trusts, so it bypasses the "does this look like a typo?" instinct entirely.

The mechanism that makes this an *attack* and not just a broken build is **reproducibility plus pre-registration**. If a hallucinated name appeared once and never again, an attacker could not target it. But LLMs hallucinate the *same* non-existent names repeatedly, which converts a random error into a predictable, squattable namespace.

### Why It Matters (impact / blast radius)

The payload runs as **you**, at **install time**, before any application code, sandbox, or input validation exists. Both `npm install` and `pip install` execute arbitrary code by default — npm lifecycle scripts (`preinstall`/`postinstall`), Python `setup.py`/PEP 517 build backends, and `__init__.py` on first import. There is no "validate the input" defense here: the malicious code *is* the package. On a developer laptop that means SSH keys, `.env` files, cloud tokens, and browser cookies. On a CI runner it means deploy tokens and signing keys. On the investing trading host it means the Supabase `service_role` key (which bypasses RLS entirely), the Cloudflare API token, and live broker credentials.

The scale is what makes slopsquatting newly dangerous. The USENIX Security 2025 study **"We Have a Package for You!"** evaluated ~576,000 code samples from 16 LLMs across Python and JavaScript and found that **19.7% of recommended packages did not exist**, yielding **205,474 unique hallucinated names** — a vast, free attack surface an adversary can carpet-register cheaply. Hallucination is not random noise: re-running identical prompts ten times, **43% of hallucinated names recurred in every run** and **58% recurred more than once**, which is precisely the predictability an attacker needs.

Severity is **High** rather than Critical because it requires a human (or an agent) to actually run the suggested install, and lockfile/registry hygiene fully prevents it — but the blast radius once triggered is the same total credential compromise as any malicious-package incident, and the "AI told me to" framing makes developers *less* skeptical, not more.

### Where It Appears (affected stacks/components)

- **Any LLM-assisted coding surface**: chat assistants, IDE autocomplete (Copilot, Cursor), and especially **autonomous coding agents** that both write *and run* install commands with no human reading the package name.
- **Package managers / registries**: npm and PyPI most of all (huge, open, instant self-publish); also crates.io, RubyGems, Go modules. Open-source models hallucinate far more than commercial ones.
- **Install/import hooks**: npm `postinstall`, `setup.py`, PEP 517 builds, `__init__.py` — where the squatted payload fires.
- **README / tutorial / "getting started" content**: LLMs reproduce hallucinated names that have leaked into blog posts and Stack Overflow answers; the bad name propagates back into training data ("hallucination laundering").
- **The investing project specifically**: scaffolding the Python CLI's financial/social clients (Alpaca, SimFin, Finnhub, FRED, Telethon, TruthSocial) and the Next.js/Hono dependency trees — both prime moments for an assistant to invent a plausible package name you have never heard of and therefore cannot sanity-check.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10 for LLM Applications 2025 — LLM09 Misinformation** (the LLM confidently asserts a non-existent package) and **LLM03 Supply Chain**.
- **OWASP Top 10 2025 — A03 Software Supply Chain Failures** (the install side of the attack).
- **CWE-829** Inclusion of Functionality from Untrusted Control Sphere · **CWE-1395** Dependency on Vulnerable Third-Party Component · **CWE-506** Embedded Malicious Code (the squatted payload).
- **USENIX Security 2025** — *"We Have a Package for You! A Comprehensive Analysis of Package Hallucinations by Code Generating LLMs"* (UT San Antonio, Univ. of Oklahoma, Virginia Tech).
- No package-hallucination CVE: this is an attacker-controlled-namespace risk, not a fixable vendor defect. The relevant CVE *class* is whatever the squatted package later turns out to be.

## Attack Surface & Techniques

### Attack Vectors

1. **Harvest-and-register**: an attacker prompts many LLMs at scale, collects the names that consistently come back as non-existent, and pre-registers the high-frequency ones on npm/PyPI with a malicious `postinstall`/`setup.py`. (The 205,474 hallucinated names from the USENIX study illustrate the supply available.)
2. **Reproducibility exploitation**: because the same prompt yields the same hallucinated name across runs and users, the attacker doesn't need to guess your prompt — they only need to register names the population of LLMs reliably emits.
3. **Cross-ecosystem name borrowing**: a name that is real and trusted in one ecosystem (e.g. a popular PyPI package) is hallucinated as a non-existent npm package; the attacker registers it on npm to ride the trusted reputation.
4. **Agent auto-execution**: a coding agent in "auto"/"YOLO" mode writes *and runs* the install command with no human reading the dependency name — turning a hallucination directly into install-time RCE with zero friction.
5. **Hallucination laundering**: the hallucinated name appears in an LLM-written README/tutorial, gets indexed, gets scraped into the next training set, and the model now hallucinates it *more* confidently — raising its squat value over time.
6. **Plausible-version pairing**: the assistant emits not just a fake name but a confident exact version (`acme-utils==2.3.1`); the attacker publishes that very version, so even a "pinned" copy-paste installs the payload.

### Real-World Examples / CVEs

- **`huggingface-cli` proof of concept (Bar Lanyado, 2024)**: a researcher observed models repeatedly recommending a non-existent `huggingface-cli` PyPI package (the real CLI ships inside `huggingface_hub`), registered an empty placeholder under that name, and reported it drew on the order of **15,000+ downloads in ~3 months** — including, by his account, from large organizations. The figure comes from secondary reporting and should be treated as approximate, but it demonstrated the attack works end-to-end against real developers and pipelines.
- **"We Have a Package for You!" (USENIX Security 2025)**: the load-bearing empirical evidence. ~576,000 samples, 16 LLMs, Python + JS. **19.7%** of recommended packages did not exist; **205,474** unique hallucinated names. **Commercial models averaged ~5.2%** hallucination (GPT-4 Turbo lowest at **3.59%**); **open-source models averaged ~21.7%**. Repeatability: **43%** of hallucinated names recurred in all 10 re-runs, **58%** recurred more than once.
- **Why no single CVE**: unlike XZ (CVE-2024-3094) or tj-actions (CVE-2025-30066), there is no fixed version to cite — the "vulnerability" is the assistant inventing a name and a registry letting anyone claim it. The CVE you eventually get is the squatted package's own malware advisory after the fact.

### Threat Model (who, what, severity)

| Who | Capability | What they achieve | Severity |
|-----|-----------|-------------------|----------|
| Opportunistic squatter | Harvests common hallucinated names; registers them on npm/PyPI | Install-time RCE on any dev/CI/host that runs an AI-suggested install for that name | High |
| Targeted attacker | Knows the prompts/models your team uses | Registers the specific names *your* assistant emits for *your* stack | High → Critical |
| Agent-pipeline attacker | Relies on autonomous agents auto-running installs | Zero-human-in-loop RCE the moment the agent acts on a hallucination | Critical |
| Patient operator | Registers a name, ships benign code, waits | Builds download/reputation, then pushes a malicious version (rug-pull) | High |

The worst case in the investing stack is an agent scaffolding the Python CLI on the live trading host: a single hallucinated, pre-squatted dependency runs `setup.py` as your user and exfiltrates `.env`, `portfolio_state.json` (unencrypted real portfolio data), and the `service_role` key — no human ever read the package name.

## Mitigations

### Primary Defenses

- [ ] **Never blind-install a package an assistant suggested.** Before any `npm install`/`pip install` from AI output, confirm the package *exists on the official registry*, and that it is the *legitimate, well-known* one (not a same-named squat): real maintainer, plausible download counts/age, repo link, recent releases.
- [ ] **Install only from a committed lockfile in CI** (`npm ci`, `uv sync --frozen`, `pip install --require-hashes`). A name not already vetted into the lockfile cannot enter production through an assistant's copy-paste.
- [ ] **Gate dependency *additions* behind human review.** New entries in `package.json`/`pyproject.toml`/lockfiles are security-sensitive diffs; require a person to confirm each new package is real and intended.
- [ ] **Disable autonomous install execution for agents.** No agent should run `install` commands unattended; require explicit human approval for any command that adds a dependency (maps to LLM06 Excessive Agency).
- [ ] **Run SCA + malicious-package scanning in CI and fail the build** (`osv-scanner`, `npm audit`, `pip-audit`); add a check that flags packages not present on the official registry or newly created.
- [ ] **Pin to exact versions with integrity hashes** so a same-named squat that matches a version string is still rejected by hash mismatch.
- [ ] **Prefer a pull-through proxy with a quarantine/cool-down** on brand-new releases, blunting freshly registered squats.
- [ ] **Reserve your own internal/likely-hallucinated names** where feasible (defensive registration), so an attacker can't claim them first.

### Secure Code Patterns

The single most important habit: verify existence and legitimacy *before* installing anything an LLM suggested.

```bash
# BAD: the assistant emitted `quikchart` and `finhub-py`; you paste and run.
# Neither is the real package (real ones: `quickchart-js`, `finnhub-python`).
# An attacker may have pre-registered exactly these. postinstall/setup.py runs as you.
npm install quikchart
pip install finhub-py
```

```bash
# GOOD: verify the package exists and is the legitimate one, THEN install pinned.
# npm: `view` 404s on a non-existent name; check repo + recent publish + downloads.
npm view quickchart-js version repository.url   # confirm it resolves to the real repo
npm install quickchart-js@3.1.3 --save-exact --ignore-scripts

# PyPI: confirm via the registry, not via the LLM. A 404 = do not install.
pip index versions finnhub-python              # or check https://pypi.org/project/finnhub-python/
pip install "finnhub-python==2.4.20"
```

Make AI-suggested installs go through your lockfile, never directly:

```bash
# BAD: AI agent runs this in a generated setup step on a host with real secrets.
pip install some-suggested-name && python build.py   # install-time code runs first
```

```bash
# GOOD: agents may only sync the vetted lockfile; humans add packages deliberately.
uv sync --frozen          # fails if a name isn't already in the reviewed uv.lock
# Adding a dependency is a separate, human-reviewed action:
#   1) verify it exists + is legitimate on PyPI
#   2) `uv add finnhub-python==2.4.20`  (updates lock for human review in the PR)
```

A lightweight pre-install existence gate you can drop into CI or a pre-commit hook (Python):

```python
# GOOD: fail the build if any required dist is not present on the official index.
# Catches hallucinated/squat-candidate names before they reach a developer's machine.
import sys, tomllib, urllib.request, urllib.error

with open("pyproject.toml", "rb") as f:
    deps = tomllib.load(f)["project"]["dependencies"]

missing = []
for spec in deps:
    name = spec.split("==")[0].split(">")[0].split("<")[0].split("[")[0].strip()
    url = f"https://pypi.org/pypi/{name}/json"
    try:
        urllib.request.urlopen(url, timeout=10).read()  # 200 = exists on PyPI
    except urllib.error.HTTPError as e:
        if e.code == 404:
            missing.append(name)   # does not exist — likely hallucinated/slopsquat target

if missing:
    sys.exit(f"Refusing: packages not found on PyPI: {missing}")
```

> Existence alone is not safety — a *squatted* name also "exists." Pair this with legitimacy checks (maintainer, age, downloads, repo) and a lockfile; existence-gating only catches the pure-hallucination case before someone reaches for the real registry.

### Defense in Depth

- **Least privilege at install time**: never run AI-scaffolded installs on a host holding production or broker credentials. Install in clean, ephemeral containers without long-lived secrets; let CI mint short-lived OIDC tokens instead of holding the Cloudflare token or `service_role` key.
- **Network egress controls**: most squat payloads exfiltrate over HTTP/DNS at install or first import. Restrict outbound egress from CI/build to known destinations; an exfil that can't phone home is largely defanged.
- **`--ignore-scripts` / wheels-only by default**: `npm ci --ignore-scripts` and `pip install --only-binary :all:` stop lifecycle scripts and `setup.py` from executing for trees that don't need them.
- **Prefer official registries' provenance**: install packages that publish **npm provenance** (Sigstore-attested build origin) and verify it; a freshly squatted name almost never has trustworthy provenance.
- **Two-person review on dependency diffs**: a new package is a new trust relationship — review *added* names specifically, not just version bumps.
- **Use lower-hallucination models for code, but don't rely on it**: commercial models hallucinate ~5% vs ~22% for open-source, but newer/larger models did not eliminate the problem — verification, not model choice, is the control.

### Detection & Monitoring

- **Existence + legitimacy check in CI**: fail on any dependency absent from the official registry, *and* flag packages created very recently or with anomalously low downloads relative to their apparent popularity.
- **Lockfile/manifest diff alerts**: alert on any newly added package name in a PR; surface new transitives too.
- **Install/build log inspection**: watch for lifecycle scripts spawning shells, unexpected outbound connections, or secrets appearing in logs during install.
- **Typosquat / hallucination linting**: compare added names against known-popular names and against a list of frequently-hallucinated names; flag near-misses and known-fake names before merge.
- **Agent action logging**: log and require approval for every install command an agent attempts; alert on auto-executed installs.
- **Continuous advisory scanning**: `osv-scanner`/`pip-audit`/`npm audit` on a schedule so a squat that turns malicious *after* you installed it surfaces fast.

## How to Apply

### Decision Checklist

- Did an assistant/agent suggest this package? If yes, have you confirmed it **exists on the official registry**? If no — stop, verify.
- Is it the **legitimate** package (real maintainer, plausible age/downloads, matching repo) and not a same-named squat? If unsure — find the canonical package yourself, don't trust the name.
- Does production install only from a committed lockfile (`npm ci`/`uv sync --frozen`/`--require-hashes`), so AI copy-paste can't introduce a name directly?
- Is every *new* dependency reviewed by a human before it lands in the lockfile?
- Are agents prevented from auto-running `install` commands unattended?
- Are AI-scaffolded installs kept off any host with production/broker/`service_role` credentials?
- Does CI scan for non-existent / newly-created / malicious packages and fail on findings?

### Common Mistakes

1. **Trusting that "the AI suggested it" means the package is real.** Assistants hallucinate ~20% of recommended packages on average; verify on the registry every time.
2. **Confusing existence with safety.** A *squatted* hallucinated name exists and installs cleanly — you also need maintainer/age/downloads/repo legitimacy checks plus a lockfile.
3. **Letting agents auto-run installs in "YOLO"/auto mode.** That converts a hallucination straight into install-time RCE with no human gate.
4. **Running AI-scaffolded `pip/npm install` on the trading host.** `setup.py`/`postinstall` runs as you, next to `.env` and `service_role` — install in an ephemeral, credential-free sandbox instead.
5. **Pinning a version the assistant invented.** A confident `pkg==2.3.1` can be exactly what the attacker published; pinning a fake name pins the payload.
6. **Assuming a lower-hallucination model fixes it.** Commercial models hallucinate less but not zero, and newer models didn't solve it — verification is the control, not model choice.
7. **Reusing names from blog posts/READMEs the AI wrote.** Hallucinated names launder through generated content back into training data; a name appearing online is not proof it's the real package.
8. **No human review on dependency-manifest diffs.** New packages slip in inside large green PRs; review added names specifically.
9. **Ignoring transitive packages.** A vetted direct dependency can pull a squatted transitive several levels down — scan the full resolved tree.
10. **Disabling SCA because "it's just a dev dependency."** Dev/build installs run on machines with your most sensitive local secrets; scan them too.

### Integration with Other Topics

- **40-dependency-supply-chain** / **26-python-dependency-security** — the general supply-chain controls (lockfiles, hash pinning, `osv-scanner`, dependency confusion, typosquatting) that slopsquatting is a specific AI-driven instance of.
- **39-secrets-management** — what a squatted package's install-time code would steal; short-lived/OIDC creds and keeping `service_role`/broker keys out of build environments shrink the blast radius.
- **41-cicd-security** — isolating builds, OIDC to Cloudflare, and egress control so an AI-introduced install cannot exfiltrate.
- **50-owasp-llm-top-10** — LLM09 Misinformation (the hallucination) and LLM03 Supply Chain that frame this attack, plus LLM06 Excessive Agency for why agents must not auto-execute install commands.
- **51-prompt-injection-defense** — prompt-injection-class risks if a malicious README's instructions reach the assistant and steer it toward a squatted name.
- **52-securing-vibecoded-checklist** — the consolidated checklist: "never install a package name an assistant invented without verifying it exists and is legitimate on the registry."

## Resources

### Essential Reading

- USENIX Security 2025 — "We Have a Package for You! A Comprehensive Analysis of Package Hallucinations by Code Generating LLMs": https://www.usenix.org/conference/usenixsecurity25
- OWASP Top 10 for LLM Applications 2025 (LLM03 Supply Chain, LLM09 Misinformation): https://genai.owasp.org/llm-top-10/
- OWASP Top 10 2025 — A03 Software Supply Chain Failures: https://owasp.org/Top10/2025/
- Seth Larson — "slopsquatting" and supply-chain hallucination commentary: https://sethmlarson.dev/

### Online Resources

- OSV.dev and `osv-scanner` (cross-ecosystem vuln/malicious-package scanning): https://osv.dev/
- npm provenance / Sigstore-backed package attestations: https://docs.npmjs.com/generating-provenance-statements
- PyPI JSON API (programmatic existence checks): https://docs.pypi.org/api/json/
- `pip-audit` (PyPA): https://github.com/pypa/pip-audit · `uv` lockfile-first installs: https://docs.astral.sh/uv/

### Practice Exercises

1. Prompt two or three different LLMs to "write a Python script that posts to TruthSocial and Telegram and fetches Finnhub quotes," then check every `import`/install line against PyPI's JSON API; record how many names 404 (don't install any).
2. Wire the existence-gate snippet above into a pre-commit hook and CI; add a fake dependency to `pyproject.toml` and confirm the build refuses it.
3. Convert a project to install-from-lockfile only (`uv sync --frozen` / `npm ci`) and demonstrate that an AI-suggested ad-hoc `install` of a new name no longer reaches production.
4. Take a real, popular package and identify what *legitimacy* signals (maintainer, first-release date, download count, source repo) you'd use to distinguish it from a same-named squat; write a checklist.
5. In a disposable container, register a throwaway local-registry placeholder for a plausible hallucinated name and observe how a copy-pasted assistant install would have executed its `postinstall` — then confirm `--ignore-scripts` neutralizes it.
