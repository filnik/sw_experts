# PostgreSQL Security (Roles, Grants, PostgREST)

> **Category**: supabase-baas-database · **Stack**: Supabase · **OWASP/CWE**: OWASP A01:2025 Broken Access Control & A02:2025 Security Misconfiguration, CWE-863 (Incorrect Authorization), CWE-862 (Missing Authorization), CWE-285 (Improper Authorization), CWE-89 (SQL Injection in SECURITY DEFINER functions) · **Severity**: Critical · **Investing-relevance**: Supabase auto-exposes the `public` schema as a REST Data API reachable with the publishable/`anon` key. Any table in `public` without RLS — or any over-permissive `GRANT` to `anon` — exposes `scan_runs`, `picks`, or `user_profiles` to the entire internet, independent of any RLS policy you write.

## Profile

### What It Is

Supabase is PostgreSQL plus **PostgREST**, a service that turns the database's grant model directly into a REST API. Every request from a browser arrives as a Postgres role — `anon` for unauthenticated callers, `authenticated` for logged-in users — and PostgREST runs the query *as that role*. This means PostgreSQL's own access-control primitives (roles, schema/table/column `GRANT`s, Row Level Security) **are your API authorization layer**. There is no separate application server in between deciding who can read what.

Two distinct controls govern access, and people constantly conflate them:

- **Grants** (schema/table/column privileges) decide *whether the role can touch the table at all*. A missing grant returns PostgREST error `42501` (`permission denied`).
- **RLS policies** decide *which rows* a role that already has the grant may see or write.

Both must be correct. RLS only takes effect on tables where it is **enabled**, and enabling RLS with **no policy** denies all rows — but only if RLS is actually on. A table that is granted to `anon` and has **RLS disabled** is fully readable/writable by anyone with the publishable key. This is the single most common Supabase data breach.

This file covers the *role and grant* half of Supabase database security: least-privilege roles, what PostgREST exposes, locking schemas down, column-level privileges, and the SQL-injection / privilege-escalation risks of `SECURITY DEFINER` functions (RPCs) with a mutable `search_path`. RLS policy *design* is its sibling topic, 28-supabase-rls.

### Why It Matters (impact / blast radius)

- **Confidentiality**: a single un-RLS'd table in `public` dumps its full contents to anyone who knows the project URL and the (browser-embedded, by-design-public) publishable key. No credential theft required.
- **Integrity**: standing `INSERT`/`UPDATE`/`DELETE` grants to `anon`/`authenticated` without RLS let anonymous callers write or delete rows.
- **Privilege escalation**: a `SECURITY DEFINER` function runs with the **definer's** privileges (often a superuser-equivalent owner that bypasses RLS). If its `search_path` is mutable, an attacker can shadow a referenced object and have the elevated function execute attacker-controlled code. SQL injection inside such a function inherits that elevated, RLS-bypassing role.
- **Lateral movement**: over-broad grants on internal schemas (`auth`, `storage`, `vault`) or `EXECUTE` on sensitive functions let a low-priv role reach data and operations it should never see.

Blast radius is set by **the role the query runs as and the grants it holds**, not by your front-end code. The publishable key is meant to be public; your defense is that the `anon`/`authenticated` roles can only reach intended schemas, intended tables, intended columns, and intended rows.

### Where It Appears (affected stacks/components)

- The auto-exposed `public` schema reachable at `https://<ref>.supabase.co/rest/v1/...` with the publishable/`anon` key.
- Tables created via the Supabase SQL editor or migrations that forget `ALTER TABLE ... ENABLE ROW LEVEL SECURITY`.
- RPCs: any `CREATE FUNCTION ... SECURITY DEFINER` callable from PostgREST (`/rest/v1/rpc/<fn>`).
- `GRANT`/`REVOKE` statements in `supabase/migrations` — easy to grant too much, easy to forget to revoke defaults.
- Custom schemas exposed via the project's "Exposed schemas" API setting.
- The `storage.objects` table and storage RLS policies.
- The OpenAPI/introspection endpoint (Supabase removed `anon`-key access to the OpenAPI spec in a 2025 change, reducing schema disclosure).

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10 2025 — A01:2025 Broken Access Control** (missing/weak RLS, over-broad grants) and **A02:2025 Security Misconfiguration** (over-exposed schema/keys, default grants).
- **CWE-863** Incorrect Authorization · **CWE-862** Missing Authorization · **CWE-285** Improper Authorization.
- **CWE-89** SQL Injection — for dynamic SQL inside `SECURITY DEFINER` RPCs.
- **CWE-426 / CWE-427** Untrusted / Uncontrolled Search Path Element — analogue for `search_path` hijacking in `SECURITY DEFINER` functions.
- **CVE-2025-48757** (CVSS 9.3 Critical, CWE-863) — insufficient RLS in AI-generated Lovable apps allowed unauthenticated read/write to arbitrary tables. Vendor-disputed; it illustrates the *missing-RLS / standing-grant* class, **not** a flaw in Supabase or PostgREST itself.
- Supabase **Security & Performance Advisors** (lints): `0003_auth_rls_initplan` ("Auth RLS Initialization Plan"), "RLS Disabled in Public", "Function Search Path Mutable".

> No verifiable PostgREST RLS-bypass CVE exists. Do **not** cite CVE-2022-35912 for PostgREST — that id is a Grails RCE. PostgREST's GitHub Security Advisories page lists no published advisories; treat any "PostgREST RLS-bypass CVE" claim as unconfirmed.

## Attack Surface & Techniques

### Attack Vectors

1. **Un-RLS'd public table.** Attacker enumerates table names (or reads the schema), then `GET /rest/v1/<table>?select=*` with the publishable key. RLS off + default grant = full dump.
2. **RLS enabled, but standing grant + permissive default.** RLS on with a too-broad `USING (true)` policy, or a table where RLS was enabled but a separate view/foreign table bypasses it.
3. **Over-exposed schema.** Adding an internal schema to "Exposed schemas" or leaving sensitive helper tables in `public`.
4. **`SECURITY DEFINER` + mutable `search_path`.** The function references `picks` unqualified; an attacker who can create objects in a schema earlier on the `search_path` (or controls a temp schema) shadows `picks` with a malicious object, and the elevated function operates on it.
5. **SQL injection in an RPC.** A `SECURITY DEFINER` function builds dynamic SQL by concatenating its text argument into `EXECUTE`. The injection runs with the definer's RLS-bypassing privileges.
6. **Column over-exposure.** Table granted at table level so `anon` reads *every* column, including `email`, `stripe_customer_id`, internal flags — when only a few columns were meant to be public.
7. **`EXECUTE` on sensitive functions.** Default `EXECUTE` to `PUBLIC` on a privileged helper lets `anon` call it via `/rpc`.
8. **Write grants you forgot you had.** `anon` retains `INSERT`/`UPDATE`/`DELETE` because only `SELECT` policies were considered, while the *grant* still allows writes that some policy (or absence of one) permits.

### Real-World Examples / CVEs

- **CVE-2025-48757 (CVSS 9.3, CWE-863).** AI-generated Lovable applications shipped tables with insufficient/absent RLS through 2025-04-15, exposing arbitrary tables to unauthenticated read/write via the public Supabase API. Vendor-disputed; the remediation is exactly the defense in this file: enable RLS, write policies, revoke standing grants. It is the canonical example of the **missing-RLS / over-granted** failure class — and a warning that AI-scaffolded Supabase apps frequently ship this exact bug. It is *not* a vulnerability in Supabase or PostgREST.
- **The pattern, not a CVE (most common).** A migration does `CREATE TABLE public.profiles (...)` and never enables RLS. Because Supabase grants `anon`/`authenticated` access to `public` by default for the Data API, the table is world-readable. The Supabase "RLS Disabled in Public" advisor flags this; it is the dominant real-world Supabase breach.
- **`search_path` hijack of `SECURITY DEFINER` functions.** A long-standing Postgres hardening lesson (well documented by the Postgres project): a definer function with an attacker-influenceable `search_path` can be coerced into resolving objects to attacker-controlled ones. Supabase's "Function Search Path Mutable" lint exists precisely to catch this.

### Threat Model (who, what, severity)

| Dimension | Detail |
|---|---|
| **Who** | Unauthenticated internet callers (publishable key is public), authenticated low-privilege users escalating, automated scanners hitting `/rest/v1/`, malicious insiders writing migrations. |
| **What** | Read/modify/delete data without RLS, escalate via `SECURITY DEFINER`, inject SQL into RPCs, read over-exposed columns/schemas. |
| **Entry points** | `GET/POST/PATCH/DELETE /rest/v1/<table>`, `POST /rest/v1/rpc/<fn>`, storage API, any exposed schema. |
| **Severity** | **Critical** for an un-RLS'd table with PII or a definer-RPC injection (RLS-bypassing role); **High** even for read-only over-exposure of internal columns. |
| **Likelihood** | High — the publishable key is in every browser bundle by design, and "forgot to enable RLS / over-granted" is the default failure mode. |

## Mitigations

### Primary Defenses

- [ ] **Enable RLS on every table in every exposed schema** (`ALTER TABLE ... ENABLE ROW LEVEL SECURITY`). RLS is opt-in; an un-enabled table is wide open if granted.
- [ ] **Treat grants and RLS as two locks.** Confirm both: the role's `GRANT`s and the table's policies. Run the Supabase "RLS Disabled in Public" advisor and fix every finding.
- [ ] **Revoke default privileges from `anon`/`authenticated`** on tables they should not touch; grant back only the exact operations and **columns** needed.
- [ ] **Prefer a dedicated exposed schema** (e.g. `api`) over `public` for the Data API; keep base tables in a non-exposed schema and expose curated views/functions.
- [ ] **Pin `search_path` on every `SECURITY DEFINER` function** — `SET search_path = ''` (empty) and fully-qualify every object (`public.picks`, not `picks`). Never leave it mutable.
- [ ] **Never build dynamic SQL by string concatenation in RPCs.** Use parameters / `format(... %L/%I ...)` and validate identifiers against an allowlist.
- [ ] **`REVOKE EXECUTE ... FROM PUBLIC`** on functions by default; grant `EXECUTE` only to the roles that need it.
- [ ] **Use column-level grants** so `anon`/`authenticated` can read only intended columns, not the whole row.
- [ ] **Keep `service_role`/`sb_secret_...` keys server-only.** They bypass RLS entirely; never ship them to the browser (secret keys are rejected with HTTP 401 in browsers and auto-revoked if leaked to public GitHub).

### Secure Code Patterns

**Enable RLS and revoke defaults — every exposed table.**

```sql
-- BAD: table created in public, no RLS, default grants intact.
-- Reachable by anyone with the publishable/anon key.
create table public.user_profiles (
  id uuid primary key references auth.users (id),
  email text,
  display_name text,
  is_admin boolean default false
);
-- BAD: no ENABLE ROW LEVEL SECURITY, no REVOKE -> world-readable Data API.
```

```sql
-- GOOD: RLS on, defaults revoked, least-privilege grants, column scoping.
create table public.user_profiles (
  id uuid primary key references auth.users (id),
  email text,
  display_name text,
  is_admin boolean default false
);

alter table public.user_profiles enable row level security;        -- GOOD: opt-in lock #1

revoke all on public.user_profiles from anon, authenticated;       -- GOOD: drop defaults

-- Authenticated users may read/update only their own non-sensitive columns.
grant select (id, display_name) on public.user_profiles to authenticated;  -- GOOD: column-level read
grant update (display_name)     on public.user_profiles to authenticated;  -- GOOD: column-level write
-- (anon gets nothing; is_admin and email never granted to clients.)

create policy "own profile read" on public.user_profiles
  for select to authenticated
  using ((select auth.uid()) = id);                                 -- GOOD: lock #2, row scoping

create policy "own profile update" on public.user_profiles
  for update to authenticated
  using ((select auth.uid()) = id)
  with check ((select auth.uid()) = id);
```

**SECURITY DEFINER RPC — pin `search_path`, fully-qualify, parameterize.**

```sql
-- BAD: definer privileges + mutable search_path + string-concatenated SQL.
create function public.get_picks(run text)
returns setof public.picks
language plpgsql
security definer                       -- BAD: runs as owner, bypasses RLS
as $$
begin
  -- BAD: unqualified `picks` -> search_path hijack; concatenation -> SQL injection
  return query execute 'select * from picks where scan_run_id = ''' || run || '''';
end;
$$;
```

```sql
-- GOOD: empty search_path, fully-qualified objects, parameterized query.
create function public.get_public_picks(run uuid)
returns setof public.picks
language plpgsql
security definer
set search_path = ''                   -- GOOD: no hijackable path; must qualify everything
as $$
begin
  -- GOOD: fully-qualified table + bound parameter; centralizes a vetted check
  return query
    select p.*
    from public.picks p
    join public.scan_runs s on s.id = p.scan_run_id
    where s.id = run
      and s.is_public = true;          -- explicit authorization inside the definer fn
end;
$$;

-- GOOD: lock down who can call it; revoke the default PUBLIC EXECUTE.
revoke all on function public.get_public_picks(uuid) from public;
grant execute on function public.get_public_picks(uuid) to anon, authenticated;
```

> `SECURITY DEFINER` is the right tool to *avoid recursive RLS* and centralize an authorization check — but only with `search_path = ''`, full qualification, and parameterized SQL. Without those, it is a privilege-escalation primitive.

**Dynamic identifiers in an RPC — never concatenate; use `format` + allowlist.**

```sql
-- GOOD: validate identifier against an allowlist, then quote with %I (never %s/concat).
create function public.aggregate_metric(col text)
returns numeric
language plpgsql
security definer
set search_path = ''
as $$
declare result numeric;
begin
  if col not in ('score', 'volume', 'market_cap') then        -- GOOD: identifier allowlist
    raise exception 'invalid column %', col using errcode = '22023';
  end if;
  execute format('select sum(%I) from public.picks', col)     -- GOOD: %I safely quotes identifier
    into result;
  return result;
end;
$$;
```

**Dedicated exposed schema instead of `public`.**

```sql
-- GOOD: keep base tables out of the API; expose a curated schema.
create schema if not exists api;
revoke all on schema api from anon, authenticated;
grant usage on schema api to anon, authenticated;             -- USAGE only; not table grants

-- Expose a view, not the base table; grant the exact columns.
create view api.public_scan_runs
  with (security_invoker = true) as                           -- GOOD (PG 15+): run as the caller, so base-table RLS still applies
  select id, created_at, summary
  from public.scan_runs
  where is_public = true;                                     -- GOOD: server-side filter baked in

grant select on api.public_scan_runs to anon;
-- Then add `api` to the project's Exposed Schemas setting; remove `public` if not needed.
```

> A plain SQL view runs with the **view owner's** privileges, so it can read base-table rows the caller could not — silently bypassing the base table's RLS. Here the explicit `where is_public = true` makes that acceptable, but do **not** generalize plain views to unfiltered cases. On PostgreSQL 15+ (Supabase uses 15+) prefer `with (security_invoker = true)` so the view is evaluated with the *caller's* privileges and the base table's RLS is enforced through the view.

### Defense in Depth

- **Two-key model, used correctly.** Browser code uses the **publishable** key (`sb_publishable_...`, replacing `anon`); server-only jobs use a **secret** key (`sb_secret_...`, replacing `service_role`) — scoped, rotatable, never in the client. In `investing`, the Cloudflare Worker writes with the secret/`service_role` key (bypassing RLS) and is the *only* place that should hold it. Migrate off legacy `anon`/`service_role`: new/restored projects stopped receiving them on 2025-11-01, and legacy keys are slated for removal in late 2026 (a published plan, not a hard date).
- **Asymmetric JWT signing keys** (ECC/RSA) enable local JWT verification and zero-downtime rotation; rotate on any suspicion of leak.
- **Least-privilege everywhere**: `REVOKE` on internal schemas (`auth`, `storage`, `vault`, `extensions`) so client roles can't reach them; grant `USAGE`/`SELECT` narrowly.
- **`storage.objects` is RLS-governed** — write SELECT/INSERT/UPDATE/DELETE policies keyed on `bucket_id` and path via `storage.foldername(name)`; don't leave buckets implicitly open.
- **Statement timeouts and role-level limits** so an over-broad query (or injection) can't run unbounded.
- **OpenAPI/introspection**: rely on Supabase having removed `anon`-key OpenAPI access; still treat schema names as semi-public and don't depend on obscurity.
- **Network**: restrict direct Postgres connections; for server workloads prefer pooled/private access over exposing 5432.

### Detection & Monitoring

- **Supabase Security Advisor / one-click RLS audit** — run on every deploy; fail CI on "RLS Disabled in Public" and "Function Search Path Mutable".
- **`pg_policies` / `information_schema.role_table_grants` review** — script a check that every table in exposed schemas has RLS enabled and that `anon`/`authenticated` hold no unexpected grants.
- **Migration linting** — block PRs that `CREATE TABLE` in an exposed schema without a matching `ENABLE ROW LEVEL SECURITY` + grant/policy.
- **PostgREST logs** — alert on `42501` spikes (probing for ungranted tables) and unusual `/rpc/` traffic.
- **Leaked-key auto-revocation** — Supabase auto-revokes secret keys pushed to public GitHub; still wire your own secret-scanning (gitleaks) into CI.
- **Audit `SECURITY DEFINER` functions** — periodically list them (`pg_proc.prosecdef = true`) and verify each pins `search_path` and avoids dynamic concatenation.

## How to Apply

### Decision Checklist

1. **Is this table reachable by the Data API?** (Is it in `public` or another exposed schema?) If yes, RLS **must** be enabled and policies written.
2. **What can `anon` and `authenticated` actually do here?** Check the *grants*, not just the policies. Revoke defaults; grant the minimum operations and columns.
3. **Should this be in `public` at all?** Prefer a base table in a non-exposed schema + a curated view/function in an `api` schema.
4. **Does this RPC use `SECURITY DEFINER`?** If so: `set search_path = ''`, fully qualify every object, parameterize all SQL, allowlist any dynamic identifier, and `REVOKE EXECUTE FROM PUBLIC`.
5. **Are sensitive columns excluded from client grants?** `email`, `is_admin`, payment ids — never table-level granted to `anon`/`authenticated`.
6. **Where does the secret/`service_role` key live?** Server-only. If it could reach a browser, treat it as compromised and rotate.
7. **Did the Security Advisor pass?** No open advisories before shipping.

### Common Mistakes

1. **Enabling RLS but forgetting grants — or revoking grants but forgetting RLS.** They are two independent locks; an attacker only needs one to be open. Verify both.
2. **Assuming a table is private because it "isn't in the UI."** If it's in `public` and granted, it's on the internet via the Data API.
3. **`USING (true)` "to get it working."** That is an explicit allow-all policy; it disables the protection you enabled.
4. **`SECURITY DEFINER` with the default mutable `search_path`.** Hijackable; always `set search_path = ''` and fully qualify.
5. **Building RPC SQL by string concatenation.** Injection that runs with the definer's RLS-bypassing privileges. Use parameters and `%L`/`%I`.
6. **Table-level grants exposing every column.** Use column-level `GRANT SELECT (col_a, col_b)` for partial exposure.
7. **Leaving `EXECUTE` on functions as default `PUBLIC`.** Revoke, then grant to specific roles.
8. **Shipping the `service_role`/secret key to the client** (or in `NEXT_PUBLIC_*`). It bypasses every RLS policy.
9. **Adding internal schemas to "Exposed schemas"** without auditing their tables and grants.
10. **Trusting `getSession()` server-side** to gate writes instead of grants/RLS + `getUser()` — cookies are spoofable (see 30-supabase-auth).

### Integration with Other Topics

- **28-supabase-rls** — the row-level half of this story: policy design, `(select auth.uid())` initPlan caching, `USING` vs `WITH CHECK`, indexing policy columns.
- **30-supabase-auth** — `@supabase/ssr` cookie auth; use `getUser()` (revalidated), never trust `getSession()` server-side; `web/middleware.ts` refreshes tokens.
- **29-supabase-keys-and-roles** — publishable vs secret key model, legacy `anon`/`service_role` migration and removal timeline, JWT signing-key rotation.
- **21-python-injection-sqli** — same code/data confusion class; a `service_role` Python writer that gets injected bypasses every RLS policy.
- **37-api-keys-and-tokens** (API auth) and **06-authorization-access-control** (authorization fundamentals) — PostgREST turns DB grants into API authz; align with the broader API authentication and authorization model.
- **39-secrets-management** — keep the secret/`service_role` key (and the repo's hardcoded `FRED_API_KEY` fallback) out of client bundles and version control.
- **52-securing-vibecoded-checklist** — AI-scaffolded Supabase apps routinely ship un-RLS'd, over-granted tables (cf. CVE-2025-48757); audit every generated table.

## Resources

### Essential Reading

- Supabase Docs — *Securing your API* (RLS opt-in, grants, exposed schemas, removing OpenAPI access).
- Supabase Docs — *RLS performance and best practices* (lint `0003_auth_rls_initplan`, `SECURITY DEFINER` helpers, `search_path` hardening).
- Supabase Docs — *API keys* (publishable/secret model, legacy key timeline, JWT signing keys).
- PostgreSQL Docs — *GRANT*, *Privileges*, *Row Security Policies*, and *Writing SECURITY DEFINER Functions Safely* (the `search_path` section).
- PostgREST Docs — *Schema Isolation* and *Roles & Permissions* (how the API maps to DB grants).
- OWASP Top 10 2025 — A01 Broken Access Control, A02 Security Misconfiguration.

### Online Resources

- Supabase Blog — *Security retro 2025* (advisors, leaked-key auto-revocation, OpenAPI-spec access removal).
- NVD — CVE-2025-48757 (Lovable insufficient-RLS, CWE-863) as an illustration of the missing-RLS class.
- PostgREST GitHub Security Advisories page (confirm: no published advisories — ignore the false CVE-2022-35912 claim).
- MITRE CWE-863 / CWE-862 / CWE-285 entries.
- Supabase Security Advisor and one-click RLS audit (in the project dashboard).

### Practice Exercises

1. Create a table in `public` with **no** RLS, query it with the publishable key from `curl`, then enable RLS, `REVOKE ALL FROM anon, authenticated`, and add least-privilege grants + policies; confirm the anonymous query now returns nothing.
2. Convert a table-level `GRANT SELECT` to **column-level** grants so `anon` can read `id, display_name` but not `email`/`is_admin`; prove the excluded columns return `42501` when requested.
3. Write a `SECURITY DEFINER` RPC with a mutable `search_path` and unqualified table name; demonstrate (in a sandbox) how an object earlier on the path changes its behavior, then fix it with `set search_path = ''` and full qualification.
4. Refactor an RPC that concatenates a `text` argument into `EXECUTE` to use bound parameters and `format(%I)` with an identifier allowlist; verify an injected argument is rejected, not executed.
5. Move a base table into a non-exposed schema, expose a filtered view in an `api` schema with only the intended columns, switch the project's Exposed Schemas to `api`, and confirm the base table is no longer reachable via the Data API.
6. Run the Supabase Security Advisor against the `investing` project; resolve every "RLS Disabled in Public" and "Function Search Path Mutable" finding and add the audit to CI.
