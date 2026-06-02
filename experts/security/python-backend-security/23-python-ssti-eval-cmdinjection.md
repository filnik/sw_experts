# Python SSTI, eval & Command Injection

> **Category**: python-backend-security · **Stack**: Python · **OWASP/CWE**: OWASP A05:2025 Injection (A03:2021 Injection) · CWE-1336 (SSTI) · CWE-94 (Code Injection) · CWE-95 (eval Injection) · CWE-78 (OS Command Injection) · **Severity**: Critical · **Investing-relevance**: The Python CLI (`investing.py`) builds Telegram/X notification strings and shells out to local tooling; any user- or feed-controlled string reaching a template, `eval`, or `subprocess(..., shell=True)` is direct RCE on the box holding Alpaca keys and `portfolio_state.json`.

## Profile

### What It Is

This file covers the family of Python vulnerabilities where **attacker-controlled text is interpreted as code instead of data**:

- **Server-Side Template Injection (SSTI)** — user input is concatenated into a Jinja2 (or Mako/Tornado) template *source string*, so it is parsed as template syntax. From there an attacker walks Python's object graph (`__class__.__mro__.__subclasses__()`) to reach `subprocess`, `os`, or file I/O and achieve RCE.
- **`eval` / `exec` / `compile` injection** — passing untrusted strings to Python's dynamic-evaluation builtins. There is no "safe `eval`": any expression can reach arbitrary objects.
- **OS command injection** — building a shell command line by interpolating input and running it via `subprocess(..., shell=True)` or `os.system`. Shell metacharacters (`;`, `|`, `$()`, backticks, `&&`) break out into new commands.
- **Format-string / `.format()` injection** — letting an attacker supply the *format string* itself, which leaks object attributes (`{0.__class__}`) or, with logging, can be abused.

The unifying root cause is **mixing the control plane (code/template/shell grammar) with the data plane (user values)**. Every fix in this file is a variant of *keep them separate*: pass data as bound parameters, template variables, or argv list elements — never splice it into a string that an interpreter will parse.

### Why It Matters (impact / blast radius)

All four classes typically yield **Remote Code Execution** — the worst outcome in the CWE catalog.

- **Full host compromise.** An SSTI or `shell=True` injection runs with the privileges of the Python process. On the investing CLI that means read access to every `.env` secret (Alpaca, Telegram, Telethon, TruthSocial, X cookies, SimFin, Finnhub, FRED) and to `portfolio_state.json` — real, unencrypted portfolio data.
- **Lateral movement.** RCE on a Worker-adjacent build box or a CI runner exposes the Supabase `service_role` key and `FULLSCAN_SECRET`, which bypass RLS and let an attacker rewrite `scan_runs`/`picks`.
- **Data exfiltration & destruction.** `subprocess`/`os` give file read/write/delete and outbound network — exfiltrate keys, drop a reverse shell, or wipe state.
- **Sandbox is not a boundary.** Jinja2's `SandboxedEnvironment` reduces but does not eliminate risk; multiple 2024 CVEs escaped it. Treat "I sandboxed it" as defense-in-depth, never the primary control.

### Where It Appears (affected stacks/components)

- **Jinja2 / Flask** — `render_template_string`, dynamically built template source, email/notification templating, user-customizable report layouts.
- **Mako, Tornado, Django templates** — Mako is especially dangerous (executes raw Python); Django's default engine is sandboxed but `format_html`/`mark_safe` misuse and Jinja2 backends reintroduce risk.
- **`eval`/`exec`** — config "expression" fields, math/formula evaluators, naive "calculator" features, dynamic rule engines, plugin loaders.
- **`subprocess`/`os.system`/`os.popen`** — wrappers around `ffmpeg`, `git`, `pandoc`, image tools, `yt-dlp`, system commands triggered by filenames, tickers, or webhook payloads.
- **`str.format` / f-strings** — log messages, SQL (see topic 21), user-supplied template strings, i18n message catalogs.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP A05:2025 Injection** (formerly **A03:2021 Injection**).
- **CWE-1336** Server-Side Template Injection; **CWE-94** Improper Control of Code Generation; **CWE-95** eval Injection; **CWE-78** OS Command Injection; **CWE-77** Command Injection.
- Jinja2 sandbox escapes: **CVE-2024-56326**, **CVE-2024-56201** (both fixed in **Jinja2 3.1.5**); `xmlattr` XSS **CVE-2024-22195** (3.1.3) and **CVE-2024-34064** (3.1.4).

## Attack Surface & Techniques

### Attack Vectors

1. **Template source concatenation.** `render_template_string("Hello " + name)` with `name = "{{7*7}}"` renders `49` — the tell that input is being *evaluated*. Escalation:
   ```jinja2
   {{ ''.__class__.__mro__[1].__subclasses__() }}
   ```
   then index to a class exposing `subprocess.Popen` or `os.popen` and call it. Common payload skeleton:
   ```jinja2
   {{ cycler.__init__.__globals__.os.popen('id').read() }}
   {{ self.__init__.__globals__.__builtins__.__import__('os').popen('id').read() }}
   ```
2. **Sandbox escape.** Even inside `SandboxedEnvironment`, indirect access to `str.format` (CVE-2024-56326) or a malicious template+filename pair (CVE-2024-56201) regained code execution on Jinja2 < 3.1.5.
3. **`eval`/`exec` on input.** `eval(request.args["expr"])` with `expr=__import__('os').system('rm -rf /')`. `ast.literal_eval` blocks calls/attribute access but is *not* a general-purpose expression evaluator.
4. **Shell metacharacter injection.** `os.system(f"ping {host}")` with `host = "8.8.8.8; cat /etc/passwd"`. Also `$(...)`, backticks, `|`, `&&`, newline, and glob expansion.
5. **Argument injection (subtler).** Even with `shell=False`, if you build the argv from input you can inject *flags*: passing `--upload-file` or `-o ProxyCommand=...` to a tool changes its behavior. Use `--` to terminate option parsing and validate values.
6. **Format-string leak.** `"{user.__class__.__init__.__globals__}".format(user=obj)` walks to globals/secrets when the *format string* is attacker-controlled.

### Real-World Examples / CVEs

- **Jinja2 CVE-2024-56326 & CVE-2024-56201** (fixed **3.1.5**): two distinct `SandboxedEnvironment` escapes — an indirect `str.format` path and a compiler bug where an attacker who controls both template content and template filename achieves code execution. Lesson: the sandbox is a moving target; pin and patch Jinja2, and don't rely on it for untrusted templates.
- **Jinja2 `xmlattr` XSS — CVE-2024-22195 (3.1.3), CVE-2024-34064 (3.1.4):** keys with spaces/special chars in the `xmlattr` filter injected attributes. Output-encoding/autoescape class, not RCE, but same patch-hygiene lesson.
- **Classic SSTI chains** documented across CTF/pentest literature (HackTricks Jinja2 SSTI) show the reliable `''.__class__.__mro__[…].__subclasses__()` → `subprocess.Popen` route — assume any reachable SSTI is RCE.
- **`pickle`/`yaml.load` RCE** (see topic 22) are sibling code-injection issues: untrusted deserialization is `__reduce__`-driven code execution by design.

### Threat Model (who, what, severity)

- **Who:** unauthenticated internet attackers (web endpoints), and — critically for the investing CLI — **upstream data feeds** (Telegram/TruthSocial/X content, ticker metadata, news text) that you treat as trusted but are attacker-influenced.
- **What:** RCE, secret theft, lateral movement to Supabase/Cloudflare credentials, data destruction.
- **Severity: Critical.** Single successful injection = full process compromise. Likelihood is high wherever input touches a template, `eval`, or shell; exploitation is well-tooled and reliable.

## Mitigations

### Primary Defenses

- [ ] **Never concatenate user input into template source.** Pass it as a *variable*: `render_template("t.html", name=name)` / `template.render(name=name)`.
- [ ] **Keep autoescaping on** (Flask/Jinja2 default for `.html`); use `|e` and never blanket `|safe`/`Markup()` on user data.
- [ ] **Do not run user-authored templates at all** if avoidable. If you must, sandbox *and* isolate (separate process/container, no secrets, no network) — sandbox alone is insufficient.
- [ ] **Ban `eval`/`exec`/`compile` on any untrusted string.** For data literals use `ast.literal_eval`; for arithmetic use a dedicated safe evaluator (e.g. `simpleeval`) or an explicit AST allowlist.
- [ ] **Always use `subprocess` with a list and `shell=False`** (the default). No `shell=True`, no `os.system`, no `os.popen`.
- [ ] **Validate against an allowlist** (enum of permitted commands/paths/hosts), not a denylist of bad characters.
- [ ] **Never let the attacker supply the format string.** Use f-strings/`%`/`.format` only with *trusted* literal templates; for logging pass `%s` args, not pre-formatted strings.
- [ ] **Pin and patch Jinja2 ≥ 3.1.5** (and keep it current); track advisories with `pip-audit`.
- [ ] **Run with least privilege** (non-root, dropped capabilities, read-only FS where possible) so RCE blast radius is contained.

### Secure Code Patterns

**Jinja2 — data as variables, not source:**

```python
# BAD: user input becomes part of the template SOURCE -> SSTI -> RCE
from flask import render_template_string

def greet(name: str) -> str:
    return render_template_string("<h1>Hello " + name + "!</h1>")  # name="{{7*7}}" -> 49
```

```python
# GOOD: fixed template; user value passed as a bound variable, autoescaped
from flask import render_template_string

TEMPLATE = "<h1>Hello {{ name }}!</h1>"

def greet(name: str) -> str:
    return render_template_string(TEMPLATE, name=name)  # {{7*7}} renders literally
```

**subprocess — list args, no shell:**

```python
# BAD: shell=True + interpolation -> command injection
import os, subprocess

def fetch_chart(ticker: str) -> bytes:
    os.system(f"curl https://api.example.com/{ticker}.png -o out.png")     # ticker="x; rm -rf ~"
    return subprocess.check_output(f"convert out.png out.jpg", shell=True)  # injectable
```

```python
# GOOD: validate, then pass argv list with shell=False (default)
import re, subprocess

TICKER_RE = re.compile(r"\A[A-Z][A-Z0-9.\-]{0,9}\Z")

def fetch_chart(ticker: str) -> bytes:
    if not TICKER_RE.match(ticker):          # allowlist the shape of valid input
        raise ValueError("invalid ticker")
    subprocess.run(
        ["curl", "--", f"https://api.example.com/{ticker}.png", "-o", "out.png"],
        shell=False, check=True, timeout=30,
    )
    return subprocess.check_output(["convert", "--", "out.png", "out.jpg"], timeout=30)
```

**If a shell is genuinely unavoidable — quote every interpolated value:**

```python
# GOOD (last resort): shlex.quote each value; still prefer the list form above
import shlex, subprocess

def run_in_shell(path: str) -> None:
    cmd = f"tar czf backup.tgz {shlex.quote(path)}"
    subprocess.run(cmd, shell=True, check=True)  # quoting prevents metacharacter breakout
```

**Evaluating expressions safely:**

```python
# BAD: eval on untrusted input -> arbitrary code execution
def calc(expr: str) -> float:
    return eval(expr)   # expr="__import__('os').system('id')"
```

```python
# GOOD: literal_eval for data, or a restricted evaluator for arithmetic
import ast
from simpleeval import simple_eval  # pip install simpleeval; no names/calls by default

def parse_literal(text: str):
    return ast.literal_eval(text)            # only str/num/tuple/list/dict/bool/None

def calc(expr: str) -> float:
    return simple_eval(expr)                 # arithmetic only, no attribute/builtin access
```

**Format strings — keep the template trusted:**

```python
# BAD: attacker controls the FORMAT STRING -> attribute/secret disclosure
import logging
def log_event(user, tmpl: str):
    logging.info(tmpl.format(user=user))     # tmpl="{user.__class__.__init__.__globals__}"
```

```python
# GOOD: literal format string; untrusted values are arguments, not the template
import logging
def log_event(user, action: str):
    logging.info("user=%s action=%s", user.id, action)  # %-style args, lazy, safe
```

### Defense in Depth

- **Process/sandbox isolation:** run any user-template or expression evaluation in a separate, locked-down process or container — no secrets mounted, egress blocked, CPU/memory/time limits. RCE then lands in an empty cell.
- **Least privilege:** non-root user, read-only root filesystem, `seccomp`/AppArmor; on macOS launchd daemons, scope file access and avoid running as the login user.
- **Egress filtering:** block outbound network from worker/CLI hosts so a successful RCE can't exfiltrate `.env` secrets or reach Supabase/Cloudflare.
- **Secrets hygiene:** keep secrets out of process env where feasible, and remove the hardcoded `FRED_API_KEY` fallback in `core/config.py` (topic 39) so RCE yields less.
- **WAF/input limits:** length caps and content-type checks reduce payload room (not a primary control).

### Detection & Monitoring

- **Static analysis:** `bandit` flags `B602` (`subprocess` `shell=True`), `B605`/`B607` (`os.system`/start-process), `B102` (`exec`), `B307` (`eval`), `B701`/`B702` (Jinja2 autoescape off / Mako). Wire it into CI and fail the build.
- **Semgrep** rules for `render_template_string` with non-literal args, `eval`/`exec` on request data, and `subprocess(..., shell=True)` with f-strings.
- **Dependency scanning:** `pip-audit` (PyPA/Trail of Bits) to catch outdated Jinja2 (< 3.1.5) and other advisories; pin/hash deps.
- **Runtime signals:** alert on unexpected child processes from the Python service, outbound connections from hosts that shouldn't make them, and template render errors containing `__class__`/`__subclasses__`/`__globals__`.
- **Code review gate:** treat any new `eval`/`exec`/`shell=True`/`render_template_string(<non-literal>)` as a blocking review item.

## How to Apply

### Decision Checklist

- Is user/feed input reaching a **template source string**? → Move it to a render variable; never concatenate.
- Do you actually need to evaluate **arbitrary expressions**? → Almost never. Use `ast.literal_eval` (data) or a restricted evaluator (math). Delete `eval`/`exec`.
- Are you calling an external program? → Use `subprocess.run([...], shell=False)`. If you typed `shell=True`, justify it or remove it.
- Can the input shape be **allowlisted** (ticker, enum, path within a known dir)? → Validate first, fail closed.
- Is the **format string** ever attacker-controlled? → Make it a literal; pass values as args.
- Is Jinja2 **≥ 3.1.5** and patched? → If not, upgrade now.
- If untrusted templates/expressions are a real requirement → Is evaluation **isolated** (separate process, no secrets, no egress)?

### Common Mistakes

1. **"I sandboxed it, so it's safe."** `SandboxedEnvironment` has repeatedly been escaped (CVE-2024-56326/56201). Sandbox = defense-in-depth, not a boundary; isolate at the process level too.
2. **Using a denylist of shell metacharacters.** You will miss something (newlines, `$()`, glob, unicode). Allowlist valid input shape instead.
3. **`ast.literal_eval` as a calculator.** It rejects operators/calls — it parses *literals*, not arithmetic. Use a dedicated safe evaluator for math.
4. **`shlex.quote` on the whole command** instead of each value, or assuming it makes `eval`/templates safe. Quoting only helps the unavoidable-shell case, per argument.
5. **Forgetting argument injection** with `shell=False`. Leading `-`/`--` values become flags; terminate options with `--` and validate.
6. **Passing pre-formatted strings to `logging`** (`logger.info(f"...")` / `.format`) — both an injection surface and a perf anti-pattern; use `%s` lazy args.
7. **Blanket `|safe` / `Markup()` / `mark_safe`** on user content, reintroducing template/XSS injection after autoescape saved you.
8. **Trusting upstream feeds.** Telegram/X/news text is attacker-influenced data; never splice it into templates, shells, or `eval`.

### Integration with Other Topics

- **22-python-deserialization** — sibling RCE class (`pickle`, `yaml.load`); same "don't execute untrusted data" principle.
- **21-python-injection-sqli** — parameterized queries are the SQL-flavored version of "data, not code"; never f-string SQL.
- **24-python-framework-hardening** — Flask `debug=False` (Werkzeug debugger is an RCE console), Django `DEBUG=False`, secrets from env.
- **39-secrets-management** — minimize what RCE can steal; remove the hardcoded `FRED_API_KEY` fallback.
- **40-supply-chain-scanning** — `pip-audit`/`bandit` in CI to catch unpatched Jinja2 and `shell=True`.
- **43-cloud-edge-hardening** — least privilege and egress filtering on Workers/CLI hosts.
- **52-securing-vibecoded-checklist** — `eval`/`shell=True`/`render_template_string` are classic patterns LLM-generated code introduces; grep for them.
- **53-security-testing** — fuzzing and SAST/DAST coverage for injection sinks.

## Resources

### Essential Reading

- OWASP **Injection** cheat sheets and the **Command Injection** / **Server-Side Template Injection** pages.
- CWE entries: **CWE-1336**, **CWE-94**, **CWE-95**, **CWE-78**.
- Python docs: **`subprocess`** (Security Considerations), **`ast.literal_eval`**, **`shlex.quote`**.
- Jinja2 security/sandbox docs and the 3.1.3–3.1.5 changelog/advisories.

### Online Resources

- HackTricks — *Jinja2 SSTI* (payload chains and sandbox-escape techniques): https://hacktricks.wiki/en/pentesting-web/ssti-server-side-template-injection/jinja2-ssti.html
- PortSwigger Web Security Academy — *Server-side template injection* labs.
- NVD advisories: CVE-2024-56326, CVE-2024-56201, CVE-2024-22195, CVE-2024-34064.
- `bandit` plugin reference (B102/B307/B602/B605/B607/B701) and `pip-audit` (https://github.com/pypa/pip-audit).

### Practice Exercises

1. **Prove the SSTI.** In a throwaway Flask app, render `render_template_string("Hi " + request.args["n"])`, hit it with `?n={{7*7}}`, observe `49`, then refactor to a variable and confirm the payload renders literally.
2. **Break and fix a shell call.** Write `os.system(f"ping -c1 {host}")`, exploit it with `host="127.0.0.1; id"`, then rewrite as `subprocess.run(["ping","-c1","--",host], shell=False)` with an allowlist regex.
3. **Audit the investing CLI.** Grep for `eval(`, `exec(`, `shell=True`, `os.system`, `os.popen`, and `render_template_string` with non-literal args; classify each as safe/unsafe and remediate.
4. **Wire the gates.** Add `bandit` and `pip-audit` to CI, fail the build on B602/B307/B102 and on Jinja2 < 3.1.5, and confirm a deliberately vulnerable commit is rejected.
5. **Format-string leak.** Reproduce `"{0.__class__.__init__.__globals__}".format(obj)` disclosing globals, then fix by making the format string a trusted literal.
