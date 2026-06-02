# Python SQL Injection & Query Safety

> **Category**: python-backend-security · **Stack**: Python · **OWASP/CWE**: OWASP A05:2025 Injection, CWE-89 (SQL Injection), CWE-943 (Improper Neutralization of Special Elements in Data Query Logic) · **Severity**: Critical · **Investing-relevance**: Python CLI (`investing.py`) and any Python service that reads/writes Postgres must parameterize every query; a single f-string into `picks`/`scan_runs` can leak or corrupt the whole portfolio dataset.

## Profile

### What It Is

SQL injection (SQLi) happens when untrusted input is concatenated into a SQL statement so that it changes the statement's *structure* rather than supplying only *data*. The database parses attacker-controlled text as SQL keywords, operators, or identifiers, letting an attacker read arbitrary rows, modify or delete data, escalate to other tables, or in some configurations execute commands on the database host.

The root cause is mixing **code and data in the same string**. The fix is almost always the same: send the query and the values over separate channels using **parameterized queries** (bound parameters / prepared statements), so the driver guarantees that values can never be reinterpreted as SQL.

In Python this matters at three layers:
- **Raw DB-API drivers** (`psycopg`/`psycopg2`, `sqlite3`, `mysqlclient`) where you write SQL by hand.
- **SQLAlchemy Core / `text()`** where you drop down to raw SQL for performance or features the ORM doesn't model.
- **ORMs** (SQLAlchemy ORM, Django ORM) which parameterize by default but expose escape hatches (`.raw()`, `.extra()`, `text()`, `order_by()` on user-supplied column names) that reintroduce SQLi.

### Why It Matters (impact / blast radius)

- **Confidentiality**: dump entire tables — credentials, tokens, PII, the full `picks` and `user_profiles` contents.
- **Integrity**: `UPDATE`/`DELETE`/`DROP`, stored-XSS seeding, or silent data tampering of analysis results.
- **Availability**: heavy boolean/time-based payloads, table drops.
- **Lateral movement**: read other schemas, call DB functions, in extreme cases `COPY ... PROGRAM`/extensions → RCE on the DB host.
- **Auth bypass / RLS bypass**: if a Python service connects with a privileged role (e.g., Supabase `service_role`, which bypasses Row Level Security), an injection inherits that privilege and ignores every RLS policy you wrote.

Blast radius is set by the **database role's privileges**, not by the app. A parameterization bug in a service using a superuser-equivalent role is catastrophic.

### Where It Appears (affected stacks/components)

- Hand-written SQL with `psycopg`/`psycopg2`/`sqlite3` cursors.
- `SQLAlchemy.text()` and `Connection.exec_driver_sql()`.
- Django `Model.objects.raw()`, `.extra()`, `RawSQL`, and `connection.cursor()`.
- Dynamic `ORDER BY`, `LIMIT`, column/table names, `IN (...)` lists, and `LIKE` patterns — places parameters legally can't cover, so people resort to string building.
- Reporting/analytics endpoints that accept "sort by" / "filter by" / "group by" from the client.
- Search and full-text features that interpolate the search term.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10 2025 — A05:2025 Injection** (SQLi is the canonical example).
- **CWE-89** — Improper Neutralization of Special Elements used in an SQL Command ('SQL Injection').
- **CWE-943** — Improper Neutralization of Special Elements in Data Query Logic.
- **CWE-564** — SQL Injection: Hibernate/ORM (analogous ORM escape-hatch risk).
- **OWASP SQL Injection Prevention Cheat Sheet** (parameterization is defense #1).

SQLi is a *coding pattern* vulnerability, not a single library CVE; you prevent it by API discipline, not by upgrading a dependency. (Driver/ORM CVEs do occasionally appear, but the durable defense is parameterization.)

## Attack Surface & Techniques

### Attack Vectors

1. **f-string / `%` / `.format()` interpolation** of any request-derived value into SQL — the dominant real-world cause in Python.
2. **`ORDER BY` / column-name injection**: bind parameters cannot parameterize *identifiers* (column/table names) or keywords (`ASC`/`DESC`), so devs interpolate them — classic injection point.
3. **`LIMIT`/`OFFSET` injection** when paginated values are interpolated as strings instead of validated integers.
4. **`IN (...)` list building** by joining user values with commas.
5. **`LIKE` pattern injection** — unescaped `%`/`_` (a logic/DoS issue) and full SQLi if the term itself is interpolated.
6. **Second-order SQLi**: stored input (e.g., a saved filter name) later concatenated into a query elsewhere.
7. **ORM escape hatches**: `raw()`, `extra(select=...)`, `text()` fragments concatenated from user input.
8. **Wrong placeholder style / manual quoting**: building `'%s'` with surrounding quotes and then `% value`, defeating the driver's parameterization.

### Real-World Examples / CVEs

- **The pattern, not a CVE**: the overwhelming majority of Python SQLi is application code doing `cursor.execute(f"... {user_input} ...")`. Tools like Bandit flag this as `B608` (hardcoded SQL via string construction).
- **ORM-level dynamic ORDER BY**: passing a client-supplied `sort` column straight into `queryset.order_by(request.GET["sort"])` or SQLAlchemy `order_by(text(user_col))` is exploitable; both Django and SQLAlchemy will happily render attacker text as an identifier expression.
- **Frameworks have had SQLi CVEs in `extra`/aggregation/identifier handling historically** — the defensive takeaway is identical regardless of the specific id: never feed untrusted strings into identifier/expression positions; allowlist them. (Cite a specific id only if you've verified affected/fixed versions for your installed release.)

### Threat Model (who, what, severity)

| Dimension | Detail |
|---|---|
| **Who** | Unauthenticated remote attackers (public endpoints), authenticated low-privilege users (escalation), automated scanners (sqlmap), malicious insiders. |
| **What** | Read/modify/delete data, bypass auth and RLS, exfiltrate secrets stored in the DB, pivot to DB host. |
| **Entry points** | Any HTTP/CLI/queue input that reaches a query: query params, JSON bodies, headers, filenames, webhook payloads. |
| **Severity** | **Critical** when the query runs under a privileged role or exposes PII/secrets; **High** even under least-privilege because of data loss and lateral reads. |
| **Likelihood** | High — trivial to introduce with f-strings, found instantly by automated tooling. |

## Mitigations

### Primary Defenses

- [ ] **Parameterize every query.** Never build SQL with f-strings, `%`, `.format()`, or `+` for values. Pass values as the driver's parameter argument.
- [ ] **Prefer the ORM / query builder** for normal CRUD; drop to raw SQL only when necessary and parameterize it.
- [ ] **Allowlist identifiers.** Column names, table names, sort direction, and other SQL keywords cannot be bound — validate them against a fixed, server-defined set.
- [ ] **Coerce numeric/structural inputs** (`LIMIT`, `OFFSET`, page size) to `int` and clamp ranges; bind them, don't interpolate.
- [ ] **Run with least privilege.** Use a dedicated DB role scoped to only the tables/operations needed. Never run app queries as superuser; keep Supabase `service_role` usage minimal and isolated.
- [ ] **Validate at the edge with Pydantic**, but remember Pydantic is *not* a SQL sanitizer — it shapes/coerces input; you still must parameterize.
- [ ] **Static analysis in CI** — Bandit (`B608`), plus SAST/CodeQL — to fail builds on string-built SQL.
- [ ] **Set statement timeouts and least-needed grants** so a successful injection has limited reach and runtime.

### Secure Code Patterns

**Raw psycopg — values must be bound, never interpolated.**

```python
# BAD — f-string lets the input become SQL structure
def get_picks_bad(cur, run_id: str):
    cur.execute(f"SELECT * FROM picks WHERE scan_run_id = '{run_id}'")  # BAD: SQLi
    return cur.fetchall()
```

```python
# GOOD — %s placeholders; psycopg sends values out-of-band
def get_picks_good(cur, run_id: str):
    cur.execute(
        "SELECT * FROM picks WHERE scan_run_id = %s",
        (run_id,),  # GOOD: bound parameter, value can never be parsed as SQL
    )
    return cur.fetchall()
```

> Note: `%s` here is psycopg's *placeholder*, not Python string formatting. Pass the values as the second argument — do **not** pre-format the string with `%`.

**Composing identifiers safely with psycopg (when you truly need dynamic columns).** psycopg 3 / psycopg2 provide `sql.Identifier`, which quotes/escapes identifiers correctly. Combine it with an allowlist.

```python
# GOOD — psycopg sql.Identifier + allowlist for a dynamic ORDER BY
from psycopg import sql  # psycopg2: from psycopg2 import sql

SORTABLE = {"ticker", "score", "created_at"}          # server-defined allowlist
DIRECTIONS = {"asc": sql.SQL("ASC"), "desc": sql.SQL("DESC")}

def list_picks(cur, sort_col: str, direction: str, limit: int):
    if sort_col not in SORTABLE:                       # GOOD: reject unknown identifiers
        raise ValueError("invalid sort column")
    dir_sql = DIRECTIONS.get(direction.lower())
    if dir_sql is None:
        raise ValueError("invalid sort direction")
    limit = max(1, min(int(limit), 200))              # GOOD: coerce + clamp

    query = sql.SQL("SELECT * FROM picks ORDER BY {col} {dir} LIMIT %s").format(
        col=sql.Identifier(sort_col),                 # GOOD: safely quoted identifier
        dir=dir_sql,
    )
    cur.execute(query, (limit,))                       # value still bound
    return cur.fetchall()
```

**SQLAlchemy `text()` with bound parameters.**

```python
# BAD — concatenating into text() defeats the whole point
from sqlalchemy import text

def search_bad(conn, term):
    return conn.execute(text(f"SELECT * FROM picks WHERE ticker = '{term}'"))  # BAD: SQLi
```

```python
# GOOD — :named bind params; SQLAlchemy passes them as parameters
from sqlalchemy import text

def search_good(conn, term: str):
    stmt = text("SELECT * FROM picks WHERE ticker = :term")
    return conn.execute(stmt, {"term": term})          # GOOD: bound
```

**SQLAlchemy dynamic ORDER BY — map to column objects, don't interpolate.**

```python
# GOOD — resolve a user string to a known Column, never to raw SQL
from sqlalchemy import select

ALLOWED_SORT = {"ticker": Pick.ticker, "score": Pick.score}  # mapped Columns

def list_picks(session, sort_key: str, desc: bool = False):
    col = ALLOWED_SORT.get(sort_key, Pick.score)             # GOOD: allowlist lookup
    order = col.desc() if desc else col.asc()
    return session.execute(select(Pick).order_by(order)).scalars().all()
```

**Safe `IN (...)` and `LIKE`.**

```python
# GOOD — expanding bindparam for IN, escaped LIKE
from sqlalchemy import text, bindparam

def by_tickers(conn, tickers: list[str]):
    stmt = text("SELECT * FROM picks WHERE ticker IN :tickers").bindparams(
        bindparam("tickers", expanding=True)            # GOOD: each value bound
    )
    return conn.execute(stmt, {"tickers": tickers})

def search_prefix(cur, term: str):
    # escape LIKE metacharacters so % and _ are treated literally
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    cur.execute(
        "SELECT * FROM picks WHERE ticker LIKE %s ESCAPE '\\'",
        (escaped + "%",),                               # GOOD: bound + escaped pattern
    )
    return cur.fetchall()
```

**Django ORM — prefer the QuerySet; if you must go raw, parameterize and allowlist.**

```python
# BAD — string-built raw SQL and unvalidated order_by
Pick.objects.raw("SELECT * FROM picks WHERE ticker = '%s'" % term)   # BAD: SQLi
Pick.objects.order_by(request.GET["sort"])                           # BAD: identifier injection
```

```python
# GOOD — params= for values; allowlist for the sort field
Pick.objects.raw("SELECT * FROM picks WHERE ticker = %s", [term])    # GOOD: bound

ALLOWED = {"ticker", "-ticker", "score", "-score"}
sort = request.GET.get("sort", "score")
if sort not in ALLOWED:                                              # GOOD: allowlist
    sort = "score"
Pick.objects.order_by(sort)
```

### Defense in Depth

- **Least-privilege DB roles**: separate read-only vs read-write connections; grant only needed tables. In Supabase, keep RLS on and reserve `service_role` for narrow, server-side jobs — see 28-supabase-rls.
- **`statement_timeout`** and connection-level limits to cap time-based exfiltration and DoS.
- **Network isolation**: DB not reachable from the public internet; access via private network/Hyperdrive/tunnel.
- **WAF / managed rules** as a *secondary* net (Cloudflare) — never the primary control; trivially bypassed alone.
- **Output handling**: still escape/encode query results when rendering, to prevent stored XSS from tainted rows.
- **Secrets out of the DB blast radius**: don't store long-lived API keys in tables an injection can read.

### Detection & Monitoring

- **Static analysis**: Bandit `B608` (string-built SQL), CodeQL `py/sql-injection`, Semgrep rules — gate CI.
- **Dynamic testing**: run `sqlmap` against staging endpoints; include SQLi cases in integration tests.
- **DB logs**: log slow/erroring queries; alert on syntax errors and unusual `OR 1=1`/`UNION`/`pg_sleep` patterns.
- **Query metrics**: spikes in rows returned, query duration, or error rate per endpoint.
- **Code review hooks**: flag any new `execute(` call whose first argument is an f-string/`.format()`/`%`.

## How to Apply

### Decision Checklist

1. **Is any part of this query derived from input I don't fully control?** If yes, it must be parameterized.
2. **Is the input a *value* or an *identifier/keyword*?** Values → bind parameters. Identifiers/keywords (column, table, `ASC`/`DESC`) → allowlist (and `sql.Identifier`), never bind, never interpolate raw.
3. **Can I express this with the ORM/query builder instead of raw SQL?** Prefer it.
4. **Are numeric/structural inputs coerced and clamped?** `int(limit)`, range-checked.
5. **What role runs this query?** Least privilege; never superuser/`service_role` unless strictly required and isolated.
6. **Does CI catch string-built SQL?** Bandit/CodeQL enabled and failing the build.

### Common Mistakes

1. **Using `%` formatting that looks like a placeholder.** `cur.execute("... = '%s'" % val)` interpolates *before* the driver sees it — that's a Python format, not a bound param. Pass `("... = %s", (val,))` instead.
2. **Wrapping placeholders in quotes.** `WHERE x = '%s'` then binding `val` — the driver quotes for you; manual quotes break parameterization.
3. **Binding identifiers.** Trying `ORDER BY %s` to bind a column name — placeholders are for values only; this either errors or silently treats the name as a string literal. Allowlist instead.
4. **Trusting Pydantic/Zod to sanitize.** Validation shapes input; it does not escape SQL. Still parameterize.
5. **Interpolating `LIMIT`/`OFFSET`** as strings, or accepting them unbounded → injection and resource exhaustion.
6. **Concatenating into `text()` / `raw()`** because "it's just a small fragment." Any fragment with input is injectable.
7. **Building `IN (...)`** by `",".join(values)` — use expanding bind params or per-value placeholders.
8. **Relying on a WAF** instead of parameterization.

### Integration with Other Topics

- **23-python-ssti-eval-cmdinjection** — same code/data confusion class for `subprocess`/`eval`; allowlist + no `shell=True`.
- **25-python-input-validation** — input validation at the boundary (necessary, not sufficient).
- **28-supabase-rls** — why a `service_role` Python writer that gets injected bypasses every RLS policy; least privilege matters.
- **39-secrets-management** — keep secrets out of tables and out of injection blast radius (note the repo's hardcoded `FRED_API_KEY` fallback anti-pattern).
- **53-sast-dast-tools** — Bandit/CodeQL/Semgrep and sqlmap in CI.
- **52-securing-vibecoded-checklist** — AI-generated SQL frequently ships f-string queries; review every `execute(`.

## Resources

### Essential Reading

- OWASP — *SQL Injection Prevention Cheat Sheet*.
- OWASP Top 10 2025 — A05:2025 Injection.
- CWE-89 and CWE-943 entries (MITRE).
- psycopg 3 docs — *Passing parameters to SQL queries* and the `psycopg.sql` module (`Identifier`, `SQL`).
- SQLAlchemy docs — *Using Textual SQL* (`text()`, `bindparams`, `expanding`).
- Django docs — *Performing raw queries* and *Security in Django* (SQL injection protection).

### Online Resources

- PortSwigger Web Security Academy — SQL injection labs.
- Bandit documentation — test `B608` (hardcoded SQL expressions).
- GitHub CodeQL query `py/sql-injection`.
- sqlmap project documentation (for authorized testing only).

### Practice Exercises

1. Take a `cursor.execute(f"...")` call in the `investing` Python CLI and convert it to bound parameters; confirm the value can no longer alter query structure.
2. Build a paginated `picks` listing endpoint with client-supplied sort column + direction using an **allowlist** and `sql.Identifier`; prove an injected `sort` value is rejected, not executed.
3. Run Bandit against the repo and resolve every `B608` finding; add Bandit to CI so new string-built SQL fails the build.
4. Point `sqlmap` at a deliberately vulnerable local endpoint, observe extraction, then fix it with parameterization and confirm `sqlmap` reports no injection.
5. Implement a safe `IN (...)` filter using expanding bind params and a `LIKE` search with escaped metacharacters; write tests asserting `%`/`_`/quotes are treated literally.
