# Supabase Row Level Security (RLS)

> **Category**: supabase-baas-database · **Stack**: Supabase · **OWASP/CWE**: OWASP A01:2025 Broken Access Control · A02:2025 Security Misconfiguration · CWE-862 (Missing Authorization) · CWE-863 (Incorrect Authorization) · CWE-285 (Improper Authorization) · **Severity**: Critical · **Investing-relevance**: `scan_runs`, `picks`, and `user_profiles` are reachable with the publishable/anon key — RLS is the *only* thing standing between an attacker and every user's private portfolio and pick data.

## Profile

### What It Is

Supabase auto-exposes your Postgres `public` schema as a REST (PostgREST) and realtime Data API. Any client holding the publishable key (`sb_publishable_...`, formerly `anon`) can issue `select`/`insert`/`update`/`delete` against exposed tables straight from the browser. The *only* per-row authorization boundary in that model is **Row Level Security (RLS)** — Postgres policies that decide which rows each role and authenticated user may read or write.

RLS is **opt-in per table**. Enabling it (`ALTER TABLE ... ENABLE ROW LEVEL SECURITY`) flips the table to deny-by-default: with RLS on and *no* policy, every row is hidden. You then add `CREATE POLICY` statements that grant access. The two clauses that matter:

- **`USING`** — a boolean expression evaluated against *existing* rows to decide visibility/eligibility. Applies to `SELECT`, `UPDATE`, `DELETE`. A row the `USING` expression rejects is simply not seen.
- **`WITH CHECK`** — a boolean expression evaluated against the *new/proposed* row values. Applies to `INSERT` and `UPDATE`. A row that fails `WITH CHECK` causes the write to error.

Policies read the request identity through helper functions: `auth.uid()` (the authenticated user's UUID, from the JWT `sub` claim) and `auth.jwt()` (the full decoded JWT, e.g. `auth.jwt() ->> 'email'` or custom claims). For `anon` requests `auth.uid()` is `NULL`.

This file covers enabling RLS correctly, structuring policies per operation, `USING` vs `WITH CHECK`, the recursive-policy and forgot-to-enable failure modes, and the performance patterns (init-plan-wrapped `auth.uid()`, policy-column indexes, `SECURITY DEFINER` helpers) that keep RLS both safe and fast.

### Why It Matters (impact / blast radius)

- **Forgetting RLS = a public database.** A table in the exposed schema *without* RLS, or with RLS on but no policy plus standing `anon`/`authenticated` grants, is readable (and sometimes writable) by anyone with the publishable key — which ships in your client bundle. This is the single most common Supabase data breach.
- **Per-user data exposure.** A too-broad policy (`USING (true)`) on a table like `user_profiles` leaks every user's row to every user. Maps to **A01 Broken Access Control** / **CWE-863**.
- **Tenant/data integrity loss.** A missing `WITH CHECK` on `INSERT`/`UPDATE` lets an authenticated user write rows attributed to *other* users (e.g. set `user_id` to someone else's UUID).
- **Recursive lockout or bypass.** A policy that queries the same table it protects either deadlocks into "infinite recursion detected in policy" errors or, if mis-handled, weakens the check.
- **Silent.** Over-exposure produces normal `200`s; you will not notice until data is scraped. There is no error to alert on.

### Where It Appears (affected stacks/components)

- **Every table in an exposed schema** (`public` by default). Includes views and, importantly, `storage.objects` (Storage is RLS-governed) and any table you add later.
- **Browser/edge clients using the publishable/`anon` key** — Next.js (`@supabase/ssr`), mobile, SPAs. The key is public by design; RLS is the control.
- **Realtime subscriptions** — subscriptions respect RLS only when configured to; an unsecured table streams changes to subscribers.
- **`service_role` / `sb_secret_...` server code** — these keys **bypass RLS entirely**. Any endpoint using them is your own trusted path and must enforce its own authorization.

For the *investing* project: `scan_runs` is anon-readable only when `is_public = true`; `picks` are gated through their parent `scan_runs`; `user_profiles` is keyed on `auth.uid() = id`. The Cloudflare Worker backend writes with the `service_role` key (bypassing RLS) behind timing-safe bearer auth (see `37-api-keys-and-tokens`). The frontend reads with `NEXT_PUBLIC_SUPABASE_ANON_KEY` — so if any of those policies is wrong, private picks leak to the world.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10:2025 A01** — Broken Access Control (missing/weak RLS).
- **OWASP Top 10:2025 A02** — Security Misconfiguration (over-exposed schema, standing grants, RLS off).
- **CWE-862** Missing Authorization · **CWE-863** Incorrect Authorization · **CWE-285** Improper Authorization.
- **CVE-2025-48757** — CVSS 9.3 Critical, CWE-863. Insufficient RLS in Lovable-generated apps allowed unauthenticated read/write to arbitrary tables. (AI-codegen RLS failure, vendor-disputed — illustrative of the *missing-RLS class*, not a Supabase platform flaw. See below.)
- Supabase Security Advisor lint **`0003_auth_rls_initplan`** (Auth RLS Initialization Plan) and the "RLS Disabled in Public" / "Function Search Path Mutable" lints.

## Attack Surface & Techniques

### Attack Vectors

1. **Table with RLS disabled.** Attacker grabs the publishable key from the JS bundle, hits `https://<project>.supabase.co/rest/v1/<table>?select=*`, and reads everything. No auth needed.
2. **RLS enabled but `USING (true)`.** The classic "I just wanted it to work" policy. Every authenticated user reads every row of `user_profiles`/`picks`.
3. **Missing `WITH CHECK` on writes.** `INSERT`/`UPDATE` policy has only `USING` (or `WITH CHECK (true)`); an authenticated user inserts/updates rows owned by another `user_id`, forging ownership.
4. **`anon` read on data meant for owners only.** A policy scoped `TO public` (the default when `TO` is omitted) instead of `TO authenticated` lets unauthenticated requests in.
5. **Standing grants on a no-policy table.** RLS on + zero policies *should* deny all, but if the role still has table grants and RLS is somehow off, PostgREST exposes it. Defense-in-depth: `REVOKE` default grants.
6. **Recursive policy / helper that re-triggers RLS.** A policy on `team_members` that subqueries `team_members` to check membership recurses. A `SECURITY INVOKER` helper that reads the protected table does the same.
7. **JWT/claim spoofing assumptions.** Trusting a client-set value (e.g. a header, or `getSession()` cookie without revalidation) instead of `auth.uid()`/`auth.jwt()` from the verified token.
8. **`service_role` key leakage.** Any client that obtains it bypasses RLS for the whole database. Secret keys are rejected in browsers and auto-revoked if pushed to public GitHub, but a leaked legacy `service_role` JWT is game over.

### Real-World Examples / CVEs

- **CVE-2025-48757** (CVSS 9.3, CWE-863). Apps generated by Lovable (AI app builder) through 2025-04-15 shipped Supabase tables with insufficient/absent RLS, letting unauthenticated users read and write arbitrary tables — emails, payment data, secrets. The vendor disputed it as a usage/codegen issue rather than a platform bug; the fix is to *generate and enforce RLS*. Treat this as the canonical example of the **forgot-to-enable-RLS** class that dominates "vibecoded" Supabase apps, not as a Supabase-core vulnerability.
- **No verifiable PostgREST RLS-bypass CVE exists.** A circulating blog claim cites *CVE-2022-35912* as a PostgREST RLS bypass — that ID is actually a **Grails RCE** and is unrelated. PostgREST's GitHub Security Advisories page lists no published advisories. Do not cite a "PostgREST RLS-bypass CVE."
- **Supabase 2025 hardening (changelog).** Supabase removed OpenAPI-spec (schema introspection) access via the `anon` key, shrinking what an unauthenticated client can enumerate, and added one-click RLS audits and leaked-key auto-revocation.

### Threat Model (who, what, severity)

- **Who:** any unauthenticated remote party (has the public publishable key from your bundle) for missing-RLS tables; any *authenticated* user for over-broad or write-unchecked policies. No special tooling — `curl` against the REST endpoint.
- **What:** bulk read of other users' rows; write/forge rows under another identity; in the worst case (`service_role` leak) full DB read/write bypassing all policies.
- **Severity:** **Critical** when a sensitive table lacks RLS or uses `USING (true)`; **High** for missing `WITH CHECK`; pre-auth and trivially exploitable in the missing-RLS case.
- **Likelihood:** high. The publishable key is public, the REST API is discoverable from the project URL, and the default "it works in dev" path leaves RLS off.

## Mitigations

### Primary Defenses

- [ ] **Enable RLS on every table in an exposed schema** — `ALTER TABLE public.<t> ENABLE ROW LEVEL SECURITY;` — including ones you think are "internal." Run the Supabase Security Advisor and clear every "RLS Disabled in Public" finding.
- [ ] **Write one explicit policy per operation** (`SELECT`/`INSERT`/`UPDATE`/`DELETE`) rather than `FOR ALL`, so each gets the right `USING`/`WITH CHECK`.
- [ ] **Set both `USING` and `WITH CHECK`** on `UPDATE` policies; set `WITH CHECK` on `INSERT`. Never leave writes with only a `USING` clause.
- [ ] **Always specify `TO authenticated` / `TO anon`** so the policy is evaluated only for the intended role (and skipped — not silently granting — for others).
- [ ] **Scope rows to identity with `(select auth.uid())`**, not `auth.uid()` bare — wrap volatile auth calls in a subselect so Postgres caches them per statement (init-plan). Same for `(select auth.jwt())`.
- [ ] **Index every column referenced in a policy** (`user_id`, `id`, `bucket_id`) — large-table speedups over 100x are reported.
- [ ] **Use `SECURITY DEFINER` helper functions** for cross-table/membership checks to avoid recursive RLS, and **pin `search_path`** (`SET search_path = ''`, fully-qualify objects) to block search-path hijacking.
- [ ] **`REVOKE` default grants** from `anon`/`authenticated` and prefer a dedicated exposed schema (`api`) over `public` for defense in depth.
- [ ] **Keep `service_role`/`sb_secret_...` keys server-only.** They bypass RLS; never ship them to the browser/edge bundle.

### Secure Code Patterns

**Enable RLS and own-rows access (the `user_profiles` case).**

```sql
-- BAD: table exposed via the Data API with NO RLS.
-- Anyone with the publishable key reads every user's profile.
create table public.user_profiles (
  id uuid primary key references auth.users (id),
  display_name text,
  portfolio_visibility text
);
-- (no ALTER TABLE ... ENABLE ROW LEVEL SECURITY)  -> fully public
```

```sql
-- GOOD: deny-by-default, then grant each operation to the owner only.
alter table public.user_profiles enable row level security;

-- Index the column the policies filter on.
create index if not exists user_profiles_id_idx on public.user_profiles (id);

create policy "profiles: owner can read"
  on public.user_profiles
  for select
  to authenticated
  using ( (select auth.uid()) = id );

create policy "profiles: owner can insert"
  on public.user_profiles
  for insert
  to authenticated
  with check ( (select auth.uid()) = id );

create policy "profiles: owner can update"
  on public.user_profiles
  for update
  to authenticated
  using      ( (select auth.uid()) = id )   -- which rows may be targeted
  with check ( (select auth.uid()) = id );  -- what the row may become
```

**Public-vs-private read (the `scan_runs` / `picks` gating case).**

```sql
-- GOOD: anon may read a scan_run only when explicitly public;
-- the owner always can. Note TO anon vs TO authenticated split.
alter table public.scan_runs enable row level security;
create index if not exists scan_runs_owner_idx on public.scan_runs (owner_id);

create policy "scan_runs: public ones are readable by anyone"
  on public.scan_runs
  for select
  to anon, authenticated
  using ( is_public = true );

create policy "scan_runs: owner reads own (public or not)"
  on public.scan_runs
  for select
  to authenticated
  using ( (select auth.uid()) = owner_id );

-- picks inherit visibility from their parent scan_run via EXISTS.
alter table public.picks enable row level security;
create index if not exists picks_scan_run_idx on public.picks (scan_run_id);

create policy "picks: readable when parent scan_run is readable"
  on public.picks
  for select
  to anon, authenticated
  using (
    exists (
      select 1
      from public.scan_runs sr
      where sr.id = picks.scan_run_id
        and ( sr.is_public = true or sr.owner_id = (select auth.uid()) )
    )
  );
```

**Avoid recursive policies with a `SECURITY DEFINER` helper.** A membership check that queries the protected table from inside its own policy recurses. Centralize it in a definer function (which bypasses RLS *inside the function only*), with a pinned `search_path`.

```sql
-- BAD: policy on team_members queries team_members -> infinite recursion.
create policy "members can see team members"
  on public.team_members for select to authenticated
  using (
    team_id in (
      select team_id from public.team_members where user_id = auth.uid()  -- recurses!
    )
  );
```

```sql
-- GOOD: SECURITY DEFINER helper breaks the recursion and is reusable.
create or replace function public.is_team_member(target_team uuid)
returns boolean
language sql
security definer
set search_path = ''            -- prevent search-path hijacking
stable
as $$
  select exists (
    select 1
    from public.team_members tm
    where tm.team_id = target_team
      and tm.user_id = (select auth.uid())
  );
$$;

-- Lock the function down: only let app roles call it.
revoke execute on function public.is_team_member(uuid) from public;
grant execute on function public.is_team_member(uuid) to authenticated;

create policy "members can see their team's rows"
  on public.team_members for select to authenticated
  using ( public.is_team_member(team_id) );
```

**Custom-claim / role checks via `auth.jwt()`.**

```sql
-- GOOD: read a custom claim from the verified JWT (not a client header).
create policy "admins can read all picks"
  on public.picks for select to authenticated
  using ( ((select auth.jwt()) -> 'app_metadata' ->> 'role') = 'admin' );
```

**Storage objects are RLS-governed too** — key policies on `bucket_id` and path.

```sql
-- GOOD: users may read/write only their own folder in the 'reports' bucket.
create policy "reports: users manage own folder"
  on storage.objects for select to authenticated
  using (
    bucket_id = 'reports'
    and (storage.foldername(name))[1] = (select auth.uid())::text
  );
```

**The trusted server path bypasses RLS — so authorize it yourself.**

```typescript
// GOOD: backend Worker uses the service_role key (RLS-bypassing) ONLY behind
// timing-safe bearer auth. RLS does NOT protect this path — your code must.
import { createClient } from '@supabase/supabase-js'

// service_role / sb_secret_... — never expose to the browser; bypasses RLS.
const admin = createClient(env.SUPABASE_URL, env.SUPABASE_SERVICE_ROLE_KEY, {
  auth: { persistSession: false, autoRefreshToken: false },
})

// Only reach here after timingSafeEqual on the FULLSCAN_SECRET bearer token.
await admin.from('scan_runs').insert(validatedRow) // authorized by OUR check, not RLS
```

### Defense in Depth

1. **Schema exposure** — prefer a dedicated `api` schema over `public`; don't auto-expose tables you never query from clients.
2. **Grants** — `REVOKE` default `select/insert/update/delete` from `anon`/`authenticated`; grant back deliberately. RLS *and* grants must both pass.
3. **RLS policies** — the per-row gate; deny-by-default, least-privilege per operation.
4. **Verified identity** — server code calls `supabase.auth.getUser()` (revalidates the token against the Auth server). Never trust `getSession()` server-side for authz — cookies are spoofable and it doesn't revalidate.
5. **Key hygiene** — publishable key in the client; secret/`service_role` only server-side; rotate via JWT signing keys / scoped secret keys; rely on leaked-key auto-revocation as a backstop, not a plan.
6. **App-layer checks** — middleware/DAL re-verify (see `16-nextjs-middleware-authz`) so a policy gap isn't the only thing between an attacker and the data.

The principle: RLS is the *last* line that survives an app-layer bypass — so it must be airtight, and it must not be the *only* line.

### Detection & Monitoring

- **Supabase Security Advisor / lints** — run on every migration; gate CI on zero "RLS Disabled in Public" and "Policy Exists RLS Disabled" findings.
- **Performance Advisor `0003_auth_rls_initplan`** — flags un-wrapped `auth.uid()`/`auth.jwt()` causing per-row re-evaluation.
- **CI policy test** — query each exposed table with the *anon* key and assert it returns only the rows it should (zero for owner-only tables). See exercises.
- **Migration review** — every `create table` in `public` must be accompanied by `enable row level security` + policies in the same migration; block PRs that add a table without them.
- **`pg_policies` / `pg_class.relrowsecurity` audit** — periodically diff actual policies and `rowsecurity = true` against expectations.
- **Leaked-key alerts** — Supabase auto-revokes secret keys pushed to public GitHub; still alert on it so you rotate intentionally.

## How to Apply

### Decision Checklist

- Is RLS **enabled** on every table/view in the exposed schema (and on `storage.objects` buckets)?
- Does each table have an explicit policy **per operation**, with `WITH CHECK` on all writes?
- Is every policy scoped with `TO anon` / `TO authenticated` rather than defaulting to `public`?
- Are `auth.uid()` / `auth.jwt()` calls wrapped as `(select auth.uid())` and the filtered columns indexed?
- Do any policies query the table they protect (recursion)? If so, move the check into a `SECURITY DEFINER` helper with a pinned `search_path`.
- Have you `REVOKE`d default grants and considered a dedicated `api` schema?
- Is the `service_role`/secret key strictly server-side, with its own authorization on every endpoint that uses it?
- Does server code use `getUser()` (revalidating) for authz, never bare `getSession()`?

### Common Mistakes

1. **Forgetting to enable RLS.** The number-one Supabase breach. A table in `public` without RLS is a public API. Always pair `create table` with `enable row level security` in the same migration.
2. **`USING (true)` "to make it work."** Grants every row to everyone in the role. Scope to `(select auth.uid()) = user_id` (or your tenancy column).
3. **Omitting `WITH CHECK` on writes.** Lets users insert/update rows under another `user_id`. `USING` alone does not validate the new row.
4. **Leaving `TO` unset.** The policy defaults to `public`, so `anon` requests are evaluated against it — often unintentionally granting unauthenticated access.
5. **Bare `auth.uid()` in policies.** Re-evaluated per row; on large tables it tanks performance. Wrap it: `(select auth.uid())`.
6. **Not indexing policy columns.** RLS adds a `WHERE` to every query; without an index on `user_id`/`id` it scans. Index them.
7. **Recursive policies.** A policy that subqueries its own table throws "infinite recursion detected in policy." Use a `SECURITY DEFINER` helper.
8. **Unpinned `search_path` in a `SECURITY DEFINER` function.** Enables search-path hijacking (Supabase "Function Search Path Mutable" lint). Set `search_path = ''` and fully-qualify.
9. **Assuming `service_role` is protected by RLS.** It bypasses RLS completely; that path needs its own auth.
10. **Trusting `getSession()` server-side.** Cookies are spoofable and it doesn't revalidate the JWT — use `getUser()` for authorization decisions.

### Integration with Other Topics

- `16-nextjs-middleware-authz` — RLS is the data-layer backstop for the middleware-bypass class; make it the layer that survives a skipped middleware check.
- `29-supabase-keys-and-roles` (supabase-baas-database) — publishable vs secret keys, JWT signing keys, rotation; RLS only matters because the publishable key is public.
- `33-baas-data-exposure` (supabase-baas-database) / `31-supabase-storage-edge-functions` — PostgREST schema/grant exposure and API enumeration, plus Storage RLS, that complement table policies here.
- `37-api-keys-and-tokens` (api-auth-security) — the static bearer tokens and timing-safe comparison guarding the `service_role` (RLS-bypassing) backend path.
- `39-secrets-management` family — keeping the `service_role`/secret key off the client.
- `47-vibecoded-risk-overview` / `52-securing-vibecoded-checklist` — the AI-codegen missing-RLS class (CVE-2025-48757) and a fast audit gate.

## Resources

### Essential Reading

- Supabase docs — Row Level Security (policies, `USING`/`WITH CHECK`, `auth.uid()`/`auth.jwt()`).
- Supabase docs — "RLS Performance and Best Practices" (init-plan wrapping, indexing, `TO role`, `SECURITY DEFINER`).
- Supabase docs — "Securing your API" (schema exposure, grants, dedicated `api` schema).
- OWASP Top 10:2025 — A01 Broken Access Control, A02 Security Misconfiguration.
- CWE-862 Missing Authorization; CWE-863 Incorrect Authorization; CWE-285 Improper Authorization.

### Online Resources

- Supabase RLS perf guide — https://supabase.com/docs/guides/troubleshooting/rls-performance-and-best-practices-Z5Jjwv
- Securing your API — https://supabase.com/docs/guides/api/securing-your-api
- API keys — https://supabase.com/docs/guides/api/api-keys
- Next.js server-side auth (`getUser()` vs `getSession()`) — https://supabase.com/docs/guides/auth/server-side/nextjs
- CVE-2025-48757 — https://nvd.nist.gov/vuln/detail/CVE-2025-48757
- Supabase 2025 security retro — https://supabase.com/blog/supabase-security-2025-retro

### Practice Exercises

1. **Prove the leak, then fix it.** Create a table in `public` *without* RLS, then query it with only the anon key (`curl <url>/rest/v1/<table>?select=* -H "apikey: <publishable>"`) and confirm full read. Enable RLS + an owner policy and confirm it returns zero rows for anon.
2. **`USING` vs `WITH CHECK`.** Write an `UPDATE` policy with only `USING`, then try to update a row to set `user_id` to a different UUID and observe it succeed (the bug). Add `WITH CHECK ((select auth.uid()) = user_id)` and confirm the forged update now errors.
3. **Init-plan perf.** On a table with 1M rows, compare `explain analyze` for a policy using `auth.uid() = user_id` vs `(select auth.uid()) = user_id` (with an index on `user_id`). Record the difference.
4. **Break and fix recursion.** Reproduce "infinite recursion detected in policy" with a self-referential membership policy, then refactor into a `SECURITY DEFINER` helper with `set search_path = ''`.
5. **CI guard.** Write a test that, for each owner-scoped table, signs in as user A, queries with the anon/user-A client, and asserts user B's rows are never returned. Wire it into CI alongside the Supabase Security Advisor.
