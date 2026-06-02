# CI/CD Security

> **Category**: secrets-supply-chain · **Stack**: Cross · **OWASP/CWE**: OWASP CI/CD Top 10 (CICD-SEC-3 Dependency Chain Abuse, CICD-SEC-4 Poisoned Pipeline Execution, CICD-SEC-6 Insufficient Credential Hygiene), CWE-798 (Hardcoded Credentials), CWE-1104 (Use of Unmaintained Third-Party Components) · **Severity**: Critical · **Investing-relevance**: The investing repo deploys to Cloudflare Pages/Workers from CI and holds the Supabase `service_role` key, `FULLSCAN_SECRET`, and `GEOMONITOR_TOKEN`; a poisoned GitHub Actions workflow is a direct path to production secrets and a backdoored edge deployment.

## Profile

### What It Is

CI/CD security is about protecting the automated pipeline that builds, tests, and ships your code — and the secrets it holds. The pipeline is uniquely dangerous because it is *both* a trusted-code execution environment *and* a credential vault: it runs whatever is in the repo (and, with the wrong triggers, whatever a stranger puts in a pull request) while holding the keys to your cloud accounts, package registries, and signing infrastructure.

For GitHub Actions specifically the attack surface is:

- **Untrusted third-party actions** you pin with mutable tags (`@v4`), so the bytes you run today can silently change tomorrow.
- **Over-broad `GITHUB_TOKEN` permissions** — by default a token that can push commits, publish packages, and open releases is handed to every workflow.
- **Dangerous triggers** — chiefly `pull_request_target`, which runs *your* workflow code with *your* secrets but in the context of an attacker's fork PR.
- **Long-lived cloud credentials** stored as repo/org secrets (AWS access keys, GCP service-account JSON) that leak once and stay valid forever.
- **Secret exposure in logs**, where a `set -x`, an `echo $SECRET`, or a compromised step dumps credentials into a build log an attacker can read.

The modern, opinionated posture: pin actions by full commit SHA, give workflows zero permissions by default and grant the minimum per job, exchange short-lived cloud credentials via OIDC instead of storing static keys, and never run untrusted code in a context that has secrets.

### Why It Matters (impact / blast radius)

Pipeline compromise is the supply-chain attacker's dream because it sits *upstream of every user*. A backdoor injected in CI ships to production with a valid signature and a green check mark — it has bypassed code review, branch protection, and your trust model in one move. The blast radius is the union of everything the pipeline can touch: cloud infra (deploy/destroy), package registries (publish a poisoned release consumed by everyone downstream), signing keys (sign malware as you), and every secret in the environment.

This is not theoretical. The March 2025 `tj-actions/changed-files` compromise (CVE-2025-30066) had its tags retroactively repointed to a malicious commit that dumped CI runner secrets into build logs across thousands of repos. The fix required rotating every secret those runners had touched — for many orgs that meant their entire cloud-credential inventory.

In the investing stack the pipeline deploys Cloudflare Pages (the Next.js edge frontend) and the Hono Worker API, and it can reach the Supabase `service_role` key (which bypasses RLS entirely), `FULLSCAN_SECRET`, and `GEOMONITOR_TOKEN`. A poisoned workflow there means a backdoored edge deployment *and* full read/write to the production database. Severity is Critical: the attack is pre-review, reliable, and the resulting artifact is trusted.

### Where It Appears (affected stacks/components)

- **CI platforms**: GitHub Actions (the focus here), GitLab CI, CircleCI, Jenkins, Buildkite — every one runs repo-controlled code with credentials.
- **Workflow triggers**: `pull_request_target`, `workflow_run`, `issue_comment`, and any trigger that grants secrets to events an outsider can influence.
- **Third-party actions / orbs / plugins**: marketplace actions pulled by tag, transitive actions they call, and composite actions.
- **Cloud auth**: stored AWS/GCP/Azure keys vs. OIDC federation to short-lived tokens.
- **Secrets surfaces**: repo/org/environment secrets, `GITHUB_TOKEN`, and anything that ends up in `env:` or build logs.
- **Deploy targets**: Cloudflare Pages/Workers (`wrangler deploy`), container registries, package indexes (npm/PyPI publish), and release artifacts.
- **The investing project specifically**: the Pages/Workers deploy workflow, any `wrangler` step using a Cloudflare API token, and Supabase migration steps that need the `service_role` key.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10 CI/CD Security Risks** — CICD-SEC-1…10; most relevant here: **CICD-SEC-3** Dependency Chain Abuse, **CICD-SEC-4** Poisoned Pipeline Execution (PPE), **CICD-SEC-6** Insufficient Credential Hygiene.
- **CWE-798** — Use of Hard-coded Credentials.
- **CWE-1104** — Use of Unmaintained Third-Party Components (mutable, unpinned actions).
- **CVE-2025-30066** — `tj-actions/changed-files` supply-chain compromise (Mar 2025); affected through **v45.0.7**, fixed in **v46.0.1**. Related **CVE-2025-30154** (`reviewdog/action-setup`). CISA-confirmed.

## Attack Surface & Techniques

### Attack Vectors

1. **Poisoned Pipeline Execution via `pull_request_target` (CICD-SEC-4)**: a workflow triggered by `pull_request_target` runs in the *base* repo context with secrets and a writable token. If it checks out and executes the fork's code (build, test, install scripts), the attacker's PR code runs *with your secrets*. This is the single most common GitHub Actions credential-theft pattern.
2. **Compromised third-party action (CICD-SEC-3)**: you pin `some/action@v3`; the maintainer's tag is repointed (hijack, malicious release, or a re-tagged old version) to code that exfiltrates secrets. Because tags are mutable, you run the new bytes with no diff and no warning — exactly the `tj-actions` mechanism.
3. **Over-permissioned `GITHUB_TOKEN` (CICD-SEC-6)**: a workflow runs with the default broad token; a malicious or compromised step uses `contents: write` to push a backdoor commit, or `packages: write` to publish a poisoned release.
4. **Secret exposure in logs**: a step runs `echo "$TOKEN"`, enables `set -x` over a command with secrets, or passes a secret as a CLI argument visible in `ps`/logs. GitHub masks *known* secret values, but values it does not know about (a token decoded from base64, a secret concatenated into a URL) are printed in cleartext.
5. **Long-lived cloud keys as secrets**: static AWS access keys or a GCP service-account JSON stored in repo secrets. One leak (via any of the above) and the attacker has durable cloud access until someone manually rotates it.
6. **Script-injection via untrusted context**: interpolating `${{ github.event.pull_request.title }}` or a branch name directly into a `run:` shell line lets an attacker inject shell commands through PR metadata.
7. **Self-hosted runner abuse**: a non-ephemeral self-hosted runner on a public repo executes fork PR code on infrastructure that may have network access to internal systems and persists state between jobs.

### Real-World Examples / CVEs

- **`tj-actions/changed-files` (CVE-2025-30066, March 2025)**: an extremely popular GitHub Action had its version tags retroactively repointed to a malicious commit. The payload dumped the CI runner's memory — including secrets — into the workflow's build logs, where they were readable in public repos. It affected releases **through v45.0.7** and was fixed in **v46.0.1**; CISA issued an alert. The root cause set is textbook: mutable-tag pinning (CICD-SEC-3) plus secrets reachable from a compromised step.
- **`reviewdog/action-setup` (CVE-2025-30154, March 2025)**: a related compromise in the same campaign; the malicious `reviewdog` action is believed to have been the initial vector used to obtain a token that then repointed `tj-actions`.
- **`pull_request_target` token-theft class**: numerous disclosed bug-bounty findings across major open-source projects where a `pull_request_target` workflow checked out and built fork code, letting a crafted PR exfiltrate the repo's `GITHUB_TOKEN` or deploy secrets. The pattern, not a single CVE, is the lesson.
- **XZ Utils backdoor (CVE-2024-3094)**: not a CI bug per se, but the canonical reminder that a trusted upstream component (here, build-time `xz` in 5.6.0/5.6.1, fixed 5.6.2) can be subverted to compromise everything that builds against it — your pipeline trusts what it pulls.

### Threat Model (who, what, severity)

| Who | Capability | What they achieve | Severity |
|-----|-----------|-------------------|----------|
| Drive-by PR author (public repo) | Opens a fork PR | If `pull_request_target` runs fork code with secrets → full secret theft + push access | Critical |
| Compromised-action operator | Controls a marketplace action you use | Repoints a tag (CICD-SEC-3) → exfiltrates every runner secret on every consumer | Critical |
| Malicious/compromised dependency in build | Runs at install/build time | Reads `env`, dumps secrets to logs, tampers with the artifact | Critical |
| Insider / leaked PAT | Can edit workflows or read logs | Exfiltrates stored long-lived cloud keys; backdoors a workflow | High |
| Opportunistic log scraper | Reads public workflow logs | Harvests any secret a step accidentally printed | High |

The highest-value target in the investing stack is the deploy workflow: it can reach the Cloudflare deploy token and the Supabase `service_role` key, so a single PPE there is both an edge backdoor and a database-bypass.

## Mitigations

### Primary Defenses

- [ ] **Pin every third-party action to a full commit SHA**, not a tag or branch (`uses: actions/checkout@<40-hex-sha>`). SHAs are immutable; tags are not. Use Dependabot to bump SHAs with review.
- [ ] **Set `permissions: {}` at the workflow level** and grant the minimum per job (e.g., `contents: read`, or `id-token: write` only where OIDC is used). Make the default token read-only.
- [ ] **Use OIDC for cloud auth** — federate to AWS/GCP/Azure/Cloudflare for short-lived, scoped tokens. Delete long-lived access keys from secrets.
- [ ] **Never run untrusted fork code under `pull_request_target`**. Use `pull_request` for fork PRs (no secrets, read-only token). If you must label-gate and run with secrets, do it in a *separate* workflow that does not check out the PR head.
- [ ] **Protect branches and use environments**: require PR review + status checks on the default branch, and gate deploys behind GitHub *Environments* with required reviewers and scoped environment secrets.
- [ ] **Quote and avoid interpolating untrusted context into shell**. Pass `github.event.*` values through `env:` variables, never directly into a `run:` line.
- [ ] **Scope and rotate secrets**: prefer environment-scoped secrets over org-wide; rotate immediately on any suspected log exposure or action compromise.
- [ ] **Prefer ephemeral, isolated runners** (GitHub-hosted or just-in-time self-hosted) so no state or credentials persist between jobs.

### Secure Code Patterns

Pin actions by SHA, not by a mutable tag — this is what `tj-actions` defeated:

```yaml
# BAD: mutable tag. If the tag is repointed (the tj-actions/CVE-2025-30066 attack),
# you silently run attacker-controlled code with your secrets.
- uses: tj-actions/changed-files@v45
- uses: actions/checkout@v4
```

```yaml
# GOOD: pin to a full commit SHA (immutable). Comment the human-readable version.
# Dependabot can update these SHAs via reviewed PRs.
- uses: tj-actions/changed-files@a284dc1814e3fd07f2e34267fc8f81227ed29fb8 # v46.0.1
- uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2
```

Least-privilege `GITHUB_TOKEN`: deny by default, grant per job:

```yaml
# BAD: no permissions block → the workflow gets the broad default token
# (contents: write, packages: write, etc.). A poisoned step can push or publish.
name: ci
on: [push]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2
      - run: npm ci && npm test
```

```yaml
# GOOD: zero permissions at the top; grant the minimum per job.
name: ci
on: [push]
permissions: {}            # deny everything by default
jobs:
  build:
    runs-on: ubuntu-latest
    permissions:
      contents: read       # only what checkout needs
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2
      - run: npm ci && npm test
```

OIDC instead of stored long-lived cloud keys (Cloudflare deploy via short-lived auth shown as the running example; AWS/GCP follow the same `id-token: write` pattern):

```yaml
# BAD: long-lived Cloudflare API token in repo secrets. One leak = durable
# control of the account until someone manually rotates it.
- run: npx wrangler deploy
  env:
    CLOUDFLARE_API_TOKEN: ${{ secrets.CF_API_TOKEN }}
```

```yaml
# GOOD (AWS pattern): OIDC federation → short-lived credentials, nothing stored.
permissions:
  id-token: write          # required to request the OIDC JWT
  contents: read
steps:
  - uses: aws-actions/configure-aws-credentials@<sha> # pin in real use
    with:
      role-to-assume: arn:aws:iam::123456789012:role/gha-deploy
      aws-region: eu-west-1
      # no aws-access-key-id / aws-secret-access-key — OIDC mints a short-lived token
  - run: aws s3 sync ./dist s3://my-bucket
```

Do not run fork code with secrets — use the right trigger:

```yaml
# BAD: pull_request_target runs in the BASE context WITH secrets, then checks out
# and builds the attacker's fork code → straight secret exfiltration (CICD-SEC-4).
on: pull_request_target
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@<sha>
        with: { ref: ${{ github.event.pull_request.head.sha }} } # attacker code
      - run: npm ci && npm test    # runs attacker scripts with your secrets
```

```yaml
# GOOD: pull_request runs fork PRs with a READ-ONLY token and NO secrets.
on: pull_request
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@<sha>   # head checkout is safe: no secrets present
      - run: npm ci && npm test
```

Prevent script injection and log leakage:

```yaml
# BAD: untrusted PR title interpolated straight into the shell → command injection.
- run: echo "Title is ${{ github.event.pull_request.title }}"
```

```yaml
# GOOD: pass via env so the value is data, not code; never echo raw secrets.
- env:
    PR_TITLE: ${{ github.event.pull_request.title }}
  run: |
    set +x                 # never enable shell tracing over secret-bearing commands
    printf 'Title is %q\n' "$PR_TITLE"
```

### Defense in Depth

- **Environments as deploy gates**: route every production deploy through a GitHub Environment with required reviewers, a wait timer, and *environment-scoped* secrets so the Cloudflare/Supabase deploy keys exist only in the deploy job, not in PR/test jobs.
- **Branch protection + signed commits**: require reviews, passing checks, and (ideally) signed commits on `main` so a compromised token cannot quietly land a backdoor.
- **Network egress controls on runners**: most pipeline payloads exfiltrate over HTTPS/DNS. Where you control runners, restrict egress to known destinations; an exfil that cannot phone home is far less damaging. GitHub also offers step-level network policies via hardening actions.
- **Artifact signing and provenance (SLSA / Sigstore)**: sign build artifacts with Cosign (keyless, OIDC-bound) and emit provenance so downstream consumers can verify what your pipeline produced. Aim for SLSA Build Level 2+ (hosted, signed provenance). See file 40.
- **Secret managers over CI secrets**: pull deploy-time secrets from Vault / cloud KMS at runtime rather than mirroring them into GitHub secrets, so the CI store is not the single point of compromise.
- **Allowlist actions org-wide**: in GitHub org settings, restrict which actions can run (e.g., GitHub-authored + an explicit allowlist of SHA-pinned third-party actions).

### Detection & Monitoring

- **Secret scanning + push protection**: enable GitHub secret scanning with push protection so committed credentials are blocked before they land; pair with `gitleaks`/`TruffleHog` in a pre-commit hook and a scheduled scan of history. See file 42.
- **Audit-log alerts**: alert on workflow-file changes, new/changed action SHAs, new self-hosted runners, secret creation, and environment-protection changes.
- **Log inspection**: scan workflow logs for accidental secret patterns and for unexpected outbound connections during a run.
- **Action pin drift**: CI lint (e.g., `zizmor`, `actionlint`, StepSecurity Harden-Runner) that fails the build on unpinned actions, dangerous triggers, and over-broad permissions.
- **Token-usage anomalies**: watch cloud audit logs (CloudTrail / GCP audit / Cloudflare audit) for the CI identity acting outside its normal pattern — a strong post-compromise signal.

## How to Apply

### Decision Checklist

- Are all third-party actions pinned to full commit SHAs (not tags/branches)? If no — fix first.
- Does every workflow start from `permissions: {}` with per-job minimal grants? If no — add it.
- Are long-lived cloud keys replaced by OIDC short-lived credentials? If any static keys remain, justify and scope them.
- Does any workflow use `pull_request_target` (or `workflow_run`) and check out/execute untrusted code? If yes — that is a Critical finding; restructure.
- Are production deploys gated behind protected branches and GitHub Environments with reviewers and scoped secrets?
- Is any untrusted context (`github.event.*`, branch/PR titles) interpolated into `run:` shell? If yes — move it to `env:`.
- Is secret scanning with push protection enabled, and is there an incident plan to rotate on exposure?

### Common Mistakes

1. **Pinning actions by tag (`@v4`).** Tags are mutable; the `tj-actions` (CVE-2025-30066) attack repointed them. Pin the full SHA and let Dependabot propose bumps.
2. **Leaving `GITHUB_TOKEN` at its broad default.** A workflow with no `permissions` block gets write access it almost never needs. Deny by default, grant per job.
3. **Running fork code under `pull_request_target`.** This hands your secrets to a stranger's PR. Use `pull_request` for forks; isolate any secret-bearing step into a workflow that never checks out the PR head.
4. **Storing long-lived AWS/GCP/Cloudflare keys as repo secrets.** One leak is durable account access. Use OIDC; if a static token is unavoidable, scope it to the minimum and rotate on a schedule.
5. **Echoing or tracing secrets.** `echo $TOKEN`, `set -x` over a secret command, or passing secrets as CLI args exposes them in logs (especially when GitHub does not know the masked value). Never print secrets; avoid shell tracing.
6. **Interpolating untrusted context into `run:`.** PR titles/branch names can carry shell metacharacters. Pass them through `env:` so they are treated as data.
7. **No environment gate on deploys.** Without a protected Environment, any merge (or compromised token) can deploy to production. Require reviewers and scope deploy secrets to the environment.
8. **Non-ephemeral self-hosted runners on public repos.** They execute fork code on persistent infra with network reach. Use ephemeral/just-in-time runners or keep public-repo CI on GitHub-hosted runners.

### Integration with Other Topics

- **40-supply-chain-overview** — SLSA provenance and Sigstore/Cosign artifact signing that prove what your pipeline built; CI is where that provenance is generated.
- **42-secret-scanning** — gitleaks/TruffleHog/GitHub push protection that catch secrets before and after they reach the repo, complementing log-exposure controls here.
- **27-python-secrets-and-config** and **26-python-dependency-security** — the same isolate-the-build and pin-dependencies discipline on the Python side; CI runs `pip install` with secrets in scope.
- **43-cloud-edge-security** — OIDC trust configuration and egress controls on the Cloudflare/cloud side that back the short-lived credentials issued here.
- **34-owasp-api-top-10** / **35-api-authentication** — the `FULLSCAN_SECRET`/`GEOMONITOR_TOKEN` bearer tokens a poisoned pipeline could steal and how the API validates them.
- **28-supabase-rls** — why the `service_role` key reachable from the deploy workflow is so dangerous (it bypasses RLS entirely).
- **52-securing-vibecoded-checklist** — AI-generated workflows routinely default to mutable tags, broad permissions, and `pull_request_target`; review generated YAML against this file before merging.

## Resources

### Essential Reading

- OWASP Top 10 CI/CD Security Risks: https://owasp.org/www-project-top-10-ci-cd-security-risks/
- GitHub — Security hardening for GitHub Actions (secure use): https://docs.github.com/en/actions/reference/security/secure-use
- GitHub — About OIDC in GitHub Actions: https://docs.github.com/en/actions/security-for-github-actions/security-hardening-your-deployments/about-security-hardening-with-openid-connect
- CISA alert on the `tj-actions/changed-files` (CVE-2025-30066) compromise: https://www.cisa.gov/news-events/alerts/2025/03/18/supply-chain-compromise-third-party-tj-actionschanged-files-cve-2025-30066-and-reviewdogaction

### Online Resources

- StepSecurity Harden-Runner (runtime egress monitoring for Actions): https://github.com/step-security/harden-runner
- `zizmor` — static analysis for GitHub Actions security issues: https://github.com/woodruffw/zizmor
- `actionlint` — workflow linter: https://github.com/rhysd/actionlint
- SLSA v1.0 build levels: https://slsa.dev/spec/v1.0/levels
- Sigstore Cosign signing overview: https://docs.sigstore.dev/cosign/signing/overview/

### Practice Exercises

1. Take a real workflow, convert every `@tag` action reference to a SHA pin with a version comment, and configure Dependabot to keep the SHAs updated.
2. Add `permissions: {}` at the workflow top and grant minimal per-job permissions; confirm the build still passes and that a job attempting `contents: write` now fails.
3. Replace a stored cloud key with OIDC federation (AWS `configure-aws-credentials` or GCP Workload Identity) and verify the deploy works with no static secret present.
4. Build a deliberately vulnerable `pull_request_target` workflow in a throwaway repo, demonstrate fork-PR secret access, then refactor to the safe `pull_request` + gated-deploy pattern.
5. Enable secret scanning with push protection and attempt to push a fake API key; confirm the push is blocked, then practice the rotation runbook as if it had leaked in a log.
