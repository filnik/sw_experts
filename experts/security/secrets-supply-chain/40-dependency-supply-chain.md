# Dependency & Supply-Chain Security

> **Category**: secrets-supply-chain · **Stack**: Cross · **OWASP/CWE**: OWASP A03:2025 Software Supply Chain Failures, OWASP CI/CD CICD-SEC-3 (Dependency Chain Abuse), CWE-1104 (Use of Unmaintained Third-Party Components), CWE-1395 (Dependency on Vulnerable Third-Party Component), CWE-829 (Inclusion of Functionality from Untrusted Control Sphere) · **Severity**: Critical · **Investing-relevance**: The investing stack ships Next.js + Hono via npm on Cloudflare and a Python CLI via pip on a host holding live broker, Supabase `service_role`, and Telegram credentials; one poisoned package — direct, transitive, or a malicious GitHub Action — is full credential exfiltration across web, edge, and trading machine.

## Profile

### What It Is

Dependency and supply-chain security covers everything you ship but did not write: direct dependencies, their transitive closure, the registries they come from, the build pipeline that assembles them, and the CI Actions that run alongside your secrets. In a modern app this is the overwhelming majority of the bytes in production — a typical Next.js app resolves to *thousands* of npm packages, and a Python backend to hundreds — and both `npm install` and `pip install` will, by default, execute arbitrary code (lifecycle scripts, `setup.py`, build backends) with your user's privileges, before any application logic, sandbox, or input validation exists.

The cross-stack threat model has a few recurring shapes:

- **Vulnerable-but-legitimate dependencies**: an honest package you depend on has a published CVE; the version you pinned is exploitable (CWE-1395).
- **Malicious packages**: an attacker publishes or hijacks a package that runs hostile code at install or import time — via **typosquatting**, **dependency confusion**, or **account/maintainer takeover** (CWE-829, CWE-506).
- **Compromised build/CI components**: a poisoned GitHub Action or build tool runs inside your pipeline with access to your tokens (OWASP CICD-SEC-3/4).
- **Non-reproducible / unverified installs**: without lockfiles, pinning, and hashes you cannot prove production matches what you reviewed.

The discipline is: **pin exactly what you trust, verify its integrity (hashes/signatures), know what is in it (SBOM), establish where it was built (provenance), and continuously scan it (SCA)**.

### Why It Matters (impact / blast radius)

Install-time and import-time code runs as *you*. There is no "validate the input" defense — the malicious code *is* the input. On a developer laptop that means SSH keys, `.env` files, cloud tokens, browser cookies, and source. On a CI runner it means signing keys and deploy tokens (in the investing case: the Cloudflare API token, `FULLSCAN_SECRET`, `GEOMONITOR_TOKEN`, and the Supabase `service_role` key). On a production host it means whatever the process can reach.

Blast radius is **multiplicative** because dependencies are transitive: you can carefully vet your direct dependencies and still pull a malicious package five levels down. A single compromised transitive package poisons every machine that runs a routine install, including unattended `launchd` daemons nobody is watching. The CI dimension is worse: in the **tj-actions/changed-files** compromise (CVE-2025-30066, March 2025) a single popular Action was repointed to malicious code that dumped CI secrets into build logs across tens of thousands of repos at once.

Severity is **Critical** because the attack is pre-authentication, pre-validation, reliable, often invisible until exfiltration is done, and fans out across every consumer of the poisoned artifact.

### Where It Appears (affected stacks/components)

- **Package managers**: `npm`/`pnpm`/`yarn` and `pip`/`poetry`/`uv` — anything that resolves and installs from a registry.
- **Registries**: public npmjs.com and PyPI; private/scoped registries; mirrors. Misconfigured private-registry priority is the root of dependency confusion.
- **Install hooks**: npm lifecycle scripts (`preinstall`/`postinstall`), `setup.py`, PEP 517 build backends.
- **CI/CD**: GitHub Actions, build images, any pipeline that installs unpinned deps or third-party Actions with secrets in scope.
- **Lockfiles**: `package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, `requirements.txt`, `poetry.lock`, `uv.lock` — present-but-unverified locks still allow substitution.
- **The investing project specifically**: the Next.js/Hono npm trees deployed to Cloudflare Pages/Workers, the Python CLI's many financial/social API clients, the GitHub Actions and launchd daemons that install/update unattended.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10 2025 — A03 Software Supply Chain Failures** (its own category as of 2025).
- **OWASP Top 10 CI/CD Security Risks** — **CICD-SEC-3** Dependency Chain Abuse, **CICD-SEC-4** Poisoned Pipeline Execution, **CICD-SEC-6** Insufficient Credential Hygiene.
- **CWE-1104** Use of Unmaintained Third-Party Components · **CWE-1395** Dependency on Vulnerable Third-Party Component · **CWE-829** Inclusion of Functionality from Untrusted Control Sphere · **CWE-506** Embedded Malicious Code.
- **CVE-2024-3094** — XZ Utils backdoor (5.6.0/5.6.1, CVSS 10.0, fixed 5.6.2).
- **CVE-2025-30066** — tj-actions/changed-files compromise (through 45.0.7, fixed v46.0.1); related **CVE-2025-30154** (reviewdog/action-setup).
- **OSV.dev** and the **GitHub Advisory Database** — the data SCA tools query.

## Attack Surface & Techniques

### Attack Vectors

1. **Known-vulnerable version**: you pin a package below the fix and an attacker exploits the published CVE. Trivial to fix (upgrade), but nobody read the advisory.
2. **Typosquatting**: an attacker registers a name a hair from a popular one (`requets`/`requests`, `colourama`/`colorama`, `crossenv`/`cross-env`) hoping for a fat-fingered install. The payload runs in a lifecycle script, `setup.py`, or `__init__.py`.
3. **Dependency confusion**: your build references an *internal* package name present only on a private registry. An attacker publishes that same name on the public registry with a higher version; a flatly-configured installer prefers the higher version and pulls the attacker's package.
4. **Maintainer / account takeover**: an attacker seizes an existing trusted package (leaked token, expired maintainer domain enabling email reset, repo-jacking a renamed org) and ships malware under a name you already trust — bypassing name-based review.
5. **Install-time code execution**: the payload lives in `postinstall`/`setup.py` so it fires on install even if you never `import`/`require` the package, defeating "I'll review it before using it."
6. **Poisoned CI component**: a third-party GitHub Action (pinned by mutable tag) is retroactively repointed to malicious code that exfiltrates the runner's secrets — the tj-actions class of attack.
7. **Artifact substitution**: without hashes/signatures, a compromised mirror or MITM serves a tampered wheel/tarball matching the version string but not the reviewed bytes.

### Real-World Examples / CVEs

- **XZ Utils backdoor — CVE-2024-3094 (March 2024)**: a multi-year social-engineering operation gave a malicious co-maintainer commit rights, then planted an obfuscated backdoor in the release tarballs (not the git tree) of `liblzma` versions **5.6.0 and 5.6.1**, hooking `sshd` via systemd to enable remote code execution. CVSS **10.0**; fixed in **5.6.2** (CISA advised downgrading to a pre-5.6.0 release). The canonical example of build/maintainer compromise rather than a code-level bug.
- **tj-actions/changed-files — CVE-2025-30066 (March 2025)**: an extremely popular GitHub Action's tags were retroactively repointed to a malicious commit that dumped CI runner secrets into build logs, affecting versions **through 45.0.7**; fixed in **v46.0.1**. Related: **CVE-2025-30154** (reviewdog/action-setup). CISA-confirmed. The reason you pin Actions by full commit SHA, not by tag.
- **PyTorch `torchtriton` dependency confusion (December 2022)**: an attacker uploaded a malicious `torchtriton` to public PyPI shadowing the package PyTorch-nightly pulled from its own index; the public index took precedence, so `pip` installed the attacker's version, which read SSH keys and files from `$HOME` and exfiltrated them. The textbook dependency-confusion incident.
- **npm typosquats / hijacks (ongoing)**: campaigns squatting common misspellings (`crossenv`, `loadyaml`), plus high-profile maintainer-takeover incidents shipping credential and crypto-wallet stealers via `postinstall`. Registries remove large numbers of malicious packages continuously.

### Threat Model (who, what, severity)

| Who | Capability | What they achieve | Severity |
|-----|-----------|-------------------|----------|
| Opportunistic malware author | Publishes typosquats/malicious packages to npm/PyPI | Code execution on any dev/CI/host that mistypes or transitively pulls it | Critical |
| Targeted attacker (knows your private names) | Publishes a higher-versioned public package | Dependency confusion → install-time RCE in your build/CI | Critical |
| Account/maintainer-takeover attacker | Compromises an existing maintainer or build pipeline | Ships malware under a trusted name/Action; bypasses name-based review (XZ, tj-actions class) | Critical |
| Passive operator | Lets deps rot | Sits on known CVEs until one is exploited | High |
| Network MITM / bad mirror | Serves tampered artifacts | Swaps a wheel/tarball for a backdoored one when hashes/signatures are absent | High |

The highest-value target in the investing stack is the unattended trading host: live broker and Supabase `service_role` credentials, no human watching install logs — and the CI pipeline that can deploy to Cloudflare.

## Mitigations

### Primary Defenses

- [ ] **Pin every dependency to an exact version in a committed lockfile** (`package-lock.json`/`pnpm-lock.yaml`, `poetry.lock`/`uv.lock`, or a fully resolved `requirements.txt`) — including transitives. No floating ranges in production.
- [ ] **Verify integrity, not just versions**: rely on lockfile integrity hashes and install in CI with `npm ci` / `pip install --require-hashes` (or `uv sync --frozen`) so a tampered artifact is rejected even when the version matches.
- [ ] **Run SCA in CI and fail the build on findings**: `npm audit` / `pip-audit` / `osv-scanner` (cross-ecosystem) against the lockfile; schedule recurring scans, not just at merge.
- [ ] **Pin and isolate your registry**: a single trusted index per ecosystem; use `--index-url` (not `--extra-index-url`), scoped npm packages bound to your registry, and reserve every internal name publicly to defeat dependency confusion.
- [ ] **Disable arbitrary install scripts where feasible**: `npm ci --ignore-scripts` for trees that don't need them; prefer wheels (`--only-binary :all:`) so no `setup.py` runs.
- [ ] **Pin GitHub Actions by full commit SHA**, set workflow-level `permissions: {}` and grant least privilege per job, and use **OIDC** for short-lived cloud creds instead of stored tokens.
- [ ] **Generate and store an SBOM per release** (CycloneDX or SPDX) so "are we affected by today's CVE?" is a one-second query.
- [ ] **Adopt provenance + signatures**: target **SLSA Build L2+**, sign artifacts/images with **Sigstore Cosign**, and verify signatures at deploy.

### Secure Code Patterns

Lockfile-faithful, integrity-verified installs (the load-bearing control). On npm, `npm install` may mutate the lockfile and re-resolve; `npm ci` installs the exact locked tree and verifies integrity hashes:

```bash
# BAD: floating ranges + a mutating install. Every CI run can resolve a
# different tree, and lifecycle scripts of any package execute as your user.
# package.json
#   "dependencies": { "left-pad": "^1", "zod": "*" }
npm install
```

```bash
# GOOD: deterministic, integrity-checked install from the committed lockfile.
npm ci                      # fails if package.json and lock disagree; verifies hashes
# For trees that don't need build steps, also neutralize install-time code:
npm ci --ignore-scripts
# Audit and fail the pipeline on real findings:
npm audit --audit-level=high
```

Python equivalent — exact versions *with* cryptographic hashes:

```bash
# BAD: floating versions, no hashes. A tampered/typosquatted wheel that
# matches the version string is silently accepted.
# requirements.txt
requests
pyyaml
pip install -r requirements.txt
```

```bash
# GOOD: fully resolved, exact versions, hashes enforced.
# Generate with: uv pip compile --generate-hashes  (or pip-compile --generate-hashes)
# requirements.txt (excerpt)
requests==2.32.3 \
    --hash=sha256:55365417734eb18255590a9ff9eb97e9e1da868d4ccd6402399eaf68af20a760
pip install --require-hashes -r requirements.txt   # any mismatch aborts
# Or with uv: lockfile-first, hashes verified by default.
uv sync --frozen           # fail if uv.lock is stale; never silently re-resolve
```

Prevent dependency confusion by pinning a single index per scope:

```bash
# BAD: public index can shadow your private package if its version is higher.
pip install --index-url https://pypi.org/simple \
            --extra-index-url https://internal.example.com/simple mycompany-utils
```

```bash
# GOOD (pip): install internal packages ONLY from the trusted internal index,
# and reserve every internal name on public PyPI with a placeholder you control.
pip install --index-url https://internal.example.com/simple mycompany-utils
```

```jsonc
// GOOD (npm): bind your private scope to your registry so the public
// registry can never shadow an @yourco-scoped package. .npmrc
@yourco:registry=https://npm.internal.example.com/
//npm.internal.example.com/:_authToken=${NPM_TOKEN}
```

Harden GitHub Actions — the CI supply chain is part of *your* supply chain:

```yaml
# BAD: mutable tag (silently repointable, as in tj-actions/CVE-2025-30066),
# broad default token, secrets exposed to untrusted fork code.
on: [pull_request_target]          # runs in base context WITH secrets
permissions: write-all
jobs:
  build:
    steps:
      - uses: tj-actions/changed-files@v45   # tag = mutable = trust the maintainer forever
```

```yaml
# GOOD: pin by immutable commit SHA, least-privilege token, OIDC for cloud creds,
# and never run untrusted fork code with secrets in scope.
on: [pull_request]                 # fork PRs run WITHOUT repo secrets
permissions: {}                    # deny by default; grant per-job below
jobs:
  build:
    permissions:
      contents: read
      id-token: write              # OIDC: short-lived cloud creds, no stored secret
    steps:
      - uses: actions/checkout@b4ffde65f46336ab88eb53be808477a3936bae11  # v4.1.1, pinned SHA
      - uses: tj-actions/changed-files@v46.0.1  # post-fix; ideally pin its SHA too
```

Generate an SBOM and verify provenance/signatures at deploy:

```bash
# GOOD: machine-readable inventory (CycloneDX) per ecosystem.
npx @cyclonedx/cyclonedx-npm --output-file sbom.cdx.json      # npm
cyclonedx-py environment -o sbom.cdx.json                     # python env

# GOOD: cross-ecosystem vuln scan straight off lockfiles/SBOM.
osv-scanner --lockfile package-lock.json --lockfile requirements.txt

# GOOD: keyless-sign a release/image and verify it before deploy (Sigstore).
cosign sign $IMAGE                      # Fulcio short-lived cert + Rekor transparency log
cosign verify $IMAGE \
  --certificate-identity-regexp '^https://github.com/yourco/' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

### Defense in Depth

- **Least privilege at runtime**: a malicious dep can only steal what the process can read. Run backends/daemons as non-root with only the secrets they need; keep the Supabase `service_role` key and broker creds out of unrelated processes' environments.
- **Network egress controls**: most supply-chain payloads exfiltrate over HTTP/DNS at install or first import. Restrict outbound egress from CI and production to known destinations; an exfil that can't phone home is largely defanged.
- **Ephemeral, isolated builds**: install dependencies in clean containers/VMs without long-lived credentials. Never install untrusted code on a host holding production secrets or SSH keys. Use OIDC so the build mints short-lived tokens instead of holding standing ones.
- **Pull-through proxy with a cool-down**: serve all packages through an internal proxy that caches reviewed artifacts and quarantines brand-new releases for a few days, blunting fresh hijack/typosquat releases.
- **SLSA provenance gate**: require non-forgeable build provenance (SLSA Build L2/L3) and verify it at deploy so an artifact built outside your trusted pipeline is rejected.
- **Two-person review on dependency and lockfile changes**: lockfile diffs are security-sensitive; review *added/changed packages and new transitives*, not just version numbers.

### Detection & Monitoring

- **Continuous advisory scanning**: run `osv-scanner` / `npm audit` / `pip-audit` on a schedule against deployed lockfiles, plus GitHub Dependabot alerts, so newly disclosed CVEs against already-shipped pins surface fast.
- **Lockfile diff alerts**: alert on any change to lockfiles and on new transitive packages appearing in a PR.
- **Install/build log inspection**: watch CI for unexpected outbound connections, lifecycle scripts spawning shells, or secrets appearing in logs (the tj-actions tell).
- **Typosquat linting**: check your dependency list against known popular names; flag near-misses before they reach a lockfile.
- **SBOM drift**: diff the deployed SBOM against the release SBOM to catch unauthorized changes in production.
- **Signature/provenance verification failures**: treat a failed `cosign verify` or missing SLSA provenance at deploy as a hard stop, not a warning.

## How to Apply

### Decision Checklist

- Are *all* dependencies (including transitive) pinned to exact versions in a committed lockfile? If no — fix first.
- Do CI installs verify integrity (`npm ci`, `pip install --require-hashes`, `uv sync --frozen`)? If no — add it.
- Does CI run SCA (`osv-scanner`/`npm audit`/`pip-audit`) and fail on findings, on a schedule as well as at merge?
- Do you install from exactly one trusted index per ecosystem, with internal names reserved publicly and scopes bound to your registry?
- Are all GitHub Actions pinned by full commit SHA, with `permissions: {}` by default and OIDC instead of stored cloud creds?
- Do you produce an SBOM per release and rescan it when new advisories drop?
- Do you sign artifacts/images (Cosign) and verify signature + provenance (SLSA) before deploy?
- Are install/build steps running on a host that holds production or broker credentials? If yes — isolate them.

### Common Mistakes

1. **Pinning versions but not verifying integrity.** Version-only pins still allow a tampered or typosquatted artifact matching the string to install. Use `npm ci` / `--require-hashes` / `--frozen`.
2. **Using `npm install` in CI instead of `npm ci`.** `install` can mutate the lock and re-resolve; `ci` installs the exact, integrity-checked tree.
3. **Pinning GitHub Actions by tag.** Tags are mutable and were retroactively repointed in the tj-actions compromise. Pin by full commit SHA.
4. **`pull_request_target` checking out and running fork code.** It runs in the base context *with secrets* — never execute untrusted PR code under it; use `pull_request` for fork PRs.
5. **Flat `--extra-index-url` mixing private + public.** The classic dependency-confusion footgun. One index, reserve internal names publicly, bind npm scopes to your registry.
6. **Treating install as safe to run anywhere.** Lifecycle scripts and `setup.py` execute as your user — never install untrusted deps on a host with SSH keys, `.env`, or live credentials.
7. **Scanning once at merge and never again.** Today's clean lockfile is tomorrow's CVE; schedule recurring scans against deployed pins.
8. **Auto-merging Dependabot/Renovate PRs without review.** A poisoned release arrives as a tidy green PR; keep a human in the loop on dependency diffs.
9. **Ignoring transitive dependencies.** Most malicious-package incidents arrive several levels down — audit the full resolved tree.
10. **Broad `GITHUB_TOKEN` / `write-all` permissions.** A poisoned step inherits them. Default to `permissions: {}` and grant the minimum per job.

### Integration with Other Topics

- **39-secrets-management** — where the secrets a poisoned dependency or Action would steal actually live; short-lived/dynamic creds shrink the blast radius.
- **26-python-dependency-security** — the Python-specific deep dive (`pip-audit`, hash pinning, `torchtriton`) this file generalizes across ecosystems.
- **41-cicd-security** / **42-secrets-detection** (this panel) — hardening the pipeline that runs your installs and Actions, and the secret-scanning controls (`gitleaks`, TruffleHog, GitHub push protection) that catch leaks when CI hygiene fails.
- **43-cloudflare-workers-pages-security** / CI hardening — isolating builds, OIDC to Cloudflare, and egress control so a malicious install cannot phone home.
- **28-supabase-rls** — why the `service_role` key a poisoned dependency could steal is catastrophic (it bypasses RLS entirely).
- **52-securing-vibecoded-checklist** — AI-suggested `npm install`/`pip install` lines frequently include hallucinated or typosquatted package names ("slopsquatting"); never install a name an assistant invented without verifying it on the registry.
- **53-sast-dast-tools** — SAST, DAST & SCA tooling, where SCA scanners, SBOM generation, and signature verification get wired into the pipeline.

## Resources

### Essential Reading

- OWASP Top 10 (2025) — A03 Software Supply Chain Failures: https://owasp.org/Top10/2025/
- OWASP Top 10 CI/CD Security Risks: https://owasp.org/www-project-top-10-ci-cd-security-risks/
- SLSA v1.0 build levels: https://slsa.dev/spec/v1.0/levels
- GitHub Actions secure-use hardening guide: https://docs.github.com/en/actions/reference/security/secure-use

### Online Resources

- Sigstore Cosign signing/verification docs: https://docs.sigstore.dev/cosign/signing/overview/
- CycloneDX (OWASP, ECMA-424): https://cyclonedx.org/ · SPDX (Linux Foundation, ISO/IEC 5962): https://spdx.dev/
- OSV.dev and `osv-scanner` (cross-ecosystem vuln scanning): https://osv.dev/
- CISA advisory — tj-actions/changed-files (CVE-2025-30066) and reviewdog: https://www.cisa.gov/news-events/alerts/2025/03/18/supply-chain-compromise-third-party-tj-actionschanged-files-cve-2025-30066-and-reviewdog
- NVD — XZ Utils backdoor (CVE-2024-3094): https://nvd.nist.gov/vuln/detail/cve-2024-3094

### Practice Exercises

1. Convert a project to `npm ci` in CI, then corrupt one `integrity` hash in `package-lock.json` and confirm the install aborts.
2. Regenerate a `requirements.txt` with `uv pip compile --generate-hashes`, then tamper with a hash and verify `pip install --require-hashes` rejects it.
3. Stand up a private index plus a same-named public placeholder; demonstrate how `--extra-index-url` resolution differs from a single pinned `--index-url` (dependency-confusion lab).
4. Take a workflow using a tag-pinned third-party Action and convert it to SHA-pinned with `permissions: {}` + per-job grants and OIDC; confirm the deploy still works without stored cloud secrets.
5. Generate a CycloneDX SBOM for both the npm and Python trees, scan with `osv-scanner`, then sign a build artifact with `cosign` and verify it (keyless) before a mock deploy.
