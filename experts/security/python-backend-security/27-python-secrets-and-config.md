# Python Secrets & Configuration Hygiene

> **Category**: python-backend-security · **Stack**: Python · **OWASP/CWE**: CWE-798 (Hardcoded Credentials), CWE-532 (Sensitive Info in Logs), CWE-209 (Error Message Info Exposure), CWE-15 (External Control of Config), OWASP A02:2025 (Security Misconfiguration), OWASP A04:2025 (Cryptographic Failures) · **Severity**: High · **Investing-relevance**: The Python CLI loads Alpaca, Telegram, FRED, SimFin, Finnhub keys from `.env`; `core/config.py` ships a hardcoded `FRED_API_KEY` fallback and `portfolio_state.json` holds real positions unencrypted.

## Profile

### What It Is

Secrets and configuration hygiene is the discipline of keeping credentials (API keys, DB passwords, signing keys, OAuth client secrets, service-role tokens) out of source code, out of logs, and out of version control — and of loading runtime configuration in a predictable, auditable way.

The core failure modes are:

- **Hardcoded secrets** committed to a repo (CWE-798), including the deceptively common *hardcoded fallback* pattern: `os.getenv("FRED_API_KEY", "abc123...")`.
- **Secrets leaking into logs and tracebacks** (CWE-532, CWE-209) — a print/logger call, an unhandled exception, or a request dump that includes a bearer token or DB URL.
- **Insecure config precedence** — env vars, `.env` files, CLI flags, and defaults combined in a way where an attacker-controllable source silently overrides a trusted one (CWE-15 / env-var injection).
- **`.env` files committed or shipped** — the single most common way private keys reach GitHub.

Twelve-factor config is the north star: *store config in the environment*, strictly separate config from code, and keep secrets out of the codebase entirely.

### Why It Matters (impact / blast radius)

A leaked secret is rarely "just" a leaked secret. It is lateral movement:

- A leaked **Supabase service-role key** bypasses RLS entirely — full read/write to every table.
- A leaked **broker API key** (Alpaca) can place or cancel trades, read positions, and move money.
- A leaked **signing key** (Flask `SECRET_KEY`, JWT secret) lets an attacker forge sessions and tokens — auth is over.
- Leaked keys in Git history persist forever. Deleting the file in a later commit does **not** remove it; the secret must be rotated.

Automated scanners crawl public (and breached private) repos within minutes of a push. Treat any secret that has touched a repo, a log aggregator, or a CI artifact as compromised and rotate it.

### Where It Appears (affected stacks/components)

- **Python CLIs and services** loading `.env` via `python-dotenv`, `pydantic-settings`, `os.environ`.
- **Web frameworks**: Django `SECRET_KEY`, Flask `SECRET_KEY`, FastAPI settings objects.
- **Logging**: `logging`, `print`, structured loggers, Sentry/Datadog error capture that serializes locals.
- **Background jobs / daemons**: launchd, cron, systemd units that inherit environment.
- **Local state files**: `portfolio_state.json`, cookie jars (X, Telethon session files), credential caches.

### Key References (OWASP/CWE/CVE IDs)

- **CWE-798** — Use of Hard-coded Credentials.
- **CWE-532** — Insertion of Sensitive Information into Log File.
- **CWE-209** — Generation of Error Message Containing Sensitive Information.
- **CWE-15** — External Control of System or Configuration Setting.
- **OWASP A02:2025** — Security Misconfiguration; **A04:2025** — Cryptographic Failures.
- **The Twelve-Factor App** — Factor III: Config.

## Attack Surface & Techniques

### Attack Vectors

1. **Repo / Git history scraping.** Attackers (and bots like `trufflehog`, GitHub secret scanning) grep commits, branches, and PRs for high-entropy strings and known key prefixes (`sk-`, `AKIA`, `xoxb-`, `eyJ...`).
2. **Committed `.env`.** A missing `.gitignore` entry, or a `.env.example` that someone filled in with real values and committed.
3. **Log and traceback exfiltration.** An exception that includes a connection string, a `logger.info(f"calling {url}?api_key={key}")`, or a Flask/Werkzeug debugger left on in production (interactive RCE console, and it prints locals).
4. **Env-var injection / config precedence abuse.** A process reads `DATABASE_URL` from the environment, but an attacker who controls a lower-trust input source (a deploy webhook payload, a `.env` in a writable working dir, a CI variable) overrides it — pointing the app at an attacker-controlled DB or proxy.
5. **Hardcoded fallback keys.** `os.getenv("FRED_API_KEY", "REAL_KEY_HERE")` ships a working key in source so the demo "just works." The fallback leaks the real key to anyone who reads the code.
6. **Error pages / debug endpoints.** `DEBUG=True` in Django/Flask renders settings, env, and stack frames (with local variable values) to any visitor.
7. **Third-party telemetry.** Crash reporters and APM agents serialize request bodies, headers (`Authorization`), and frame locals — shipping secrets to a SaaS by default.

### Real-World Examples / CVEs

- **`ctx` package compromise (May 2022).** The PyPI `ctx` package was hijacked (via an expired maintainer domain) and weaponized to exfiltrate environment variables — including AWS keys — to an attacker. This is the canonical demonstration of *why secrets in env vars become supply-chain loot*: a single malicious dependency reads `os.environ` and POSTs it out. (See also `phpass` RepoJacking, same month.) These are documented incidents, not CVEs.
- **Flask/Werkzeug debugger.** Not a CVE — documented behavior: shipping `debug=True` exposes the interactive debugger PIN-protected console; with the PIN derivable or disabled, it is remote code execution and leaks every local variable (including secrets) on any traceback.
- **Hardcoded-fallback pattern in the wild.** The `investing` repo's `core/config.py` carries a hardcoded `FRED_API_KEY` fallback — a concrete instance of CWE-798. Anyone with read access to the repo (or its history) gets a live key.

> Accuracy note: secret-leakage and config issues are predominantly *weakness classes* (CWE), not single CVEs. Do not cite invented CVE numbers for "leaked .env" — there isn't one; it's CWE-798 / CWE-532.

### Threat Model (who, what, severity)

| Who | Capability | What they get | Severity |
|-----|-----------|---------------|----------|
| Opportunistic bot | Scrapes public repos/logs | Any committed/logged key, instantly | High |
| Insider / contractor | Repo read access | Hardcoded fallbacks, history secrets | High |
| Malicious dependency | Runs in your process | Everything in `os.environ` | Critical |
| Network attacker | Sees error pages | Stack traces, settings, partial config | Medium–High |
| Compromised CI | Reads CI secrets/logs | Deploy keys, registry tokens | Critical |

## Mitigations

### Primary Defenses

- [ ] **Never commit secrets.** Add `.env`, `*.env`, `.env.*`, `*.key`, `*.pem`, session/cookie files, and local state (`portfolio_state.json`) to `.gitignore` *before* the first commit.
- [ ] **No hardcoded fallbacks for secrets.** Missing required config should *fail loud at startup*, never silently fall back to a real key.
- [ ] **Load config from the environment** (12-factor). Use `.env` only for local dev convenience; inject real secrets via the platform's secret store in prod (Cloudflare Workers secrets, systemd `EnvironmentFile` with `0600`, a vault).
- [ ] **Validate config at startup** with `pydantic-settings` so a missing/blank secret crashes immediately, not mid-request.
- [ ] **Disable debug in production.** Django `DEBUG=False`; Flask/FastAPI no debug/reload. Run `python manage.py check --deploy`.
- [ ] **Scrub secrets from logs and error reporters.** Never log the raw `Authorization` header, DB URL, or key. Configure Sentry/APM `before_send` and request-body scrubbing.
- [ ] **Rotate on exposure.** Any secret that touched a repo, log, or CI artifact is burned — rotate it.
- [ ] **Scan continuously.** Run `gitleaks`/`trufflehog` in pre-commit and CI; enable GitHub secret scanning + push protection.

### Secure Code Patterns

**Hardcoded fallback (the anti-pattern) vs. fail-fast:**

```python
# BAD: hardcoded fallback ships a real key in source (CWE-798).
# Anyone reading the repo or its git history gets a live FRED key.
import os
FRED_API_KEY = os.getenv("FRED_API_KEY", "a1b2c3d4e5f6realkey")
```

```python
# GOOD: required secret, no fallback — fails loud at startup.
import os

def require_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing required secret: {name}. Set it in the environment.")
    return value

FRED_API_KEY = require_env("FRED_API_KEY")
```

**Centralized, validated settings with `pydantic-settings`:**

```python
# GOOD: one typed settings object; missing/blank secrets raise at import.
# .env is read for local dev only; real prod values come from the environment.
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",            # local convenience only
        env_file_encoding="utf-8",
        extra="forbid",             # unknown env keys are an error
    )
    fred_api_key: SecretStr        # SecretStr keeps it out of repr()/logs
    alpaca_key: SecretStr
    alpaca_secret: SecretStr
    supabase_service_role_key: SecretStr

settings = Settings()  # raises ValidationError if any field is unset

# Use .get_secret_value() only at the call site that needs the raw string:
# headers = {"Authorization": f"Bearer {settings.fred_api_key.get_secret_value()}"}
```

`SecretStr` is important: its `__repr__`/`__str__` render as `**********`, so accidentally logging `settings` or putting it in a traceback does not leak the value.

**Don't leak secrets in logs or tracebacks:**

```python
# BAD: secret in the URL ends up in logs AND in any exception/traceback.
import logging, requests
log = logging.getLogger(__name__)
def fetch(series: str, key: str):
    url = f"https://api.stlouisfed.org/fred/series?id={series}&api_key={key}"
    log.info("Fetching %s", url)            # key now in logs (CWE-532)
    return requests.get(url).json()         # url shown in traceback on error (CWE-209)
```

```python
# GOOD: key travels in headers/params, never logged; log the safe parts only.
import logging, requests
log = logging.getLogger(__name__)
def fetch(series: str, key: str):
    log.info("Fetching FRED series %s", series)     # no secret
    resp = requests.get(
        "https://api.stlouisfed.org/fred/series",
        params={"id": series, "api_key": key},      # not interpolated into a logged string
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()
```

**Redacting filter for the stdlib logger (defense in depth):**

```python
# GOOD: scrub anything that looks like a secret before it hits a handler.
# This is a backstop only — primary controls (don't log secrets, use SecretStr,
# pass keys via params/headers) come first. A regex filter will always miss cases.
import logging, re

_PATTERNS = (
    # keyword followed by = / : / whitespace, then the value
    re.compile(r"(?i)\b(api[_-]?key|token|password|passwd|secret|authorization)\b\s*[=:]?\s*\S+"),
    # "Bearer <token>" with a space (no '=' or ':')
    re.compile(r"(?i)\bbearer\s+\S+"),
    # bare JWTs (header.payload.signature)
    re.compile(r"\beyJ[\w-]+\.[\w-]+\.[\w-]+"),
)

def _scrub(value: str) -> str:
    for pat in _PATTERNS:
        value = pat.sub("***REDACTED***", value)
    return value

class RedactFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = _scrub(record.msg)
        # %s-style args (as in `log.info("Fetching %s", url)`) must be scrubbed too.
        if record.args:
            if isinstance(record.args, dict):
                record.args = {k: _scrub(v) if isinstance(v, str) else v
                               for k, v in record.args.items()}
            else:
                record.args = tuple(_scrub(a) if isinstance(a, str) else a
                                    for a in record.args)
        return True

logging.getLogger().addFilter(RedactFilter())
```

**Config precedence — make trust explicit:**

```python
# GOOD: explicit, documented precedence. Highest-trust source wins.
# Real (process) environment > .env file > built-in non-secret defaults.
# pydantic-settings already does this: os.environ overrides env_file.
# NEVER let a lower-trust source (request body, writable-dir .env) feed secrets.
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")
    log_level: str = "INFO"          # safe default OK for NON-secret config
    request_timeout_s: int = 10      # safe default OK
    database_url: SecretStr          # no default — must be supplied by env
```

The rule: **non-secret operational config may have defaults; secrets may not.** And never resolve a secret's value from an attacker-influenceable input (request data, untrusted files in the CWD).

### Defense in Depth

- **`.env.example` with placeholder values** committed to document required keys (`FRED_API_KEY=`), real `.env` git-ignored. Run `check --deploy` / a settings-validation step in CI.
- **Encrypt local state at rest.** `portfolio_state.json` and session/cookie files hold sensitive data unencrypted; restrict to `0600`, store outside the repo, and encrypt (e.g., OS keychain or `cryptography.Fernet`) if it leaves the host.
- **Least-privilege keys.** Use read-only/scoped API keys where the provider supports them; never use a write/admin key for a read-only job.
- **Separate keys per environment.** Dev, staging, prod each get distinct keys so a dev leak doesn't compromise prod.
- **Short-lived credentials** where possible (STS tokens, OAuth refresh) over long-lived static keys.

### Detection & Monitoring

- **Pre-commit:** `gitleaks protect --staged` or `trufflehog` to block secrets before they're committed.
- **CI:** `gitleaks detect` (full history scan), `bandit` (flags `hardcoded_password`, `B105`/`B106`), `pip-audit` for the dependencies that read your env.
- **Platform:** GitHub secret scanning + **push protection** (rejects pushes containing known key formats).
- **Runtime:** alert on `DEBUG=True` in prod; scrub and monitor logs for key-shaped strings; verify Sentry/APM scrubbing is on.
- **Rotation drills:** keep a documented rotation runbook per provider; practice it.

## How to Apply

### Decision Checklist

- Is this value a **secret**? → It must come from the environment with **no hardcoded fallback** and fail loud if missing.
- Is it **non-secret operational config**? → A safe default is fine; keep it in a typed settings object.
- Could this value reach a **log line or traceback**? → Wrap secrets in `SecretStr`, pass via params/headers, add a redaction filter.
- Is **debug** off in every production entrypoint (web, worker, CLI, daemon)?
- Is every secret-bearing file in **`.gitignore`** — and was it never committed earlier in history?
- Do you have **secret scanning** in pre-commit *and* CI?
- Is there a **rotation plan** for each provider, and have any exposed keys already been rotated?

### Common Mistakes

1. **Hardcoded fallback "for convenience."** `os.getenv("KEY", "realvalue")` — the most common way a real key ships in source. Always fail loud instead.
2. **Deleting a secret in a new commit and assuming it's gone.** Git history is forever; the secret is still there. Rotate it.
3. **Committing a filled-in `.env.example`.** Keep examples to placeholders only.
4. **Logging request URLs or headers wholesale.** `Authorization` and `?api_key=` end up in your log aggregator (CWE-532).
5. **Leaving `DEBUG=True` / Flask debugger on.** Leaks settings and locals to any visitor; the Werkzeug console is RCE.
6. **Trusting a low-trust source for secrets.** Reading `DATABASE_URL` from a request payload or a writable-CWD `.env` invites env-var injection (CWE-15).
7. **Storing secrets in `SecretStr` but then logging `.get_secret_value()`.** The wrapper only protects until you unwrap it — unwrap only at the exact call site.
8. **Shipping unencrypted local state** (`portfolio_state.json`, cookie jars) in a synced or backed-up directory.

### Integration with Other Topics

- **39-secrets-management** (secrets-supply-chain) — tooling, push protection, and rotation runbooks that operationalize this file.
- **40-dependency-supply-chain** — malicious deps reading `os.environ` (the `ctx` incident); `pip-audit`/lockfile hygiene.
- **28-supabase-rls** & **29-supabase-keys-and-roles** — why a leaked service-role key bypasses RLS and what blast radius that means.
- **36-jwt-security** / **37-api-keys-and-tokens** — signing-key hygiene (Flask `SECRET_KEY`, JWT secrets) and timing-safe bearer comparison.
- **21-python-injection** & **24-python-framework-defaults** — Django/Flask/FastAPI debug, `SECRET_KEY`, and `manage.py check --deploy`.
- **55-logging-monitoring-detection** — structured logging without leaking secrets; scrubbing in Sentry/APM.
- **52-securing-vibecoded-checklist** — config-hygiene line items for AI-generated code that loves hardcoded fallbacks.

## Resources

### Essential Reading

- The Twelve-Factor App — Factor III: Config (`12factor.net/config`).
- CWE-798 (Hardcoded Credentials), CWE-532 (Logs), CWE-209 (Error Messages), CWE-15 (External Config Control).
- OWASP Top 10 2025 — A02 Security Misconfiguration, A04 Cryptographic Failures.
- Pydantic Settings docs — `pydantic-settings`, `SecretStr`, env precedence.

### Online Resources

- OWASP Cheat Sheet Series — *Secrets Management* and *Logging*.
- GitHub Docs — Secret scanning and push protection.
- `gitleaks` and `trufflehog` documentation.
- Django deployment checklist (`docs.djangoproject.com` → howto/deployment/checklist).

### Practice Exercises

1. **Find the fallback.** Grep a codebase for `getenv(.*,.*)` / `environ.get(.*,.*)` and classify each default as "safe non-secret" or "dangerous secret fallback." Fix the `FRED_API_KEY` fallback to fail loud.
2. **History audit.** Run `gitleaks detect` on a repo's full history. For each hit, write the rotation step for that provider.
3. **Log leak hunt.** Add a `RedactFilter`, then deliberately log a fake `Authorization` header and confirm it's redacted; verify a raised exception over an interpolated-key URL no longer exposes the key.
4. **Settings migration.** Replace scattered `os.getenv` calls with one `pydantic-settings` `Settings` object using `SecretStr`, `extra="forbid"`, and no secret defaults; confirm the app crashes at startup when a key is blank.
5. **Debug audit.** Verify `DEBUG=False` / no debugger across every entrypoint (web, worker, CLI, launchd daemon) and that `manage.py check --deploy` (or equivalent) passes in CI.
