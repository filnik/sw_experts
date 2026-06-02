# BaaS Data Exposure & API Enumeration

> **Category**: supabase-baas-database · **Stack**: Supabase · **OWASP/CWE**: OWASP A01:2025 (Broken Access Control), OWASP A02:2025 (Security Misconfiguration), CWE-862 (Missing Authorization), CWE-863 (Incorrect Authorization), CWE-285 (Improper Authorization) · **Severity**: Critical · **Investing-relevance**: Supabase auto-exposes the `public` schema as a REST/GraphQL Data API reachable with the publishable/`anon` key; `scan_runs`, `picks`, and `user_profiles` are only as private as their RLS policies — a single forgotten `ENABLE ROW LEVEL SECURITY` dumps the table to the internet.

## Profile

### What It Is

Backend-as-a-Service (BaaS) platforms like Supabase trade boilerplate for a generated, internet-facing API. When you create a table in the `public` schema, Supabase's PostgREST layer **automatically** publishes it as a REST endpoint (`/rest/v1/<table>`), and the `pg_graphql` extension exposes it over GraphQL (`/graphql/v1`). The `anon` / `sb_publishable_...` key needed to call these is shipped to the browser by design (`NEXT_PUBLIC_SUPABASE_ANON_KEY`).

This is the BaaS bargain: you get an instant API, but **the API is on by default and the access control is opt-in**. Row Level Security (RLS) is the gate, and Postgres ships with RLS *disabled* per table. The exposure failure modes are:

- **Over-permissive auto-generated APIs** — a table with RLS off (or RLS on but with broad standing `GRANT`s to `anon`) is fully readable/writable by anyone with the publishable key.
- **Table / endpoint enumeration** — PostgREST is uniform and predictable; once an attacker has a table name, the CRUD surface (`select`, `insert`, `update`, `delete`, filters, ordering) follows mechanically.
- **Exposing internal columns** — `SELECT *` semantics mean every column ships unless you restrict it: internal flags, raw scores, soft-delete columns, `email`, `stripe_customer_id`, moderation notes.
- **GraphQL introspection** — `pg_graphql` answers `__schema` introspection queries, handing an attacker a typed map of every exposed table, column, and relationship.
- **Default-public anti-patterns** — RLS left off "for now," `service_role` accidentally shipped to the client, broad grants copied from a tutorial.

The fix is not one switch. It is **data minimization** (expose only what the client needs), **schema isolation** (don't expose `public` raw), and **RLS + grant hygiene** on everything reachable.

### Why It Matters (impact / blast radius)

A missing RLS policy on a Supabase table is not a "low-severity info leak" — it is unauthenticated read/write to a production database table, mapping directly to **OWASP A01 Broken Access Control**:

- **Read**: the entire table, including columns you forgot were sensitive, exfiltrated with one HTTP GET and `?select=*&limit=...` pagination.
- **Write**: if `INSERT`/`UPDATE`/`DELETE` grants are also open, an attacker mutates or destroys rows — fake `picks`, poisoned `scan_runs`, account takeover by updating `user_profiles`.
- **Enumeration compounds it**: because PostgREST is so regular, one exposed table tells the attacker the URL pattern for *every* table; GraphQL introspection then reveals which others exist.

The blast radius is the dataset, not a single record. For the investing app, an open `picks` table leaks proprietary signal data; an open `user_profiles` table leaks PII; a writable `scan_runs` corrupts the public feed. And because the `anon` key is public, there is no credential to steal — the only thing standing between the attacker and the data is the policy you may have forgotten to write.

### Where It Appears (affected stacks/components)

- **Supabase PostgREST Data API** — `https://<ref>.supabase.co/rest/v1/<table>`, the primary auto-generated REST surface.
- **Supabase GraphQL** (`pg_graphql`) — `/graphql/v1`, including schema introspection.
- **The `public` schema** — exposed by default; every table, view, and `SECURITY DEFINER`-less function you put there is a candidate endpoint.
- **`storage.objects`** — files are RLS-governed too; a bucket with permissive policies is a public file dump.
- **Client SDK calls** — `supabase.from('table').select()` from Next.js client components run with the publishable key and are fully attacker-replayable.
- **Other BaaS** — the same class affects Firebase (open Firestore/RTDB rules), Hasura (default-permissive permissions), Appwrite, Nhost. The pattern is universal: generated API + opt-in authz.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP A01:2025** — Broken Access Control (missing/weak RLS).
- **OWASP A02:2025** — Security Misconfiguration (over-exposed schema, default grants, leaked keys).
- **CWE-862** — Missing Authorization (RLS disabled, no policy).
- **CWE-863** — Incorrect Authorization (policy present but wrong/too broad).
- **CWE-285** — Improper Authorization (umbrella).
- **CVE-2025-48757** — Critical (CVSS 9.3), CWE-863: insufficient RLS in Lovable-generated apps allowed unauthenticated read/write. Illustrative of the missing-RLS *class*; vendor-disputed, not a Supabase-core flaw (see below).

## Attack Surface & Techniques

### Attack Vectors

1. **Grab the publishable key, then enumerate.** The `anon`/`sb_publishable_...` key is in the page source or a JS bundle by design. With it and the project URL, an attacker hits `/rest/v1/<guess>` for common names (`users`, `profiles`, `orders`, `picks`, `scan_runs`, `payments`). A `200` with rows means missing RLS; a `404`/`42P01` means no such table; a `401`/`42501` means it's locked down.
2. **GraphQL introspection.** A single POST to `/graphql/v1` with an `__schema { types { name fields { name } } }` query returns the full typed map of exposed tables and columns — no guessing required.
3. **OpenAPI/schema spec.** Historically PostgREST served an OpenAPI document describing every endpoint at the root. (Supabase removed OpenAPI-spec access via the `anon` key in a 2025 change — but self-hosted or misconfigured deployments may still expose it.)
4. **Column harvesting via `select`.** `?select=*` returns every column; attackers specifically request suspected sensitive columns (`?select=email,stripe_customer_id,is_admin`) to confirm internal fields.
5. **Filter-based exfiltration & oracle attacks.** PostgREST operators (`eq`, `gt`, `like`, `in`, `not`) let an attacker page through and binary-search a table even under partial restrictions, and probe row existence as a boolean oracle.
6. **Write probing.** `POST`/`PATCH`/`DELETE` against the same endpoints test whether `INSERT`/`UPDATE`/`DELETE` grants leak — far more damaging than read.
7. **RLS-on-but-no-policy with standing grants.** A subtle trap: RLS enabled with **zero policies** denies access *only if* grants are also revoked. With default `anon`/`authenticated` grants still present and a permissive-by-omission setup, rows can still flow. Belt and suspenders: RLS **and** grant discipline.
8. **`service_role` key leaked to the client.** If a dev pastes the secret/`service_role` key into a `NEXT_PUBLIC_` var or a client bundle, RLS is bypassed entirely — game over. (New `sb_secret_...` keys are rejected in browsers with `401` and auto-revoked when pushed to public GitHub, which mitigates but does not eliminate this.)

### Real-World Examples / CVEs

- **CVE-2025-48757** (CVSS 3.1 **9.3 Critical**, CWE-863). Apps generated by **Lovable** (an AI app builder that uses Supabase as a backend) through 2025-04-15 frequently shipped with **insufficient or missing RLS**, allowing unauthenticated reads and writes to arbitrary tables via the auto-generated API. The fix is to generate and enforce RLS policies. **Framing**: this is *vendor-disputed* and is a property of the AI-generated code, **not a vulnerability in Supabase/PostgREST itself**. It is the canonical real-world instance of the missing-RLS / default-public class — cite it as such, not as a platform CVE.
- **No verified PostgREST RLS-bypass CVE.** A blog claim citing "CVE-2022-35912" for a PostgREST RLS bypass is **wrong** — CVE-2022-35912 is a Grails RCE, unrelated to PostgREST. PostgREST's GitHub Security Advisories page lists **no published advisories** for an RLS bypass. Treat any "PostgREST RLS-bypass CVE" as unconfirmed and do not cite an id.
- **The recurring incident pattern (not a single CVE).** Across 2023–2025, multiple breaches of Supabase/Firebase-backed startups traced to the same root cause: a public table/collection with no access rules, discovered by scanning the JS bundle for the project URL + anon key and replaying the API. The lesson is structural, not a one-off bug.

### Threat Model (who, what, severity)

| Actor | Capability | What they get | Severity |
|---|---|---|---|
| Unauthenticated internet user | Has the public anon/publishable key (it's in the bundle) | Reads any RLS-off table; enumerates via PostgREST/GraphQL | **Critical** |
| Authenticated low-priv user | Valid JWT (`authenticated` role) | Reads/writes rows other users' policies should block (broken `USING`/`WITH CHECK`) | **High** |
| Curious/automated scanner | Bot grepping public repos & bundles for keys + URLs | Mass enumeration of exposed projects | **High** |
| Insider / leaked secret key | Holds `service_role`/`sb_secret_...` | Full RLS bypass, all tables read/write | **Critical** |

Default severity is **Critical** because the precondition (a public key) is always met and the impact is the whole dataset.

## Mitigations

### Primary Defenses

- [ ] **Enable RLS on every table in any exposed schema** (`ALTER TABLE ... ENABLE ROW LEVEL SECURITY;`). No exceptions. Treat RLS-off in `public` as a production incident.
- [ ] **Write explicit policies with `TO authenticated` / `TO anon`** and both `USING` (read) and `WITH CHECK` (write) clauses. RLS-on with no policy = deny-all only if grants are also handled.
- [ ] **Revoke default grants** from `anon`/`authenticated` on tables that should not be directly client-reachable (`REVOKE ALL ON public.<table> FROM anon, authenticated;`), then grant narrowly.
- [ ] **Don't expose `public` raw — use a dedicated exposed schema** (e.g. `api`) containing only views/functions you intend clients to hit; keep base tables in a non-exposed schema.
- [ ] **Practice data minimization** — expose only required columns via narrow views; keep internal columns (`is_admin`, raw scores, `email`, payment refs) out of the client-facing surface.
- [ ] **Never ship `service_role` / `sb_secret_...` to the client.** Server-only. Use the new `sb_secret_...` format (browser-rejected, auto-revoked on leak) and scope/rotate it.
- [ ] **Disable GraphQL introspection / the GraphQL endpoint if unused**, or lock the `graphql` schema's grants so unauthenticated introspection returns nothing useful.
- [ ] **Run Supabase's Security Advisor / RLS audit** and resolve every `rls_disabled_in_public` finding before launch and in CI.

### Secure Code Patterns

**Enable RLS and scope by role/owner (the investing `picks` / `scan_runs` model).**

```sql
-- BAD: table created in public, no RLS. Auto-exposed to anyone with the anon key.
create table public.picks (
  id          uuid primary key default gen_random_uuid(),
  scan_run_id uuid references public.scan_runs(id),
  ticker      text,
  raw_score   numeric,        -- internal: should never reach the client
  notes       text
);
-- => GET /rest/v1/picks?select=* returns every row, including raw_score and notes.
```

```sql
-- GOOD: RLS on, default grants revoked, access gated through is_public on the parent run.
alter table public.picks enable row level security;
revoke all on public.picks from anon, authenticated;
grant select (id, scan_run_id, ticker) on public.picks to anon, authenticated; -- column-level: raw_score/notes withheld

-- anon may read picks only when the parent scan_run is public
create policy "picks readable when run is public"
  on public.picks
  for select
  to anon, authenticated
  using (
    exists (
      select 1
      from public.scan_runs sr
      where sr.id = picks.scan_run_id
        and sr.is_public = true
    )
  );
-- No insert/update/delete policy => writes denied for anon/authenticated.
-- Server writes use the service_role key (bypasses RLS) from the Worker, not the browser.
```

**Wrap auth calls for performance + correctness, and own-row policies.**

```sql
-- GOOD: user_profiles — each user sees and edits only their own row.
alter table public.user_profiles enable row level security;

create policy "own profile read"
  on public.user_profiles for select to authenticated
  using ( (select auth.uid()) = id );      -- (select ...) lets Postgres cache via initPlan (lint 0003)

create policy "own profile write"
  on public.user_profiles for update to authenticated
  using ( (select auth.uid()) = id )        -- which rows you may target
  with check ( (select auth.uid()) = id );  -- what the new row must satisfy

create index on public.user_profiles (id); -- index policy columns (large-table speedups >100x)
```

**Expose a minimized view in a dedicated schema instead of the raw table.**

```sql
-- GOOD: clients hit api.public_picks (curated columns only); base table stays unexposed.
create schema if not exists api;
grant usage on schema api to anon, authenticated;

create view api.public_picks
with (security_invoker = true) as          -- runs with caller's rights so base-table RLS still applies
select id, scan_run_id, ticker
from public.picks
where exists (
  select 1 from public.scan_runs sr
  where sr.id = picks.scan_run_id and sr.is_public = true
);
grant select on api.public_picks to anon, authenticated;
-- Internal columns (raw_score, notes) are simply not in the view.
```

> Note: create the view with `security_invoker = true` so base-table RLS is enforced for the caller. A plain (security-definer) view runs with the view owner's rights and can silently bypass RLS — a classic over-exposure footgun.

**Centralize checks in a `SECURITY DEFINER` helper with a pinned `search_path`.**

```sql
-- GOOD: reusable authorization helper; pinned search_path prevents hijacking.
create function public.can_read_run(run_id uuid)
returns boolean
language sql
security definer
set search_path = ''                       -- lint: "Function Search Path Mutable"
as $$
  select exists (
    select 1 from public.scan_runs sr
    where sr.id = run_id
      and (sr.is_public = true or sr.owner_id = (select auth.uid()))
  );
$$;
```

### Defense in Depth

- **Schema isolation**: base tables in a private schema, only views/RPCs in the exposed `api` schema. PostgREST cannot reach what isn't exposed.
- **Column-level grants** (`GRANT SELECT (col1, col2) ...`) and minimized views so `select=*` cannot leak internal fields even if a row is readable.
- **Key model upgrade**: adopt `sb_publishable_...` / `sb_secret_...`; the secret key is browser-rejected (`401`) and auto-revoked on public-GitHub leak. Use asymmetric JWT signing keys for local verification and zero-downtime rotation. (Legacy `anon`/`service_role` are slated for removal for existing projects in *late 2026* — a published plan, not a hard date.)
- **Server-side writes only via `service_role`**: keep the elevated key on the Cloudflare Worker (investing's `api.stockpickers.app`), never the edge/browser. Validate inputs with Zod before the privileged write.
- **Rate limiting** in front of the Data API (the investing POST endpoints currently have none) to blunt enumeration and mass exfiltration.
- **Disable unused surface**: turn off the GraphQL endpoint or introspection if the app is REST-only.

### Detection & Monitoring

- **Supabase Security Advisor**: resolve every `rls_disabled_in_public` and grant-related lint; gate deploys on a clean report.
- **CI guard**: a migration test that asserts `rowsecurity = true` for all tables in `public`/`api` (query `pg_tables`/`pg_class.relrowsecurity`) and that no policy uses `true` unconditionally for `anon`.
- **Self-enumeration in CI**: from CI, hit `/rest/v1/<table>` with the anon key for each table and assert non-`200` (or only the intended public rows) — catch over-exposure before users do.
- **Log review**: watch PostgREST/Supabase logs for high-cardinality enumeration patterns, bursts of `42501`/`404`, and unexpected `__schema` introspection queries.
- **Leaked-key alerting**: GitHub secret scanning + Supabase's auto-revocation; alert on any `sb_secret_`/`service_role` string in repos or bundles.

## How to Apply

### Decision Checklist

- Is this table in an **exposed** schema (`public`/`api`)? If yes, RLS **must** be on with explicit policies.
- Does the client actually need **direct** table access, or should it go through a **view/RPC** with minimized columns?
- For each policy: is `TO <role>` set, and are **both** `USING` and `WITH CHECK` present where writes are allowed?
- Did I **revoke default grants** and grant only the specific columns/operations needed?
- Are any **internal columns** (`is_admin`, raw scores, PII, payment refs) reachable via `select=*`? Remove them from the exposed surface.
- Is `service_role`/`sb_secret_...` **provably absent** from every client bundle and `NEXT_PUBLIC_` var?
- Is **GraphQL introspection** needed? If not, disable it.
- Does CI **fail** on a Security Advisor RLS finding?

### Common Mistakes

1. **Creating tables in `public` and "adding RLS later."** Later never comes; the table is public from the moment it exists. Enable RLS in the same migration.
2. **Enabling RLS but writing no policy, while leaving default grants.** Assuming RLS-on = locked. Without policies *and* grant discipline, the result can still leak. Revoke grants too.
3. **Trusting `SELECT *` / unfiltered views.** Shipping internal columns because nobody pruned the column list. Use column grants and curated views.
4. **`security_definer` views in the exposed schema.** They run with the owner's rights and bypass the caller's RLS — accidental full exposure. Use `security_invoker = true`.
5. **Leaking the `service_role` key.** Pasting it into a client env var, a Postman collection, or a bundle. It bypasses RLS entirely.
6. **Forgetting `storage.objects` is a table too.** Permissive storage policies make a bucket a public file dump.
7. **Citing a fake PostgREST CVE.** There is no verified PostgREST RLS-bypass CVE; CVE-2022-35912 is Grails RCE. Don't propagate it.
8. **Wrapping auth calls inconsistently.** `auth.uid()` without `(select ...)` re-evaluates per row and tanks performance on big tables (lint `0003_auth_rls_initplan`); but only wrap when the result is row-independent.

### Integration with Other Topics

- **28-supabase-rls** — the deep dive on RLS policy design, `initPlan` performance, and `SECURITY DEFINER` helpers; this file is the exposure/enumeration view of the same gate.
- **16-nextjs-middleware-authz** — why server code must use `getUser()` (revalidates) not `getSession()`, and how `@supabase/ssr` middleware refreshes tokens; complements client-side anon-key exposure.
- **34-api-authn-authz** (api-auth-security) — bearer/JWT validation and timing-safe comparison for the Worker endpoints that hold the privileged key.
- **39-secrets-management** (secrets-supply-chain) — keeping `service_role`/`sb_secret_...` out of client bundles and Git; the new key model and rotation.
- **11-security-headers-csp** — CSP and headers that limit where the anon key + Data API can be called from.
- **47-vibecoded-rls-gaps / 52-securing-vibecoded-checklist** (ai-vibecoded-security) — CVE-2025-48757 and the AI-codegen pattern of shipping tables without RLS; the launch checklist that catches it.
- **43-cloud-edge-security** — rate limiting and WAF in front of the Cloudflare edge to blunt enumeration of the Data API.

## Resources

### Essential Reading

- Supabase — *Securing your API* (RLS opt-in model, grants, schema exposure): https://supabase.com/docs/guides/api/securing-your-api
- Supabase — *API Keys* (legacy `anon`/`service_role` vs `sb_publishable_`/`sb_secret_`, rotation, browser rejection): https://supabase.com/docs/guides/api/api-keys
- Supabase — *RLS performance & best practices* (`initPlan`, `USING`/`WITH CHECK`, `TO role`, indexing, search_path): https://supabase.com/docs/guides/troubleshooting/rls-performance-and-best-practices-Z5Jjwv
- Supabase — *Server-Side Auth for Next.js* (`getUser()` vs `getSession()`, `@supabase/ssr` middleware): https://supabase.com/docs/guides/auth/server-side/nextjs
- Supabase — *Security 2025 retrospective* (Advisors, RLS audit, leaked-key auto-revocation, OpenAPI-spec removal): https://supabase.com/blog/supabase-security-2025-retro

### Online Resources

- OWASP Top 10:2025 — A01 Broken Access Control, A02 Security Misconfiguration: https://owasp.org/Top10/2025/
- NVD — CVE-2025-48757 (Lovable/AI-codegen insufficient RLS, CWE-863): https://nvd.nist.gov/vuln/detail/CVE-2025-48757
- PostgREST Security Advisories (verify the *absence* of RLS-bypass CVEs before citing one): https://github.com/PostgREST/postgrest/security/advisories
- PostgREST — Tables & Views / row-level security docs: https://postgrest.org/en/stable/references/api/tables_views.html
- MITRE CWE — CWE-862, CWE-863, CWE-285.

### Practice Exercises

1. **Enumerate your own project.** With only the project URL and anon key, script a sweep of likely table names against `/rest/v1/`. Classify each response (`200`+rows / `401`+`42501` / `404`). Fix anything that returns rows it shouldn't.
2. **Introspect GraphQL.** POST an `__schema` introspection query to `/graphql/v1` with the anon key. List what it reveals, then disable introspection or grants and confirm it returns nothing useful.
3. **Break and fix RLS.** Create a `public.secrets_demo` table with no RLS, confirm it's readable via the anon key, then enable RLS, revoke grants, add a `TO authenticated` own-row policy, and confirm anon is now denied.
4. **Minimize columns.** Take a table with an internal column (e.g. `raw_score`), confirm `?select=*` leaks it, then move client access to a `security_invoker` view that omits it and re-test.
5. **CI assertion.** Write a migration test that queries `pg_class.relrowsecurity` for every table in `public` and fails the build if any is `false`. Wire it into the investing repo's migration checks.
