# Secrets Detection & Leak Response

> **Category**: secrets-supply-chain · **Stack**: Cross · **OWASP/CWE**: CWE-798 (Hardcoded Credentials), CWE-540 (Inclusion of Sensitive Info in Source Code), CWE-312 (Cleartext Storage), OWASP CICD-SEC-6 (Insufficient Credential Hygiene) · **Severity**: Critical · **Investing-relevance**: The Python CLI keeps Alpaca/Telegram/FRED/Finnhub keys in `.env`, ships a hardcoded `FRED_API_KEY` fallback in `core/config.py`, and the Worker holds the Supabase `service_role` key and `FULLSCAN_SECRET`/`GEOMONITOR_TOKEN` bearers — any one of these in a commit, log, or CI artifact is a rotate-now event.

## Profile

### What It Is

Secrets detection is the practice of *finding* credentials (API keys, DB passwords, signing keys, OAuth client secrets, service-role tokens, cookies) before — and after — they leak into source control, logs, CI artifacts, or container images. Leak response is the playbook you execute the moment one is found exposed.

The two halves are inseparable:

- **Detection** — automated scanners (`gitleaks`, `trufflehog`, `detect-secrets`), pre-commit hooks, full git-history sweeps, and platform-side scanning (GitHub secret scanning + push protection) that catch high-entropy strings and known key prefixes (`sk-`, `AKIA`, `xoxb-`, `ghp_`, `eyJ…`, Supabase JWTs).
- **Response** — the moment a real secret is found: **rotate first** (a leaked secret is compromised the instant it touches a repo, log, or CI run), then revoke the old credential, audit for abuse, and only *then* consider history rewriting (which never substitutes for rotation).

The governing truth: **a secret that has been committed — even if you delete it in the next commit — is permanently in git history and must be rotated, not just removed.** Removal hides the embarrassment; rotation removes the risk.

### Why It Matters (impact / blast radius)

Leaked secrets are the cheapest possible foothold for an attacker — no exploit, no skill, just a `grep`. The blast radius depends on the key:

- A leaked **Supabase `service_role` key** bypasses RLS entirely: full read/write to `scan_runs`, `picks`, `user_profiles` for every user.
- A leaked **broker key** (Alpaca) can read positions, place, and cancel trades — direct financial loss.
- A leaked **bearer** (`FULLSCAN_SECRET`, `GEOMONITOR_TOKEN`) lets anyone call `POST /api/regenerate` or `/api/geomonitor/event` — and those endpoints have **no rate limiting**, so abuse scales freely.
- A leaked **session/cookie file** (X, Telethon) is account takeover for that platform.

Speed of exploitation is the killer fact: automated bots clone public repos and scan pushes within **seconds to minutes**. GitHub's own data and multiple studies show credentials being used by attackers in minutes of a public push. There is no "I'll rotate it later" window.

### Where It Appears (affected stacks/components)

- **Git repos & history** — committed `.env`, a filled-in `.env.example`, a key pasted into a test, a private key in a fixture.
- **CI/CD logs** — `echo "$SECRET"`, `set -x`, or a malicious dependency/action dumping `env` (see tj-actions, below).
- **Container images** — secrets baked into a build layer (`ENV API_KEY=…`) survive `rm` in a later layer, just like git.
- **Client bundles** — a secret accidentally exposed via a `NEXT_PUBLIC_*` var or inlined into the Next.js client bundle.
- **Local state** — `portfolio_state.json`, cookie jars, `.env` files synced to iCloud/Dropbox/Time Machine.
- **Issue trackers, chat, screenshots** — pasted into a Slack thread or a GitHub issue.

### Key References (OWASP/CWE/CVE IDs)

- **CWE-798** — Use of Hard-coded Credentials.
- **CWE-540** — Inclusion of Sensitive Information in Source Code.
- **CWE-312** — Cleartext Storage of Sensitive Information.
- **OWASP Top 10 CI/CD Security Risks — CICD-SEC-6** — Insufficient Credential Hygiene.
- **CVE-2025-30066** — tj-actions/changed-files compromise that dumped CI secrets to logs (covered below).

## Attack Surface & Techniques

### Attack Vectors

1. **Public-repo / push scraping.** Bots watch the GitHub event firehose and scan every push for key-shaped strings within seconds. A force-push or a quick "oops, deleted it" does not help — the commit object is already replicated.
2. **Git-history mining.** A secret deleted from `HEAD` still lives in old commits, dangling blobs, stashes, and reflogs. `trufflehog git` / `gitleaks detect` walk the entire history exactly because attackers do.
3. **CI log exfiltration.** Untrusted PR code or a compromised third-party action prints `env`/`printenv` to the build log; logs are often world-readable on public repos. This is OWASP **CICD-SEC-4 (Poisoned Pipeline Execution)** + **CICD-SEC-6**.
4. **`.env.example` poisoning.** Someone fills the example with real values "to test," commits it; scanners and reviewers skip `*.example` by habit.
5. **Container-layer leakage.** `docker history` / `dive` exposes secrets set with `ENV`/`ARG` in any layer, even if a later layer deletes the file.
6. **Client-side exposure.** A Next.js `NEXT_PUBLIC_` prefix (or accidental import of a server secret into a Client Component) ships the value to every browser.
7. **Scanner evasion / fatigue.** Base64-encoding, splitting a key across lines, or burying it among thousands of false positives so the real one is ignored.

### Real-World Examples / CVEs

- **CVE-2025-30066 — tj-actions/changed-files (March 2025).** The popular GitHub Action was compromised: existing tags were retroactively repointed to a malicious commit that dumped CI runner secrets (env vars / memory) into build logs. **Affected: versions through 45.0.7; fixed in v46.0.1.** A related compromise, **CVE-2025-30154**, hit `reviewdog/action-setup`. CISA confirmed both. The lesson that maps straight to this topic: any secret that passed through an affected runner must be **rotated**, because it was exposed in logs — and actions must be **pinned by full commit SHA**, not by a mutable tag. (See https://www.cisa.gov/news-events/alerts/2025/03/18/supply-chain-compromise-third-party-tj-actionschanged-files-cve-2025-30066-and-reviewdogaction)
- **`ctx` PyPI package hijack (May 2022).** A hijacked dependency exfiltrated `os.environ` — the canonical demonstration that secrets in env vars become supply-chain loot. Documented incident, not a CVE.
- **The hardcoded-fallback class (CWE-798).** The `investing` repo's `core/config.py` ships a hardcoded `FRED_API_KEY` fallback — a live key readable by anyone with repo (or history) access. This is a weakness class, not a CVE; do not cite a fake CVE number for "leaked secret."

> Accuracy note: most secret-leak incidents are *weakness classes* (CWE-798/CWE-540), not individual CVEs. CVE-2025-30066 is cited here because the leak vector (secrets dumped to CI logs) and the response (rotate everything that touched the runner) are exactly this topic.

### Threat Model (who, what, severity)

| Who | Capability | What they get | Severity |
|-----|-----------|---------------|----------|
| Opportunistic bot | Scrapes public pushes in seconds | Any committed key, used within minutes | Critical |
| History miner | Clones repo, walks all commits | Secrets deleted from `HEAD` but live in history | High |
| Compromised CI action | Runs in your pipeline | Everything the runner's `env` holds (CVE-2025-30066) | Critical |
| Insider / contractor | Repo read access | Hardcoded fallbacks, `.env` in history | High |
| Image puller | Pulls a container image | Secrets baked into any build layer | High |
| Browser visitor | Loads the web app | Anything mis-prefixed `NEXT_PUBLIC_` | Medium–Critical |

## Mitigations

### Primary Defenses

- [ ] **Pre-commit secret scanning on every dev machine.** Wire `gitleaks` (or `detect-secrets`) into `.pre-commit-config.yaml` so secrets are blocked *before* they reach a commit.
- [ ] **CI secret scanning that fails the build.** Run `gitleaks detect` (full history) and/or `trufflehog` in CI as a required check; a hit blocks merge.
- [ ] **Enable GitHub push protection + secret scanning.** Free and default-on for public repos; it rejects pushes containing recognized secret formats before they land.
- [ ] **Scan history once, now.** Run a full-history sweep on every existing repo; treat each hit as "rotate, then clean."
- [ ] **Pin GitHub Actions by full commit SHA**, never by tag — the tj-actions compromise repointed tags. (See 41-cicd-security.)
- [ ] **Rotate on any exposure.** The instant a real secret is found in a repo/log/CI artifact, rotate first — every other step is secondary.
- [ ] **Keep a per-provider rotation runbook** so response is mechanical, not improvised (operationalized in 39-secrets-management).
- [ ] **`.gitignore` secret-bearing files before the first commit** — `.env`, `.env.*`, `*.pem`, `*.key`, session files, `portfolio_state.json`.

### Secure Code Patterns

**Pre-commit hook with gitleaks (blocks the commit):**

```yaml
# GOOD: .pre-commit-config.yaml — gitleaks runs on staged changes before each commit.
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.21.2          # pin a real released tag; bump deliberately
    hooks:
      - id: gitleaks
```

```bash
# GOOD: install once per clone, then it runs automatically on `git commit`.
pip install pre-commit        # or: brew install pre-commit
pre-commit install
# One-off ad-hoc scan of staged changes:
gitleaks protect --staged --redact -v
```

**detect-secrets (baseline-driven) — for repos that already contain accepted false positives:**

```bash
# GOOD: create an audited baseline, then fail on anything NEW vs. the baseline.
detect-secrets scan > .secrets.baseline      # initial scan
detect-secrets audit .secrets.baseline       # mark true/false positives interactively
# In pre-commit: the hook compares new findings against the baseline.
```

```yaml
# GOOD: detect-secrets pre-commit hook keyed to the audited baseline.
- repo: https://github.com/Yelp/detect-secrets
  rev: v1.5.0
  hooks:
    - id: detect-secrets
      args: ["--baseline", ".secrets.baseline"]
```

**TruffleHog — verified, high-signal scanning (it actively checks whether a found key is live):**

```bash
# GOOD: scan the full git history; --only-verified cuts noise to keys that actually authenticate.
trufflehog git file://. --only-verified

# Scan a container image (secrets baked into layers survive `rm`):
trufflehog docker --image=ghcr.io/acme/api:latest --only-verified

# CI gate: exit non-zero on any verified finding.
trufflehog git file://. --only-verified --fail
```

TruffleHog's live-verification is the differentiator: a *verified* hit means the credential is real and active **right now** — escalate immediately. `gitleaks` is faster and regex/entropy-based (great for the pre-commit gate); use both — fast block locally, deep verify in CI.

**CI scan that actually fails the pipeline (GitHub Actions):**

```yaml
# GOOD: required check; pinned action SHA; full-depth checkout so history is scannable.
name: secret-scan
on: [push, pull_request]
permissions: {}                       # least privilege; this job needs nothing
jobs:
  gitleaks:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@<full-40-char-commit-sha>   # pin by SHA, not @v4
        with:
          fetch-depth: 0              # full history, not a shallow clone
      - uses: gitleaks/gitleaks-action@<full-40-char-commit-sha>
```

```yaml
# BAD: shallow checkout + tag-pinned action + echoing a secret to the log.
- uses: actions/checkout@v4           # mutable tag (tj-actions class risk)
  # fetch-depth defaults to 1 → history secrets are invisible to the scanner
- run: echo "Deploying with $FULLSCAN_SECRET"   # leaks the bearer to public logs
```

**Don't expose secrets to the client (Next.js):**

```ts
// BAD: NEXT_PUBLIC_ inlines the value into the browser bundle — anyone can read it.
const serviceKey = process.env.NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY; // shipped to every visitor
```

```ts
// GOOD: server-only secret; never prefixed NEXT_PUBLIC_, only read in server code/Route Handlers.
// Reading this in a Client Component will be undefined at runtime — by design.
const serviceKey = process.env.SUPABASE_SERVICE_ROLE_KEY; // server-only; injected via platform secret
```

### Defense in Depth

- **Layered scanning.** Pre-commit (`gitleaks`, fast) + CI (`gitleaks detect` full history + `trufflehog --only-verified`) + platform (GitHub push protection). One layer fails open; three rarely do.
- **Short-lived / dynamic credentials.** Prefer OIDC-issued cloud creds and dynamic secrets (Vault leasing) over long-lived static keys, so a leak has a small time window. (See 39-secrets-management.)
- **Least-privilege keys per environment.** Distinct dev/staging/prod keys; read-only scopes where the provider supports them, so one leak isn't total.
- **Scan more than git.** Container images, S3/R2 buckets, and CI logs all hold secrets — `trufflehog` scans all of them.
- **Block at the platform edge.** Push protection stops the secret reaching the server at all; scanning after the push is already too late for public repos.

### Detection & Monitoring

- **Pre-commit:** `gitleaks protect --staged` / `detect-secrets` — block before commit.
- **Push:** GitHub push protection rejects recognized secrets at `git push`.
- **CI:** `gitleaks detect` (history) + `trufflehog --only-verified --fail` as required checks.
- **Platform secret scanning:** GitHub partner-pattern alerts; with GitHub Secret Protection (paid tier) you also get validity checks (is this key live?) and metrics.
- **Provider-side anomaly alerts:** enable usage/login alerts on Supabase, Alpaca, cloud IAM — a leaked key often shows as a spike from a new IP/region.
- **Rotation drills:** rehearse the per-provider rotation runbook so the response path is warm.

## How to Apply

### Decision Checklist

- Does **every repo** have a pre-commit secret hook *and* a CI scan that **fails the build**?
- Is **GitHub push protection** enabled on public repos (and Secret Protection considered for private)?
- Has the **full history** been swept at least once, with each hit triaged to rotate-or-false-positive?
- Are GitHub Actions **pinned by commit SHA**, and is `GITHUB_TOKEN` least-privilege (`permissions: {}`)?
- When a secret leaks, is the **first action rotation** — not history rewriting?
- Do you **revoke the old credential and audit its usage** (logs, provider dashboards) after rotating?
- Is there a **documented runbook per provider** (Supabase service-role, Alpaca, Cloudflare bearers, Telegram)?

### Leak Response Playbook (run in this order)

1. **Rotate first.** Generate a new credential and deploy it everywhere it's used. The exposed one is compromised — assume it's already in an attacker's database.
2. **Revoke the old one.** Explicitly invalidate the leaked credential at the provider so it can never be used again; don't rely on it merely being unused.
3. **Audit usage.** Check provider logs, access logs, and billing for unauthorized use during the exposure window. For a leaked Supabase service-role key, review writes/reads across `scan_runs`, `picks`, `user_profiles`.
4. **Contain blast radius.** Look for lateral movement: did the same machine/CI hold other secrets? Rotate anything that shared the runner (the tj-actions lesson).
5. **Then consider history rewrite.** Only after rotation/revocation, optionally scrub the value from history with `git filter-repo` (or BFG) and force-push — coordinating with every collaborator. **History rewriting is hygiene, never the fix; a rotated key makes the old commit harmless.**
6. **Post-mortem & prevent.** Add the leaked pattern to scanners, close the gap that let it through (missing hook, unprotected push), and record the incident.

```bash
# GOOD: scrub a value from ALL history AFTER it has been rotated/revoked.
# git-filter-repo is the maintained replacement for filter-branch.
pip install git-filter-repo
git filter-repo --replace-text <(printf 'OLD_LEAKED_VALUE==>***REMOVED***\n')
# Then force-push and have every collaborator re-clone. This does NOT un-leak the key
# from anyone who already cloned/scraped it — rotation is what protects you.
```

### Common Mistakes

1. **Deleting the secret in a new commit and calling it fixed.** It's still in history, stashes, and reflogs — and already scraped. Rotate.
2. **Rewriting history *instead of* rotating.** `filter-repo` hides the value from your repo, not from the bot that cloned it 30 seconds after the push. Rotation is mandatory; rewrite is optional cleanup.
3. **Shallow CI checkout (`fetch-depth: 1`).** The scanner only sees the latest commit, so historical secrets pass clean. Use `fetch-depth: 0`.
4. **Tag-pinned actions.** Mutable tags can be repointed to malicious commits (CVE-2025-30066). Pin by full commit SHA.
5. **Scanner fatigue.** Drowning real findings in unaudited false positives. Use a `detect-secrets` baseline or `trufflehog --only-verified` so a hit means something.
6. **Trusting `.env.example`.** Real values get pasted in "just to test" and committed. Keep examples to placeholders; scan them too.
7. **Forgetting non-git surfaces.** Secrets baked into container layers, dumped in CI logs, or inlined into a client bundle never touch a scanned `.py`/`.ts` file.
8. **`NEXT_PUBLIC_`-prefixing a secret.** It ships to every browser; no scanner that only watches the server will catch the exposure.

### Integration with Other Topics

- **39-secrets-management** (secrets-supply-chain) — Vault/KMS/Cloudflare secrets, dynamic/short-lived creds, and the rotation runbooks this playbook executes.
- **40-dependency-supply-chain** & **41-cicd-security** — pinning actions by SHA, OIDC over static keys, and the tj-actions (CVE-2025-30066) compromise that dumped secrets to logs.
- **27-python-secrets-and-config** (python-backend-security) — the hardcoded-fallback anti-pattern, `pydantic-settings`/`SecretStr`, and log scrubbing that *prevent* the leaks this file *detects*.
- **28-supabase-rls** & supabase service-role topics — why a leaked `service_role` key is RLS bypass and what to audit after rotation.
- **36-jwt-security** / **37-api-keys-and-tokens** — bearer hygiene for `FULLSCAN_SECRET`/`GEOMONITOR_TOKEN` and timing-safe comparison.
- **55-logging-monitoring-detection** & **56-incident-response** — keeping secrets out of logs, and the broader IR process this leak playbook plugs into.
- **52-securing-vibecoded-checklist** — scan-and-rotate line items for AI-generated code, which loves hardcoded keys and `NEXT_PUBLIC_` mistakes.

## Resources

### Essential Reading

- OWASP Top 10 CI/CD Security Risks — **CICD-SEC-6 Insufficient Credential Hygiene** (https://owasp.org/www-project-top-10-ci-cd-security-risks/).
- CWE-798 (Hardcoded Credentials), CWE-540 (Sensitive Info in Source), CWE-312 (Cleartext Storage).
- CISA alert — tj-actions/changed-files & reviewdog compromise (CVE-2025-30066 / CVE-2025-30154): https://www.cisa.gov/news-events/alerts/2025/03/18/supply-chain-compromise-third-party-tj-actionschanged-files-cve-2025-30066-and-reviewdog
- GitHub Docs — About push protection (https://docs.github.com/en/code-security/secret-scanning/introduction/about-push-protection).

### Online Resources

- `gitleaks` documentation and rule config (github.com/gitleaks/gitleaks).
- `trufflehog` documentation — detectors and `--only-verified` (github.com/trufflesecurity/trufflehog).
- `detect-secrets` (Yelp) — baselines and audit workflow (github.com/Yelp/detect-secrets).
- `git-filter-repo` docs (the maintained history-rewrite tool) and the BFG Repo-Cleaner.
- GitHub Docs — Secret scanning, partner patterns, and validity checks.

### Practice Exercises

1. **History sweep.** Run `trufflehog git file://. --only-verified` on a real repo. For each verified hit, write the exact rotation step for that provider before doing anything else.
2. **Wire the gate.** Add `gitleaks` to `.pre-commit-config.yaml` and a SHA-pinned `gitleaks-action` CI check with `fetch-depth: 0`; confirm a deliberately-committed fake key blocks both locally and in CI.
3. **Push protection drill.** Enable GitHub push protection on a test repo, attempt to push a recognized key format, and observe the rejection.
4. **Full leak-response rehearsal.** Take a *throwaway* key, commit it, then execute the playbook end-to-end: rotate → revoke → audit usage → `git filter-repo` scrub → force-push. Confirm the new key works and the old one is dead.
5. **Baseline tuning.** On a noisy repo, create a `detect-secrets` baseline, audit the findings, and verify the pre-commit hook now flags only *new* secrets, not the accepted false positives.
