# Injection (SQL & NoSQL)

> **Category**: web-app-security · **Stack**: Web · **OWASP/CWE**: OWASP A05:2025 Injection, CWE-89 (SQLi), CWE-943 (NoSQLi), CWE-564 (Hibernate/ORM); related: CWE-20 (Improper Input Validation) · **Severity**: Critical · **Investing-relevance**: A leaked or injectable query in the Hono API (which holds the Supabase `service_role` key) bypasses RLS and exposes every user's portfolio and scan data.

## Profile

### What It Is

Injection happens when untrusted input is concatenated into an interpreter command (a SQL or NoSQL query, an ORM filter, a stored-procedure call) so that data is parsed as code. The interpreter cannot tell where your intended query ends and the attacker's payload begins. The fix is structural, not cosmetic: keep code and data on separate channels so input is *always* treated as a literal value, never as syntax.

SQL injection (SQLi) is the classic case against relational databases (Postgres, MySQL, SQLite). NoSQL injection (NoSQLi) is the same flaw against document/key-value stores (MongoDB, Redis, Elasticsearch, DynamoDB) where the "query" is often a JSON object or operator expression — so attacker-controlled object keys (`$ne`, `$gt`, `$where`, `$regex`) are just as dangerous as string concatenation.

In OWASP Top 10:2025, **Injection is A05** (and XSS now lives under A05 as well). It dropped from the #1 slot it held for years, but remains one of the highest-impact, most-tested classes of vulnerability.

### Why It Matters (impact / blast radius)

A single injectable parameter can mean: full read of every table the DB user can reach, authentication bypass (`' OR '1'='1`), data tampering, deletion, or — via stacked queries, `xp_cmdshell`, `COPY ... PROGRAM`, or UDFs — remote code execution on the database host. Blind and time-based variants exfiltrate data one bit at a time even when no output is returned.

Blast radius scales with the privilege of the DB connection. In the investing stack the backend Cloudflare Worker uses the Supabase **`service_role`** key, which **bypasses Row Level Security entirely**. Any injection in a query built on that connection ignores every `scan_runs`/`picks`/`user_profiles` RLS policy and reads or writes the whole database. That is the worst-case multiplier: least-privilege at the connection layer is what limits damage when a query bug slips through.

### Where It Appears (affected stacks/components)

- **Raw SQL strings** built with `+`, template literals, f-strings, `%`, or `.format()`.
- **ORM/query-builder escape hatches**: `sequelize.query`, Prisma `$queryRawUnsafe`, Drizzle `sql.raw`, Django `.extra()`/`RawSQL`/`.raw()`, SQLAlchemy `text()` with f-strings, Knex `whereRaw`.
- **Dynamic identifiers**: table/column/sort-direction names and `ORDER BY`/`LIMIT` clauses — these *cannot* be parameterized and need allowlists.
- **NoSQL operator injection**: passing a parsed JSON body straight into a MongoDB filter so `{"password": {"$ne": null}}` matches any row.
- **Second-order**: input stored safely, then later read and concatenated into a query elsewhere.
- **Stored procedures** that build and `EXEC` dynamic SQL internally.

## Attack Surface & Techniques

### Attack Vectors

- **In-band (classic) SQLi**: error-based (DB error messages leak schema/data) and union-based (`UNION SELECT` appends attacker rows from other tables).
- **Blind SQLi**: no data returned, so the attacker infers it.
  - *Boolean-based*: `... AND substring(password,1,1)='a'` changes the response when true.
  - *Time-based*: `... AND pg_sleep(5)` / `... OR sleep(5)` delays the response when a condition holds; pure inference, no output needed.
- **Out-of-band**: trigger a DNS/HTTP callback (`xp_dirtree`, `dblink`, `COPY ... PROGRAM`) to exfiltrate over a side channel.
- **Second-order SQLi**: a username like `admin'--` is stored intact, then concatenated into an `UPDATE`/`SELECT` later — the sink is far from the source.
- **NoSQL injection**:
  - *Operator injection*: `{ "username": "admin", "password": { "$gt": "" } }` bypasses auth.
  - *JavaScript injection*: MongoDB `$where: "this.x == '" + input + "'"` runs attacker JS in the engine.
  - *Syntax injection* in query strings for Redis/search engines.
- **Stacked queries**: `; DROP TABLE picks;--` where the driver allows multiple statements.

### Real-World Examples / CVEs

- SQLi has driven some of the largest breaches on record (TalkTalk 2015, Heartland, and countless CMS/plugin CVEs). It is consistently in the OWASP Top 10 and remains a top entry in CWE's "Most Dangerous Software Weaknesses."
- **CWE-89** (SQL Injection) and **CWE-943** (Improper Neutralization of Special Elements in Data Query Logic, covering NoSQL) are the canonical weakness IDs; cite these rather than inventing product-specific CVE numbers.
- Pattern to internalize over any single CVE: the bug is almost never an exotic parser quirk — it is string concatenation reaching an interpreter. New SQLi/NoSQLi CVEs ship every month in ORMs, plugins, and admin panels for exactly this reason.

> Note: This file deliberately avoids quoting specific version-pinned CVE numbers for SQLi/NoSQLi because the *class* is what matters operationally. If you need a concrete advisory, verify the affected/fixed versions against the vendor and the CVE database before acting.

### Threat Model (who, what, severity)

- **Who**: unauthenticated internet attackers (highest volume; automated scanners like sqlmap hit every public form/endpoint), then authenticated users probing for IDOR-adjacent query flaws, then insiders.
- **What they want**: bulk data exfiltration, auth bypass, privilege escalation, RCE on the DB host, and in BaaS setups, RLS bypass via a privileged service connection.
- **Severity**: **Critical**. Easy to automate, easy to monetize, and frequently chains into full system compromise. Time-based blind SQLi means even endpoints that return nothing useful are exploitable.

## Mitigations

### Primary Defenses

- [ ] **Use parameterized queries / prepared statements for every query touching user input.** This is the one defense that actually closes the class. Code and data travel on separate channels; the DB never parses input as syntax.
- [ ] **Prefer the ORM/query builder's safe API** (Prisma model methods, Drizzle typed builders, SQLAlchemy Core/ORM expressions, Django ORM). Treat raw/unsafe escape hatches as exceptional and review them.
- [ ] **Allowlist anything that can't be parameterized**: table names, column names, `ORDER BY` columns, sort direction, `LIMIT` values. Map user input to a fixed set of known-good values — never interpolate the raw string.
- [ ] **Validate and coerce input with a schema** (Zod on the edge, Pydantic in Python) so a numeric ID is an integer and a body field is a string, not a `{ "$ne": null }` object.
- [ ] **For NoSQL, reject object-typed values where a scalar is expected** and sanitize/strip `$`-prefixed keys and `.` from user-controlled object keys.
- [ ] **Run the application DB user with least privilege** — no DDL, no superuser, scoped schema. In BaaS, don't reach for the `service_role` (RLS-bypassing) key unless the operation genuinely requires it.
- [ ] **Escape only as a last resort**, using a context-correct, well-tested library — never hand-rolled quoting.

### Secure Code Patterns

**Python — psycopg / sqlite3: never f-string the query.**

```python
# BAD: f-string concatenation — classic SQLi
def get_picks(conn, scan_id):
    cur = conn.cursor()
    cur.execute(f"SELECT * FROM picks WHERE scan_run_id = '{scan_id}'")  # injectable
    return cur.fetchall()
```

```python
# GOOD: parameterized query — driver binds scan_id as a literal value
def get_picks(conn, scan_id: str):
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM picks WHERE scan_run_id = %s",  # psycopg placeholder
        (scan_id,),
    )
    return cur.fetchall()
```

**Python — SQLAlchemy: bind params, don't f-string into `text()`.**

```python
# BAD: f-string inside text() defeats the point of SQLAlchemy
from sqlalchemy import text
session.execute(text(f"SELECT * FROM scan_runs WHERE id = {run_id}"))  # injectable
```

```python
# GOOD: named bind parameter (or use the ORM/Core expression API)
from sqlalchemy import text
session.execute(
    text("SELECT * FROM scan_runs WHERE id = :run_id"),
    {"run_id": run_id},
)
```

**Dynamic identifiers need an allowlist, not parameters.**

```python
# BAD: user controls the ORDER BY column — cannot be parameterized, so it's injectable
def list_picks(conn, sort_by):
    conn.cursor().execute(f"SELECT * FROM picks ORDER BY {sort_by}")  # injectable
```

```python
# GOOD: map user input to a fixed allowlist of real column names
ALLOWED_SORT = {"ticker": "ticker", "score": "score", "created": "created_at"}

def list_picks(conn, sort_by: str):
    column = ALLOWED_SORT.get(sort_by, "created_at")  # never the raw string
    conn.cursor().execute(f"SELECT * FROM picks ORDER BY {column}")  # column is trusted
```

**TypeScript — postgres.js / node-postgres: tagged templates and `$1`.**

```ts
// BAD: string concatenation into a raw query
const rows = await sql.unsafe(
  `SELECT * FROM scan_runs WHERE id = '${req.query.id}'`, // injectable
);
```

```ts
// GOOD: postgres.js tagged template auto-parameterizes interpolated values
const id = req.query.id;
const rows = await sql`SELECT * FROM scan_runs WHERE id = ${id}`; // bound as a parameter
```

```ts
// GOOD: node-postgres parameterized form
const { rows } = await client.query(
  "SELECT * FROM scan_runs WHERE id = $1",
  [id],
);
```

**TypeScript — Prisma: use model methods; avoid `$queryRawUnsafe`.**

```ts
// BAD: $queryRawUnsafe with interpolation — injectable
const data = await prisma.$queryRawUnsafe(
  `SELECT * FROM picks WHERE ticker = '${ticker}'`, // injectable
);
```

```ts
// GOOD: typed model API (parameterized + validated by the schema)
const data = await prisma.pick.findMany({ where: { ticker } });

// GOOD: if you must write raw SQL, use the tagged $queryRaw (parameterized)
const data2 = await prisma.$queryRaw`SELECT * FROM picks WHERE ticker = ${ticker}`;
```

**Validate at the boundary so NoSQL operator injection is impossible.**

```ts
// BAD: spreading an unparsed JSON body straight into a Mongo filter
// body = { "password": { "$ne": null } } bypasses the password check
const user = await users.findOne({ username: body.username, password: body.password });
```

```ts
// GOOD: Zod coerces to scalars; objects/operators are rejected before the query
import { z } from "zod";

const Login = z.object({
  username: z.string().max(254),
  password: z.string().min(1).max(1024), // must be a string, not { $ne: ... }
});

const { username, password } = Login.parse(body);
const user = await users.findOne({ username, password: hashCompare(password) });
```

### Defense in Depth

- **Least-privilege DB roles**: the app role should not own tables, run DDL, read other schemas, or use `service_role`. Limit damage to what one query can reach.
- **Row Level Security (Supabase/Postgres)**: RLS is a backstop, not a substitute for parameterization — and it is fully bypassed by the `service_role` key, so guard service-role code paths hardest. See `28-supabase-rls`.
- **Schema validation everywhere** (Zod / Pydantic): rejects type confusion that enables NoSQLi and shrinks the input space SQLi can target.
- **Stored-procedure hygiene**: procedures are *not* automatically safe. A procedure that builds dynamic SQL with `EXEC(@sql)` from concatenated input is just as injectable. Parameterize inside the procedure too; prefer `sp_executesql` with bound params over `EXEC`.
- **WAF / managed rules** (Cloudflare WAF in this stack) catch low-effort automated payloads — useful noise reduction, never the primary control.
- **Disable multi-statement execution** in drivers where you don't need it to neutralize stacked queries.

### Detection & Monitoring

- **Log and alert on DB errors** at the app layer (syntax errors, type cast failures) — a spike often means someone is fuzzing for SQLi. See `55-logging-monitoring-detection`.
- **Watch for time-based signatures**: requests that consistently take ~N seconds, or query latency outliers, can indicate `pg_sleep`/`sleep`-based blind probing.
- **Static analysis / linters**: Semgrep rules for raw-query sinks, `$queryRawUnsafe`, `RawSQL`, f-strings reaching `.execute()`. CodeQL has strong SQLi taint queries.
- **Dependency scanning** for known-injectable ORM/plugin versions (see `40-dependency-supply-chain`).
- **DAST**: run sqlmap / OWASP ZAP against staging to confirm no parameter is injectable before release.

## How to Apply

### Decision Checklist

1. Does this query touch *any* value that originates from a request, header, cookie, file, or another data store? If yes, it must be parameterized.
2. Is the variable part a **value** (parameterize) or an **identifier / keyword** like a column or sort direction (allowlist)?
3. Am I using an ORM safe method, or did I reach for a `*Unsafe` / `raw` / `text()` escape hatch? If the latter, can I avoid it? If not, is every interpolated value a bound parameter?
4. For NoSQL: is every user value guaranteed to be a scalar of the expected type, with `$`/`.` keys rejected?
5. Does this code path run with the privileged (`service_role`) connection? If so, has it been reviewed line-by-line, and can it run with a lower-privilege role instead?
6. Is the value re-used later in another query (second-order risk)? Trace the sink, not just the source.

### Common Mistakes

1. **Escaping instead of parameterizing.** Hand-rolled quote-escaping always misses an encoding edge case. Bind parameters; don't escape.
2. **Assuming the ORM makes you safe.** `$queryRawUnsafe`, `.extra()`, `whereRaw`, and `text()` with interpolation are full SQLi sinks inside an ORM.
3. **Trying to parameterize identifiers.** `ORDER BY ?` or a placeholder for a table name doesn't work — drivers only bind values. Use an allowlist map.
4. **Validating format but not type in NoSQL.** A "username" that is actually `{ "$ne": null }` passes a length check and bypasses auth. Enforce the scalar type.
5. **Trusting stored procedures.** Dynamic SQL inside a procedure is injectable; the procedure boundary is not a security boundary.
6. **Forgetting second-order.** Safely storing `O'Brien` then later concatenating it into a query re-introduces injection downstream.
7. **Running the app as a high-privilege/superuser DB role**, turning a contained read into full database compromise or RCE.
8. **Concatenating `LIMIT`/`OFFSET` from user input** — coerce to integers; never interpolate the raw string.

### Integration with Other Topics

- `11-security-headers-csp` — output-side controls; injection here is the input-side mirror of XSS (also A05:2025).
- `17-nextjs-server-actions` / `16-nextjs-middleware-authz` — validate inputs in Server Actions and route handlers before they reach the DB.
- `25-python-input-validation` — Pydantic schemas that stop type confusion at the Python backend boundary.
- `28-supabase-rls` — RLS as the backstop that injection on a `service_role` connection defeats; keep both layers strong.
- `34-owasp-api-top-10` — Zod-validated Hono endpoints; the first line of defense for the investing API.
- `52-securing-vibecoded-checklist` — AI-generated code routinely emits string-concatenated queries; review every generated DB call.

## Resources

### Essential Reading

- OWASP Top 10:2025 — A05 Injection: https://owasp.org/Top10/2025/
- OWASP SQL Injection Prevention Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html
- OWASP Query Parameterization Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Query_Parameterization_Cheat_Sheet.html

### Online Resources

- CWE-89 (SQL Injection): https://cwe.mitre.org/data/definitions/89.html
- CWE-943 (Improper Neutralization in Data Query Logic / NoSQL): https://cwe.mitre.org/data/definitions/943.html
- PortSwigger Web Security Academy — SQL injection: https://portswigger.net/web-security/sql-injection
- PortSwigger Web Security Academy — NoSQL injection: https://portswigger.net/web-security/nosql-injection
- Prisma raw-query safety: https://www.prisma.io/docs/orm/prisma-client/using-raw-sql/raw-queries

### Practice Exercises

1. In a scratch DB, write a deliberately injectable `ORDER BY {input}` query, exploit it with a `UNION SELECT`, then refactor it to an allowlist and confirm the exploit fails.
2. Build a time-based blind probe against a local test endpoint using `pg_sleep`, observe the latency signature, then add parameterization and a latency alert.
3. Stand up a MongoDB login endpoint, bypass it with `{ "$ne": null }`, then add a Zod scalar schema and verify the operator payload is rejected at the boundary.
4. Run sqlmap against a local staging build of the API and confirm every parameter reports "not injectable."
5. Audit one real `service_role` code path in the investing API: list every query it runs and verify each is parameterized or uses a typed ORM method.
