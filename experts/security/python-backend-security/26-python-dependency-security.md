# Python Dependency & Supply-Chain Security

> **Category**: python-backend-security · **Stack**: Python · **OWASP/CWE**: OWASP A03:2025 Software Supply Chain Failures, CWE-1357 (Reliance on Insufficiently Trustworthy Component), CWE-1104 (Use of Unmaintained Third-Party Components), CWE-829 (Inclusion of Functionality from Untrusted Control Sphere) · **Severity**: High · **Investing-relevance**: The investing CLI pulls dozens of third-party packages (Alpaca, Telethon, pandas, simfin, finnhub) and runs on a host holding broker credentials and `portfolio_state.json`; one malicious dependency is full credential exfiltration on the trading machine.

## Profile

### What It Is

Dependency and supply-chain security is about everything you install but did not write: direct dependencies, their transitive dependencies, the package index they come from, and the build/install steps that run on your machine. A modern Python project is mostly other people's code — a typical backend resolves to hundreds of packages — and `pip install` will, by default, execute arbitrary code (`setup.py`, build backends, post-install hooks) from PyPI with your user's privileges.

The threat model has three classic shapes:

- **Vulnerable-but-legitimate dependencies**: a real package you depend on has a known CVE (e.g., an old PyYAML, Jinja2, requests, or cryptography). The maintainer is honest; the version you pinned is exploitable.
- **Malicious packages**: an attacker publishes or hijacks a package that runs hostile code at install or import time. Sub-shapes: **typosquatting** (`colourama` vs `colorama`), **dependency confusion** (a public package shadowing your internal one), and **account/maintainer takeover** (hijacking an existing trusted name).
- **Non-reproducible installs**: without lockfiles and hashes, two `pip install` runs can resolve to different artifacts, so you cannot prove what is actually running in production matches what you reviewed.

Supply-chain security is the discipline of pinning exactly what you trust, verifying its integrity, knowing what is in it (SBOM), and continuously scanning it for newly disclosed vulnerabilities.

### Why It Matters (impact / blast radius)

Install-time and import-time code runs as *you*, before any application logic, sandbox, or input validation exists. There is no "validate the input" defense — the malicious code is the input. On a developer laptop that means SSH keys, `.env` files, cloud credentials, browser cookies, and source code. On a CI runner it means signing keys and deploy tokens. On a production backend it means whatever the process can reach: in the investing stack, the Supabase `service_role` key (which bypasses RLS), Alpaca trading credentials, and the local `portfolio_state.json`.

Blast radius is multiplicative because dependencies are transitive: you may carefully vet your five direct dependencies and still pull a malicious package three levels down that none of them audited. A single compromised transitive package can poison every machine that runs a routine `pip install`, including unattended launchd/cron daemons that nobody is watching.

Severity is High (Critical for unattended hosts with live broker/cloud credentials) because the attack is pre-authentication, pre-validation, reliable, and often invisible until the exfiltration is already done.

### Where It Appears (affected stacks/components)

- **Package managers**: `pip`, `poetry`, `uv`, `pipenv`, `conda` — anything that resolves and installs from an index.
- **Indexes**: public PyPI, private indexes (`--index-url`, `--extra-index-url`), and mirrors. Misconfigured private-index priority is the root of dependency confusion.
- **Install hooks**: `setup.py`, PEP 517 build backends, `pyproject.toml` build steps, and packages with native build steps.
- **CI/CD**: GitHub Actions, build images, and any pipeline that installs unpinned deps with secrets in the environment.
- **Lockfiles**: `requirements.txt`, `poetry.lock`, `uv.lock`, `Pipfile.lock` — present-but-unhashed locks still allow artifact substitution.
- **The investing project specifically**: the Python CLI's many financial/social API clients, the launchd daemons that run installs/updates unattended, and any `requirements.txt` without `--hash` pins.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP A03:2025** — Software Supply Chain Failures (its own Top 10 category as of 2025).
- **CWE-1357** — Reliance on Insufficiently Trustworthy Component.
- **CWE-1104** — Use of Unmaintained Third-Party Components.
- **CWE-829** — Inclusion of Functionality from Untrusted Control Sphere (dependency confusion class).
- **CWE-506** — Embedded Malicious Code (typosquats / hijacked packages).
- **PyPI Advisory Database** and **OSV.dev** — the data sources `pip-audit` queries.

## Attack Surface & Techniques

### Attack Vectors

1. **Known-vulnerable version**: you pin `PyYAML==3.13` or an old `requests`/`cryptography` and an attacker exploits the published CVE. The fix is trivial (upgrade) but nobody noticed the advisory.
2. **Typosquatting**: attacker registers a name a hair away from a popular one (`colourama`, `python-dateutil` look-alikes, `reqests`) hoping for a fat-fingered `pip install`. The package runs an exfil payload in `setup.py` or `__init__.py`.
3. **Dependency confusion**: your build references an *internal* package name (e.g., `mycompany-utils`) only present on a private index. An attacker publishes that same name on public PyPI with a higher version. If pip sees both indexes flatly, it prefers the higher version and installs the attacker's package.
4. **Maintainer / account takeover**: an attacker gains control of an existing trusted package (via leaked credentials, an expired maintainer domain enabling email reset, or repo-jacking a renamed/deleted GitHub org) and ships a malicious release under a name you already trust.
5. **Install-time code execution**: the payload lives in `setup.py`/build backend so it fires on `pip install` even if you never `import` the package — defeating "I'll review it before using it."
6. **Lockfile/artifact substitution**: without hashes, a compromised mirror or MITM serves a tampered wheel that matches the version string but not the bytes you reviewed.

### Real-World Examples / CVEs

- **PyTorch `torchtriton` dependency confusion (Dec 25–30, 2022)**: an attacker uploaded a malicious `torchtriton` to public PyPI shadowing the package PyTorch-nightly pulled from its own index. Because the public index took precedence, `pip` installed the attacker's version, which read SSH keys and up to 1000 files from `$HOME` and exfiltrated them to a C2 server. PyTorch replaced the dependency with `pytorch-triton` and registered a dummy placeholder name to prevent recurrence.
- **`ctx` hijack (May 2022)**: a long-dormant package was taken over after its maintainer's domain expired (enabling an email/password reset). The malicious release exfiltrated environment variables — including AWS keys — to an attacker endpoint. `phpass` was hit the same month via repo-jacking.
- **`colourama` and similar typosquats**: long-running campaigns squatting on common misspellings; PyPI removes hundreds of typosquatting/malicious packages per month.
- **Vulnerable legitimate deps**: e.g., **CVE-2020-14343** (PyYAML `FullLoader` RCE, fixed 5.4) and the Jinja2 sandbox escapes **CVE-2024-56326 / CVE-2024-56201** (fixed 3.1.5) — these only bite you if your lockfile pins a version below the fix. See file 22 and the SSTI topic for details.

### Threat Model (who, what, severity)

| Who | Capability | What they achieve | Severity |
|-----|-----------|-------------------|----------|
| Opportunistic malware author | Publishes typosquats/malicious packages to PyPI | Code execution on any dev/CI/host that fat-fingers or transitively pulls it | Critical |
| Targeted attacker (your private names) | Knows your internal package names | Dependency confusion → install-time RCE in your build/CI | Critical |
| Account-takeover attacker | Compromises an existing maintainer | Ships malware under a name you already trust; bypasses name-based review | Critical |
| Passive operator | Lets deps rot | Sits on known CVEs (PyYAML, Jinja2, requests) until one is exploited | High |
| Network MITM / bad mirror | Serves tampered artifacts | Swaps a wheel for a backdoored one when hashes are absent | High |

The highest-value target in the investing stack is the unattended trading host: it has live broker and Supabase `service_role` credentials and no human watching install logs.

## Mitigations

### Primary Defenses

- [ ] **Pin every dependency to an exact version** in a lockfile (`poetry.lock`, `uv.lock`, or a fully resolved `requirements.txt`) — including transitives. No floating ranges in production.
- [ ] **Require hashes on install**: use hash-pinned locks and `pip install --require-hashes` (or `uv`/`poetry`'s verified installs) so a tampered artifact is rejected even if the version matches.
- [ ] **Run `pip-audit` in CI and fail the build on findings** (PyPA/Trail of Bits tool, queries PyPI Advisory DB + OSV; `--fix` can auto-bump). Add `bandit` for static AST issues in your own code.
- [ ] **Pin and isolate your package index.** Use a single trusted `--index-url`; never combine a private and public index flatly. Mirror or vendor internal packages and register placeholder names on public PyPI for every internal name.
- [ ] **Disable arbitrary install-time code where possible**: prefer wheels over sdists (`--only-binary :all:` when feasible) so no `setup.py` runs; review any sdist that must build.
- [ ] **Generate and store an SBOM** (CycloneDX or SPDX) per release so you can answer "are we affected by today's CVE?" in seconds.
- [ ] **Automate dependency updates** with review (Dependabot/Renovate) — but treat bot PRs as untrusted until scanned and human-reviewed.
- [ ] **Use a recent, supported Python and tooling**; old `pip` versions ignore hashes/markers you rely on.

### Secure Code Patterns

Lockfiles with hashes (the load-bearing control). A version pin is not enough on its own — add hashes so the bytes are verified:

```bash
# BAD: floating versions, no hashes — every install can resolve differently,
# and a tampered/typosquatted wheel that matches the version string is accepted.
# requirements.txt
requests>=2
pyyaml
alpaca-py
pip install -r requirements.txt
```

```bash
# GOOD: fully resolved, exact versions, with cryptographic hashes.
# Generate with: pip-compile --generate-hashes  (or uv pip compile --generate-hashes)
# requirements.txt (excerpt)
requests==2.32.3 \
    --hash=sha256:55365417734eb18255590a9ff9eb97e9e1da868d4ccd6402399eaf68af20a760
pyyaml==6.0.2 \
    --hash=sha256:...
# Install with hash enforcement: any mismatch aborts the install.
pip install --require-hashes -r requirements.txt
```

Poetry / uv equivalents:

```bash
# GOOD: poetry — lock then install only from the lock (no resolver surprises).
poetry lock
poetry sync                    # installs exactly the locked set
poetry export -f requirements.txt --output requirements.txt --with-hashes

# GOOD: uv — fast, lockfile-first, hashes verified by default.
uv lock
uv sync --frozen               # fail if uv.lock is out of date; never re-resolve
```

Prevent dependency confusion by pinning a single trusted index (no `--extra-index-url`):

```bash
# BAD: public index can shadow your private package if its version is higher.
pip install --index-url https://pypi.org/simple \
            --extra-index-url https://internal.example.com/simple mycompany-utils

# GOOD: a single --index-url with NO --extra-index-url. pip then resolves
# only from the trusted internal index and never falls through to public PyPI,
# so a higher-versioned public squatter cannot shadow your internal package.
pip install --index-url https://internal.example.com/simple mycompany-utils
# And reserve every internal name on public PyPI with a placeholder you control.
```

Scan in CI and block on vulnerabilities:

```bash
# GOOD: CI gate — audit the resolved environment and fail on any known CVE.
pip install pip-audit
pip-audit --strict --require-hashes -r requirements.txt
# Optional auto-remediation (review the diff before merging):
pip-audit --fix --dry-run -r requirements.txt
bandit -r src/ -ll            # your own code, medium+ severity
```

Generate an SBOM for every release:

```bash
# GOOD: machine-readable inventory of what shipped (CycloneDX format).
pip install cyclonedx-bom
cyclonedx-py environment -o sbom.cdx.json
# Store sbom.cdx.json as a build artifact; diff it against OSV on new advisories.
```

### Defense in Depth

- **Least privilege at runtime**: run the backend/daemon as a non-root user with only the secrets it needs. A malicious dep can only steal what the process can read — keep broker/cloud keys out of unrelated processes' environments.
- **Network egress controls**: most supply-chain payloads exfiltrate over HTTP/DNS at install or first import. Block outbound egress from build/CI and from production hosts except to known destinations; an exfil that can't phone home is far less damaging.
- **Ephemeral, isolated builds**: install dependencies in clean containers/VMs without long-lived credentials; never `pip install` untrusted code on a host holding production secrets or SSH keys.
- **Vendoring / pull-through proxy**: serve all packages through an internal proxy (e.g., a hosted index) that caches reviewed artifacts and quarantines new releases for a cool-down period, blunting fresh hijack/typosquat releases.
- **Two-person review on dependency changes**: lockfile diffs are security-sensitive; require human review of added/changed packages, not just version bumps.
- **Hardware-backed or env-scoped secrets**: pull secrets at runtime from a manager rather than leaving them in `.env` files that any imported package can read. (See file 39-secrets-management.)

### Detection & Monitoring

- **Continuous advisory scanning**: run `pip-audit` (and/or `safety` — note it is free for OSS use only) on a schedule, not just at merge, so newly disclosed CVEs against already-deployed pins surface quickly. OSV.dev + GitHub Dependabot alerts cover the same data.
- **Lockfile diff review**: alert on any change to `poetry.lock`/`uv.lock`/`requirements.txt` and on new transitive packages appearing.
- **Install/build log inspection**: watch for unexpected network connections, `setup.py` executing shell commands, or new processes during `pip install` in CI.
- **Typosquat checks**: lint your dependency list against known popular names; flag near-misses before they reach a lockfile.
- **SBOM drift**: compare the deployed SBOM against the latest release's SBOM to detect unauthorized changes in production.

## How to Apply

### Decision Checklist

- Are all dependencies (including transitive) pinned to exact versions in a committed lockfile? If no — fix first.
- Do installs enforce hashes (`--require-hashes` / `uv sync --frozen`)? If no — add them.
- Does CI run `pip-audit` and fail on findings? If no — add the gate.
- Do you install from exactly one trusted index, and have you reserved internal names on public PyPI? If no — you are exposed to dependency confusion.
- Do you produce an SBOM per release and rescan it when new advisories drop?
- Are install/build steps running on a host that holds production or broker credentials? If yes — isolate them.
- Is there a human review step on every lockfile change?

### Common Mistakes

1. **Pinning versions but not hashes.** Version-only pins still allow a tampered or typosquatted artifact that matches the version string to be installed. Always pair pins with `--require-hashes`.
2. **Flat `--extra-index-url` combining private + public.** This is the classic dependency-confusion footgun; pip can prefer a higher-versioned public package over your internal one. Use a single index and reserve internal names publicly.
3. **Treating `pip install` as safe to run anywhere.** Install-time code executes as your user — never run untrusted installs on a laptop or host that holds SSH keys, `.env`, or live credentials.
4. **Scanning once at merge and never again.** Today's clean lockfile is tomorrow's CVE. Schedule recurring `pip-audit`/OSV scans against deployed pins.
5. **Auto-merging Dependabot/Renovate PRs without review.** Automated bumps are convenient but a poisoned release will arrive as a tidy green PR; keep a human in the loop.
6. **Ignoring transitive dependencies.** Most malicious-package incidents arrive several levels down. Audit the full resolved tree, not just your direct deps.
7. **Letting `pip-audit` warnings be non-blocking.** A warning nobody fails on is a warning nobody fixes. Make the CI step exit non-zero.
8. **Hardcoded API-key fallbacks (e.g., the investing `core/config.py` FRED key).** Not a dependency issue per se, but the same blast radius: any dependency that reads the source or env now has that key. Remove hardcoded secrets.

### Integration with Other Topics

- **22-python-deserialization** — the concrete CVEs (PyYAML, pickle) that your pins must stay ahead of; a stale dependency reopens those RCE paths.
- **39-secrets-management** and **40-dependency-supply-chain** (secrets-supply-chain panel) — where the exfiltrated secrets live and the cross-language supply-chain story.
- **43-cloudflare-workers-pages-security** / CI hardening — isolating builds and controlling egress so a malicious install cannot phone home.
- **52-securing-vibecoded-checklist** — AI-suggested `pip install` lines frequently include hallucinated or typosquatted package names ("slopsquatting"); never install a name an assistant invented without verifying it on PyPI.
- **28-supabase-rls** — explains why the `service_role` key a poisoned dependency could steal is so dangerous (it bypasses RLS entirely).
- **53-sast-dast-tools** — wiring `pip-audit`/`bandit`/SBOM generation into the CI pipeline.

## Resources

### Essential Reading

- OWASP Top 10 (2025) — A03 Software Supply Chain Failures: https://owasp.org/Top10/2025/
- PyPA `pip-audit` documentation and source: https://github.com/pypa/pip-audit
- OSV.dev (Open Source Vulnerabilities) and the PyPI Advisory Database.
- PyPA guidance on reproducible installs and `--require-hashes`: https://pip.pypa.io/

### Online Resources

- PyTorch post-mortem on the `torchtriton` dependency-confusion compromise: https://pytorch.org/blog/compromised-nightly-dependency/
- CycloneDX Python SBOM tooling: https://github.com/CycloneDX/cyclonedx-python
- `uv` lockfile and `--frozen` install docs: https://docs.astral.sh/uv/
- Poetry lockfile and export documentation: https://python-poetry.org/docs/

### Practice Exercises

1. Take an existing project's `requirements.txt`, regenerate it with `pip-compile --generate-hashes`, and confirm `pip install --require-hashes` rejects a manually corrupted hash.
2. Run `pip-audit` against a deliberately old pin (e.g., `PyYAML==3.13`), observe the CVE report, then `--fix` and re-run to verify it clears.
3. Stand up a tiny private index plus a public-PyPI placeholder of the same name; demonstrate how `--extra-index-url` resolution differs from a single pinned `--index-url` (dependency-confusion lab).
4. Generate a CycloneDX SBOM for the investing CLI's environment and cross-reference it against OSV.dev to find any currently-vulnerable package.
5. Add a CI job that fails the build on any `pip-audit` finding and on any unreviewed lockfile change, then open a PR that bumps a dependency and watch the gate behave.
