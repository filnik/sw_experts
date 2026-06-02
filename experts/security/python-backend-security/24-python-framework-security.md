# Python Web Framework Security (FastAPI/Flask/Django)

> **Category**: python-backend-security · **Stack**: Python · **OWASP/CWE**: OWASP A02:2025 Security Misconfiguration, A01:2025 Broken Access Control, CWE-489 (Active Debug Code), CWE-798 (Hardcoded Credentials), CWE-942 (Permissive CORS), CWE-94 (Code Injection via Werkzeug debugger) · **Severity**: High · **Investing-relevance**: The local `investing.py` CLI and any FastAPI/Flask service that fronts Supabase or broker APIs inherit these framework defaults; a left-on `DEBUG`, a hardcoded `SECRET_KEY`, or `allow_origins=["*"]` would expose Alpaca/Telegram secrets and the Supabase `service_role` key.

## Profile

### What It Is

Python's three dominant web frameworks — **Django**, **Flask**, and **FastAPI** (on Starlette) — ship with sensible defaults *for development* that become liabilities *in production*. This file is about **configuration security**: the small set of settings and middleware that decide whether your service leaks its source, signs sessions with a guessable key, hands its API to any origin on the internet, or exposes an interactive RCE console.

These are not exotic vulnerabilities. They are the boring, high-frequency mistakes that scanners find first: `DEBUG=True` in prod, a `SECRET_KEY` committed to git, CORS set to `*`, and missing security headers. Framework-specific auth wiring (FastAPI dependencies, Flask before-request hooks) is covered here too, because misapplied it is the fastest path to broken access control.

### Why It Matters (impact / blast radius)

- **Information disclosure → full compromise.** Django's `DEBUG=True` renders a stack-trace page that dumps settings, environment variables, SQL queries, and a partial `SECRET_KEY` to anyone who triggers a 500. Flask's debug mode runs the **Werkzeug interactive debugger**, which on an unhandled exception exposes a Python console in the browser — that is **remote code execution**, not just an info leak.
- **Session forgery.** Both Django and Flask sign session cookies with `SECRET_KEY`. If the key is weak, default, or leaked, an attacker forges arbitrary sessions — including admin — and Django's signed-cookie features (password-reset tokens, messages) all fall.
- **Cross-origin data theft.** A permissive CORS policy lets a malicious page read authenticated API responses from the victim's browser. The combination `allow_origins=["*"]` with `allow_credentials=True` is the canonical mistake — and it is *not* defused by the framework: Starlette's `CORSMiddleware` silently **reflects the requesting `Origin`** into `Access-Control-Allow-Origin` and still sends `Access-Control-Allow-Credentials: true`, so *any* site can perform credentialed cross-origin reads (the exact bug in the glances `GHSA-9jfm-9rc6-2hfq` advisory). An explicit allow-list is mandatory — more below.
- **Blast radius for the investing stack:** a FastAPI/Flask layer in front of Supabase typically holds the `service_role` key (RLS bypass) and broker tokens. A debug leak or forged session there is game over for the whole database and portfolio.

### Where It Appears (affected stacks/components)

- **Django**: `settings.py` (`DEBUG`, `SECRET_KEY`, `ALLOWED_HOSTS`, `SECURE_*`, `CSRF_*`, `SESSION_COOKIE_*`), `django-cors-headers`, deployment WSGI/ASGI config.
- **Flask**: `app.config` (`SECRET_KEY`, `DEBUG`), `app.run(debug=...)`, `flask-cors`, `flask-talisman` for headers, the Werkzeug debugger.
- **FastAPI / Starlette**: `CORSMiddleware`, `TrustedHostMiddleware`, dependency-based auth (`Depends`, `Security`, `OAuth2PasswordBearer`), Pydantic request models, `--reload` and OpenAPI docs exposure.
- **Adjacent**: reverse proxies (nginx/Caddy) and edge platforms (Cloudflare) that may add or strip headers, and the secret store (env vars, Cloudflare secrets, a vault) feeding `SECRET_KEY`.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP A02:2025 Security Misconfiguration** — the umbrella for debug-on, default secrets, permissive CORS, missing headers.
- **OWASP A01:2025 Broken Access Control** — misapplied FastAPI auth dependencies.
- **CWE-489** Active Debug Code; **CWE-215** Information Exposure Through Debug Information; **CWE-798** Use of Hard-coded Credentials; **CWE-942** Permissive Cross-domain Policy; **CWE-94** Code Injection (Werkzeug debugger console).
- Django deployment checklist — https://docs.djangoproject.com/en/stable/howto/deployment/checklist/
- FastAPI CORS — https://fastapi.tiangolo.com/tutorial/cors/

## Attack Surface & Techniques

### Attack Vectors

- **Trigger a 500 with DEBUG on.** Send malformed input to force an unhandled exception; read the Django debug page (settings, env, query history) or pop the Werkzeug console.
- **Werkzeug debugger PIN bypass / RCE.** The debugger gates its console behind a PIN derived from machine-stable values (username, machine-id, module paths). If those leak (via a separate file-read or path-disclosure bug) the PIN is computable, and on an exposed debug server the console grants full RCE. Even with the PIN, exposing the debugger publicly is reckless.
- **Forge or replay sessions.** With a known/weak `SECRET_KEY`, mint a Flask session cookie (`flask-unsign` automates brute-forcing weak keys) or a Django signed token.
- **CORS abuse.** Find an endpoint that reflects `Origin` into `Access-Control-Allow-Origin` while sending `Access-Control-Allow-Credentials: true`; host a page that fetches the victim's authenticated data cross-origin.
- **Host-header injection.** With `ALLOWED_HOSTS` unset (only enforced when `DEBUG=False`), poison password-reset links or cache keys via a spoofed `Host`.
- **Auth dependency gaps.** Hit a FastAPI route whose author forgot to attach the auth `Depends`, or relied on a dependency that returns instead of raising on failure.

### Real-World Examples / CVEs

**Jinja2 SandboxedEnvironment escape — CVE-2024-56326 and CVE-2024-56201 (both fixed in Jinja2 3.1.5, CWE-693 / code execution).** Frameworks rendering *attacker-controlled* templates inside a sandbox were not safe: **CVE-2024-56326** bypassed the sandbox via an indirect `str.format` call reachable through a custom filter; **CVE-2024-56201** was a compiler bug exploitable when the attacker controlled both the template and its filename. Two earlier XSS issues in the `xmlattr` filter — **CVE-2024-22195** (fixed 3.1.3) and **CVE-2024-34064** (fixed 3.1.4) — round out the recent Jinja2 history. **Mitigation:** upgrade to Jinja2 **≥ 3.1.5**, and never treat the sandbox as a substitute for not rendering untrusted templates at all (see file 23 on SSTI).

**PyYAML deserialization in config loaders — CVE-2017-18342, CVE-2020-1747, CVE-2020-14343.** Web apps that parse YAML config or YAML request bodies with `yaml.load()` (no safe loader) get RCE via `!!python/object/apply`. The `FullLoader` introduced as a partial fix was itself bypassable (CVE-2020-1747, then the incomplete-fix follow-up CVE-2020-14343), fully resolved in PyYAML **5.4**. **Mitigation:** always `yaml.safe_load()`.

> Verify every version before you act on it. As of this writing the precise *latest* releases of scanners like `pip-audit` and `safety` were not pinned here; check PyPI/GitHub for current versions rather than trusting a number from memory.

### Threat Model (who, what, severity)

| Vector | Who | What they want | STRIDE | Severity |
|--------|-----|----------------|--------|----------|
| DEBUG on (Django) | Anonymous scanner | Settings, env, partial SECRET_KEY | Information Disclosure | High |
| Werkzeug debugger exposed | Anonymous attacker | Interactive RCE console | Tampering / EoP | Critical |
| Weak/leaked SECRET_KEY | Authenticated user or insider | Forged admin sessions | Spoofing / EoP | Critical |
| Permissive CORS + credentials | Web attacker (malicious page) | Victim's authenticated data | Information Disclosure | High |
| ALLOWED_HOSTS unset | Anonymous attacker | Poisoned reset links, cache | Spoofing | Medium |
| Missing auth dependency | Anonymous attacker | Unauthorized API access | EoP | High |

## Mitigations

### Primary Defenses

- [ ] **`DEBUG=False` in production**, sourced from env, never hardcoded. Run `python manage.py check --deploy` in CI and fail on warnings.
- [ ] **`SECRET_KEY` from a secret store** (env var / Cloudflare secret / vault), ≥ 50 random characters, never committed, rotated on suspected leak. Distinct per environment.
- [ ] **Explicit CORS allow-list** — enumerate trusted origins; never `*` when credentials are sent. Do **not** rely on the framework to catch this: Starlette/FastAPI does *not* reject `allow_origins=["*"]` + `allow_credentials=True` — it silently reflects the caller's `Origin` and sends credentials anyway, so you must enumerate origins yourself. Do not work around it with a reflecting regex either.
- [ ] **`ALLOWED_HOSTS` / `TrustedHostMiddleware`** set to your real hostnames.
- [ ] **Security headers**: HSTS, `X-Content-Type-Options: nosniff`, `X-Frame-Options`/CSP `frame-ancestors`, a Content-Security-Policy. Use Django's `SECURE_*` settings, `flask-talisman`, or middleware.
- [ ] **Secure cookies**: `SESSION_COOKIE_SECURE`, `SESSION_COOKIE_HTTPONLY`, `CSRF_COOKIE_SECURE`, `SESSION_COOKIE_SAMESITE="Lax"` (or `Strict`).
- [ ] **Auth as a required dependency** on every protected FastAPI route; the dependency must **raise `HTTPException`**, not return a falsy value.
- [ ] **Disable/secure interactive debuggers** in prod (`debug=False`, never run the dev server as the prod server) and gate OpenAPI docs if the API is non-public.
- [ ] **Pin and scan dependencies** (`pip-audit`), keeping Jinja2 ≥ 3.1.5 and PyYAML ≥ 5.4.

### Secure Code Patterns

**Django settings — driven by environment, fail-closed.**

```python
# BAD — debug on, hardcoded key, wildcard hosts (settings.py)
DEBUG = True
SECRET_KEY = "django-insecure-3kf9...committed-to-git"
ALLOWED_HOSTS = ["*"]
```

```python
# GOOD — everything from the environment; safe production defaults
import os

DEBUG = os.environ.get("DJANGO_DEBUG", "false").lower() == "true"

SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]  # KeyError on boot if missing — fail loud
if not DEBUG and len(SECRET_KEY) < 50:
    raise RuntimeError("SECRET_KEY too short for production")

ALLOWED_HOSTS = os.environ["DJANGO_ALLOWED_HOSTS"].split(",")  # e.g. "app.example.com"

# Transport + cookie hardening (only effective behind TLS)
SECURE_SSL_REDIRECT = not DEBUG
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SECURE = True
# If TLS terminates at a proxy/edge (Cloudflare), trust its forwarded scheme:
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
```

**Flask — secret from env, debugger off in prod.**

```python
# BAD — debug server in production = browser RCE console; default-ish key
app.config["SECRET_KEY"] = "change-me"
app.run(host="0.0.0.0", debug=True)
```

```python
# GOOD — strong key from env; never serve with the dev server / debugger
import os
from flask import Flask

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ["FLASK_SECRET_KEY"],   # >= 32 random bytes, hex/base64
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)
# Production is served by gunicorn/uvicorn, NOT app.run().
# Generate a key once:  python -c "import secrets; print(secrets.token_hex(32))"
```

**FastAPI CORS — explicit origins, never `*` with credentials.**

```python
# BAD — any site can read authenticated responses
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,   # NOT safe: Starlette reflects the caller's Origin and
                              # still sends creds — any site can read the response.
    allow_methods=["*"],
    allow_headers=["*"],
)
```

```python
# GOOD — allow-list from env, mirroring the investing CORS pattern
import os
from fastapi.middleware.cors import CORSMiddleware

ALLOWED_ORIGINS = os.environ["ALLOWED_ORIGINS"].split(",")  # e.g. "https://stockpickers.app"

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)
```

**FastAPI dependency-based auth — must raise, applied per route.**

```python
# BAD — dependency returns None on failure; route still runs for anonymous callers
from fastapi import Depends, Header

def maybe_user(authorization: str | None = Header(default=None)):
    if authorization == "Bearer secret":
        return {"sub": "admin"}
    return None  # caller proceeds with user=None — broken access control

@app.post("/api/regenerate")
def regenerate(user=Depends(maybe_user)):
    ...  # no check that user is not None
```

```python
# GOOD — timing-safe bearer check that RAISES; declared on every protected route
import os, secrets
from fastapi import Depends, Header, HTTPException, status

EXPECTED = os.environ["FULLSCAN_SECRET"].encode()

def require_bearer(authorization: str | None = Header(default=None)) -> None:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing bearer")
    token = authorization.removeprefix("Bearer ").encode()
    # constant-time comparison avoids a timing oracle on the token
    if not secrets.compare_digest(token, EXPECTED):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "invalid token")

@app.post("/api/regenerate", dependencies=[Depends(require_bearer)])
def regenerate():
    ...  # only reached when the bearer is valid
```

**Add security headers (FastAPI middleware) and trusted hosts.**

```python
# GOOD — minimal header baseline + host validation
from starlette.middleware.trustedhost import TrustedHostMiddleware

app.add_middleware(TrustedHostMiddleware, allow_hosts=["api.stockpickers.app"])

@app.middleware("http")
async def security_headers(request, call_next):
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    resp.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    return resp
```

### Defense in Depth

- **Fail loud on boot.** Read secrets with `os.environ["KEY"]` (raises) rather than `.get()` with a default — a missing key should crash the process, not silently fall back to an insecure value. This is the antidote to the `core/config.py` hardcoded-`FRED_API_KEY` anti-pattern.
- **Two layers of CORS-equivalent trust.** Even with a correct allow-list, your auth must not rely on the browser honoring CORS; CORS protects *browsers*, not your server. Keep server-side bearer/session checks regardless.
- **Edge + app headers.** Set headers at the framework *and* at the proxy/edge (Cloudflare), so a misconfigured app still inherits a baseline.
- **Least-privilege keys behind the framework.** If the service uses the Supabase `service_role` key, isolate that code path; never let a debug leak or forged session reach it.
- **Rate limiting** (e.g. `slowapi` for FastAPI/Starlette) on auth and write endpoints — the investing POST endpoints currently have none.

### Detection & Monitoring

- **CI gate:** `python manage.py check --deploy` for Django; a startup assertion that `DEBUG is False` and `len(SECRET_KEY) >= 50` in prod.
- **Secret scanning:** `gitleaks`/`trufflehog` and GitHub push protection to catch committed `SECRET_KEY`s and API keys.
- **Dependency scanning:** `pip-audit` in CI (alerts on vulnerable Jinja2/PyYAML/Starlette).
- **Runtime:** alert on 500-rate spikes (debug-page probing), on any response where `Access-Control-Allow-Origin` is `*` or reflects an unexpected origin, and on requests with unexpected `Host` headers.
- **External check:** scan the deployed app with `testssl.sh`/securityheaders.com and verify the debug page is *not* reachable.

## How to Apply

### Decision Checklist

- Is `DEBUG`/`debug` driven by env and **False** in every non-dev deployment?
- Does `SECRET_KEY` come from a secret store, is it ≥ 50 chars, unique per env, and absent from git history?
- Is CORS an explicit allow-list, and have you confirmed it is never `*` with credentials?
- Is `ALLOWED_HOSTS` / `TrustedHostMiddleware` set to real hostnames?
- Are HSTS, nosniff, frame-ancestors, and a CSP present in responses?
- Does every protected FastAPI/Flask route attach an auth dependency that **raises** on failure?
- Is the production server a real WSGI/ASGI server (gunicorn/uvicorn), never the dev server or Werkzeug debugger?
- Are Jinja2 (≥ 3.1.5), PyYAML (≥ 5.4), and Starlette current, and is `pip-audit` in CI?

### Common Mistakes

1. **Leaving `DEBUG=True` in production** because it was convenient locally — the single most common Django finding, and an instant settings/env leak.
2. **Hardcoding or committing `SECRET_KEY`** (including the `django-insecure-` placeholder from `startproject`), enabling session forgery forever until rotated.
3. **`allow_origins=["*"]` with credentials**, assuming the framework will block it (Starlette instead reflects the caller's `Origin`), or using a regex that reflects any `Origin` — all defeat CORS entirely.
4. **Forgetting `ALLOWED_HOSTS`**, which Django only enforces when `DEBUG=False`, leaving host-header injection open.
5. **Running the Flask/Werkzeug or Django dev server in production**, exposing the interactive debugger (RCE) or weak threading.
6. **Auth dependencies that `return None` instead of raising**, so unauthenticated callers fall through to the handler.
7. **Trusting Pydantic as a sanitizer** — it validates and coerces types but does **not** escape SQL or HTML; you still parameterize queries and encode output.
8. **Defaulting secrets with `os.environ.get("KEY", "fallback")`**, hiding misconfiguration and shipping a known key.

### Integration with Other Topics

- **21-pickle-deserialization** / **22-command-sql-injection** / **23-jinja2-ssti** — the injection and deserialization classes referenced above; this file is the configuration layer around them.
- **11-security-headers-csp** — the canonical header/CSP guidance these middlewares implement.
- **34-bearer-token-auth** / **35-mfa-passkeys** — how the FastAPI `require_bearer` dependency fits a broader auth model.
- **16-nextjs-middleware-authz** — the front-end counterpart; CORS must agree on both sides.
- **28-supabase-rls** / **30-service-role-key** — what sits behind a Python API that holds the `service_role` key.
- **39-dependency-scanning** / **40-secret-management** — `pip-audit`, gitleaks, and where `SECRET_KEY` should actually live.
- **52-securing-vibecoded-checklist** — apply this checklist when a framework app is AI-generated.

## Resources

### Essential Reading

- Django deployment checklist (and `check --deploy`) — https://docs.djangoproject.com/en/stable/howto/deployment/checklist/
- Django security overview — https://docs.djangoproject.com/en/stable/topics/security/
- FastAPI CORS tutorial — https://fastapi.tiangolo.com/tutorial/cors/
- FastAPI security / dependencies — https://fastapi.tiangolo.com/tutorial/security/
- Flask security considerations — https://flask.palletsprojects.com/en/stable/web-security/

### Online Resources

- OWASP Top 10:2025 (A02 Security Misconfiguration) — https://owasp.org/Top10/2025/
- OWASP Secure Headers Project — https://owasp.org/www-project-secure-headers/
- Jinja2 CVE-2024-56326 advisory — https://nvd.nist.gov/vuln/detail/CVE-2024-56326
- PyYAML `yaml.load` deprecation note — https://github.com/yaml/pyyaml/wiki/PyYAML-yaml.load(input)-Deprecation
- `flask-talisman` (security headers for Flask) — https://github.com/wntrblm/flask-talisman
- `pip-audit` — https://github.com/pypa/pip-audit

### Practice Exercises

1. **Debug leak.** Run a Django app with `DEBUG=True`, trigger a 500, and screenshot what is exposed; flip to `DEBUG=False`, set `ALLOWED_HOSTS`, and re-run `manage.py check --deploy` until clean.
2. **Forge a session.** Sign a Flask session cookie with a weak `SECRET_KEY` using `flask-unsign`, then replace the key with `secrets.token_hex(32)` and confirm forgery fails.
3. **CORS lab.** Stand up a credentialed FastAPI endpoint with `allow_origins=["*"]` and `allow_credentials=True`, then `curl -H "Origin: https://evil.example" -I` it and confirm Starlette **reflects** `evil.example` into `Access-Control-Allow-Origin` alongside `Access-Control-Allow-Credentials: true` (it does *not* block you). Switch to an env-driven allow-list and verify a disallowed origin is now refused in the browser.
4. **Auth dependency.** Write a FastAPI route protected by a bearer dependency that *returns* on failure; demonstrate the bypass, then refactor it to **raise** and re-test.
5. **Header baseline.** Add the security-headers middleware and `TrustedHostMiddleware`, then verify the result on securityheaders.com (or via `curl -I`).
