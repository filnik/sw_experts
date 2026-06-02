# Authorization & Access Control

> **Category**: foundations · **Stack**: Cross · **OWASP/CWE**: OWASP A01:2021 Broken Access Control (also A01:2025) / CWE-862, CWE-863, CWE-639 (IDOR), CWE-285, CWE-269 · **Severity**: Critical · **Investing-relevance**: A single missing `auth.uid()` check or service_role misuse exposes every user's portfolio and picks.

## Profile

### What It Is

Authentication answers *who are you*; **authorization** answers *what are you allowed to do with this specific thing*. Access control is the enforcement of that decision at every protected operation.

Three models you will actually use:

- **RBAC (Role-Based Access Control)** — permissions attach to roles (`admin`, `editor`, `viewer`), users get roles. Simple, coarse-grained, scales poorly when rules depend on the *specific object* (e.g. "owner of this row").
- **ABAC (Attribute-Based Access Control)** — decisions are a function of attributes of subject, resource, action, and environment, expressed as policy (XACML is the canonical standard). Flexible, but policy can become hard to reason about.
- **ReBAC (Relationship-Based Access Control)** — permission is derived from a relationship graph: `user → owner → document`, `user → member → team → editor → folder`. Google **Zanzibar** is the reference design; **OpenFGA** and SpiceDB are open-source implementations. Best fit for sharing/hierarchy ("users who are members of a team that owns the folder").

Two orthogonal *levels* of check, and you must do **both**:

- **Function-level** (vertical): can this role call this endpoint/feature at all? (Can a normal user hit `POST /api/regenerate`?)
- **Object-level** (horizontal): for *this* request, may the caller act on *this specific resource*? (Is scan_run `42` owned by, or public to, this user?) Missing object-level checks are **IDOR/BOLA** and are the #1 cause of real breaches.

### Why It Matters (impact / blast radius)

Broken Access Control is **A01** — the top category in both OWASP Top 10 2021 and 2025. It is not a niche bug class; OWASP found it in the majority of tested applications. Blast radius is severe because authorization sits in front of *everything*: one missing check leaks or mutates data across tenants.

- **IDOR/BOLA**: incrementing an `id` in a URL returns another user's record. Mass-assignment + missing check = full-table exfiltration.
- **Vertical privilege escalation**: a regular user reaches admin functionality (hidden routes assumed safe, client-side-only role checks).
- **Horizontal privilege escalation**: user A reads/edits user B's data at the same privilege level.
- For "investing": a leaked or guessable id on `picks`/`scan_runs`, or a Worker route that trusts the client, exposes proprietary stock picks and could let an attacker trigger expensive `/api/regenerate` scans.

### Where It Appears (affected stacks/components)

- **API routes / controllers** — the single most common gap: authentication present, per-object authorization absent.
- **Next.js**: Server Actions, Route Handlers, and `middleware.ts` (middleware is for redirects/session refresh, *not* the authoritative authz boundary — see 16).
- **Cloudflare Workers + Hono**: bearer-gated POST endpoints; the **service_role** Supabase key bypasses RLS, so any logic flaw there is full DB access.
- **Supabase Postgres**: RLS policies are the object-level enforcement layer (see 28). RLS *off*, or policies using `USING (true)`, is broken access control.
- **Object storage / signed URLs**, GraphQL field resolvers, message queues, and admin panels.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10 A01:2021 / A01:2025** — Broken Access Control (in 2025, SSRF is folded into A01).
- **CWE-862** Missing Authorization · **CWE-863** Incorrect Authorization · **CWE-639** Authorization Bypass Through User-Controlled Key (IDOR) · **CWE-285** Improper Authorization · **CWE-269** Improper Privilege Management.
- **OWASP API Security Top 10 (2023)**: **API1 BOLA** (Broken Object Level Authorization), **API5 BFLA** (Broken Function Level Authorization).
- **OWASP ASVS v5.0.0 (May 2025)** — Chapter on Authorization (~350 requirements total across 17 chapters).

## Attack Surface & Techniques

### Attack Vectors

- **Parameter tampering / IDOR**: change `?id=`, path segments, JSON body fields, or a JWT `sub` claim and observe whether you get someone else's data.
- **Forced browsing**: directly request admin URLs or API paths the UI never links to (function-level / BFLA).
- **HTTP method/verb tampering**: `GET` is checked, `PUT`/`DELETE` is not; or framework treats `HEAD`/case-variant methods differently.
- **Mass assignment / over-posting**: send `{"role":"admin","is_public":true}` and hope the server binds fields it should not.
- **Metadata manipulation**: tampering with a JWT, cookie, or hidden field that encodes the role/permission instead of looking it up server-side.
- **CORS misconfiguration** that turns a state-changing endpoint into a cross-origin attack surface.
- **Path traversal to bypass scoping**: `../` or `..%2f` to escape a tenant-scoped path.
- **TOCTOU**: permission checked, then the referenced resource changes before use.

### Real-World Examples / CVEs

- **Broken Access Control is empirically the most common serious flaw** — A01 in OWASP Top 10 2021 *and* 2025, present in a large fraction of tested apps. Treat every object read/write as guilty until proven scoped.
- **CVE-2021-44228 (Log4Shell)** is the textbook *elevation*/RCE case (CWE-502/CWE-917). Affected Log4j2 **2.0-beta9 → 2.14.1**; **2.15.0** was incomplete, full mitigation in **2.16.0** (and **2.12.2** for Java 7), followed by **2.17.0** (for CVE-2021-45105) with **2.17.1** recommended; CVSS 10.0. It belongs to the injection/components family rather than pure access control, but it is the canonical "attacker gains elevated execution" example.
- IDOR/BOLA is so widespread that public bug-bounty disclosures appear constantly; rather than cite a specific app's id you might misremember, assume your numeric/sequential identifiers are enumerable and design accordingly. (Do not invent CVE numbers — describe the class.)

### Threat Model (who, what, severity)

| Who | What they do | Property violated (STRIDE) | Severity |
|-----|--------------|----------------------------|----------|
| Authenticated user (low priv) | Enumerate ids to read/modify others' rows (IDOR/BOLA) | Information disclosure / Tampering | Critical |
| Authenticated user | Reach admin-only function (forced browsing, BFLA) | Elevation of privilege | Critical |
| Anonymous user | Hit endpoint that skipped the authn/authz gate entirely | Elevation of privilege | High–Critical |
| Insider / compromised key | Abuse service_role / admin token that bypasses RLS | Elevation of privilege | Critical |
| Malicious client | Mass-assign privileged fields (`role`, `is_public`) | Tampering / EoP | High |

## Mitigations

### Primary Defenses

- [ ] **Deny by default.** Every resource starts inaccessible; access is granted only by an explicit allow rule. No allow rule reached → 403.
- [ ] **Enforce authorization on the server, at every request, per object.** Never trust client-supplied role, ownership, or "isAdmin" flags. Re-derive identity from the verified session/token server-side.
- [ ] **Check both function-level and object-level** on every protected operation. Authentication ≠ authorization.
- [ ] **Centralize the policy decision.** One module/middleware/policy engine makes the decision; handlers *call* it. Avoid copy-pasted `if` checks scattered across routes.
- [ ] **Scope every query by the owner.** Prefer `WHERE user_id = $current_user` (or RLS) over "fetch by id, then check" — the database does the filtering.
- [ ] **Use non-enumerable identifiers** (UUIDv4 / random) for externally exposed resources; do not rely on obscurity *instead of* a check, but it removes trivial enumeration.
- [ ] **Allow-list mutable fields** (no blind object binding) to kill mass assignment.
- [ ] **Log all access-control failures** and alert on spikes (enumeration signal).
- [ ] **Verify against ASVS v5.0.0** authorization requirements in review.

### Secure Code Patterns

**Object-level check — Cloudflare Worker / Hono (investing API):**

```typescript
// BAD: trusts a client-supplied id with no ownership/visibility check.
app.get('/api/picks/:id', async (c) => {
  const id = c.req.param('id');
  // service_role client bypasses RLS — this returns ANY pick to ANYONE.
  const { data } = await admin.from('picks').select('*').eq('id', id).single();
  return c.json(data);
});
```

```typescript
// GOOD: deny-by-default, scope the query by the authenticated user / public flag.
app.get('/api/picks/:id', requireUser, async (c) => {
  const id = c.req.param('id');
  const userId = c.get('userId'); // derived from a verified session, never the body

  // Use a user-scoped client (RLS enforced) OR filter explicitly.
  const { data, error } = await admin
    .from('picks')
    .select('*, scan_runs!inner(is_public, owner_id)')
    .eq('id', id)
    .or(`is_public.eq.true,owner_id.eq.${userId}`, { foreignTable: 'scan_runs' })
    .maybeSingle();

  if (error || !data) return c.json({ error: 'not found' }, 404); // 404, not 403: no existence leak
  return c.json(data);
});
```

**Function-level (vertical) check — deny-by-default route guard:**

```typescript
// GOOD: a single, reusable policy gate. Roles are looked up server-side.
type Action = 'pick:read' | 'scan:regenerate' | 'admin:*';

const POLICY: Record<string, Action[]> = {
  viewer: ['pick:read'],
  operator: ['pick:read', 'scan:regenerate'],
  admin: ['pick:read', 'scan:regenerate', 'admin:*'],
};

function can(role: string, action: Action): boolean {
  const grants = POLICY[role] ?? [];           // unknown role => [] => denied
  return grants.includes(action) || grants.includes('admin:*');
}

function requirePermission(action: Action) {
  return async (c: Context, next: Next) => {
    const role = await lookupRole(c.get('userId')); // authoritative source, not the token claim
    if (!can(role, action)) return c.json({ error: 'forbidden' }, 403);
    await next();
  };
}

app.post('/api/regenerate', requirePermission('scan:regenerate'), regenerateHandler);
```

**Object-level enforcement in the database — Supabase RLS (see 28):**

```sql
-- BAD: RLS disabled (or a permissive policy) — every row is world-readable.
alter table picks disable row level security;
-- or: create policy p on picks for select using (true);
```

```sql
-- GOOD: deny-by-default RLS. With RLS enabled and no matching policy, access is denied.
alter table user_profiles enable row level security;

create policy "owner can read own profile"
  on user_profiles for select
  using (auth.uid() = id);

create policy "owner can update own profile"
  on user_profiles for update
  using (auth.uid() = id)
  with check (auth.uid() = id);   -- WITH CHECK stops users writing rows they don't own

-- picks are visible only through a public or owned scan_run
create policy "read picks via visible scan_run"
  on picks for select
  using (
    exists (
      select 1 from scan_runs s
      where s.id = picks.scan_run_id
        and (s.is_public or s.owner_id = auth.uid())
    )
  );
```

**Mass-assignment defense (Python / Pydantic):**

```python
# BAD: binds whatever the client sends — including role / is_public.
profile = UserProfile(**request.json())  # over-posting: client sets role="admin"
db.save(profile)
```

```python
# GOOD: explicit allow-list of client-writable fields; privileged fields set server-side.
class ProfileUpdate(BaseModel):
    display_name: str
    bio: str | None = None
    model_config = ConfigDict(extra="forbid")  # reject unknown fields

data = ProfileUpdate.model_validate(request.json())
db.update_profile(user_id=current_user.id, **data.model_dump())  # id from session, not body
```

### Defense in Depth

- **Layer the checks**: edge/middleware (coarse) → application policy (function-level) → database RLS (object-level). RLS is your last line if app code forgets a filter — but never your *only* line, because the service_role key bypasses it.
- **Minimize service_role usage.** Keep the bypass key on the server only, scope its use to specific write paths, and re-validate authorization in code before every privileged write.
- **Principle of least privilege** for tokens, DB roles, and the OAuth scopes you request.
- **Separate read/write paths and tenants** so a flaw in one cannot reach all data.
- **Return 404 (not 403) for objects the caller may not even know exist** to avoid leaking existence; use 403 for clearly function-level denials.

### Detection & Monitoring

- Log every authz denial with `userId`, `action`, `resourceId`, IP. **Spikes of 403/404 from one principal = enumeration**; alert on it (see 53–56).
- Add **automated authz tests**: for each endpoint, assert that user B *cannot* read/write user A's object and that low-priv roles get 403 on privileged routes. These regressions are invisible to type checkers.
- Run authorization-aware DAST and review tools; static analysis rarely catches missing object checks, so make access-control test cases a CI gate.
- Monitor service_role / admin-key usage anomalies and unexpected cross-tenant queries.

## How to Apply

### Decision Checklist

- **Roles only?** → start with **RBAC**.
- **Decisions depend on attributes (plan tier, region, time, resource sensitivity)?** → add **ABAC**/policy (OPA/Cedar, or a policy table).
- **Sharing, hierarchy, "members of teams that own folders"?** → **ReBAC** (OpenFGA / SpiceDB / Zanzibar model).
- **Where do I enforce?** As close to the data as possible (RLS) *and* in centralized app policy. Two layers, deny-by-default in both.
- **Externally exposed ids?** Use UUIDs and always filter by owner regardless.
- **New endpoint checklist:** authenticated? function-level allowed? object owned/visible? fields allow-listed? failure logged?

### Common Mistakes

1. **Authentication mistaken for authorization** — "the user is logged in" does not mean "this object is theirs".
2. **Client-side-only checks** — hiding an admin button while the API still serves the route to anyone.
3. **Fetch-then-check, but forgetting the check** — loading by id and returning before verifying ownership (the classic IDOR).
4. **Trusting role/ownership from the JWT body, cookie, or request payload** instead of an authoritative server-side lookup.
5. **Using `USING (true)` RLS policies** or disabling RLS "temporarily" and never re-enabling.
6. **Doing privileged DB writes with service_role without re-checking authorization in code** — the bypass key removes your safety net.
7. **Allow-by-default**: adding `deny` rules to a system that otherwise grants access, instead of denying by default.
8. **Scattering ad-hoc `if (user.role === 'admin')` checks** across handlers — inconsistent, un-auditable, and one will be missed.
9. **Mass assignment** — binding request bodies straight onto models, letting clients set `role`/`is_public`.
10. **Leaking existence** via 403-vs-404 differences and verbose error messages on objects the caller may not see.

### Integration with Other Topics

- **16-nextjs-middleware-authz** — why `middleware.ts` is for session refresh/redirects, not the authz boundary; enforce in Server Actions/Route Handlers.
- **28-supabase-rls** — object-level enforcement in Postgres; deny-by-default policies and `WITH CHECK`.
- **34/35 api-auth-security** — BOLA/BFLA in API design, token validation, scopes.
- **11-security-headers-csp** and CORS — limit the cross-origin attack surface around state-changing endpoints.
- **01 STRIDE threat modeling** — Elevation of Privilege and Information Disclosure map directly to broken access control.
- **52-securing-vibecoded-checklist** — AI-generated handlers very often skip the per-object check; verify explicitly.
- **53–56 testing-monitoring-response** — authz regression tests and 403/404-spike alerting.

## Resources

### Essential Reading

- OWASP Top 10 **A01:2021** Broken Access Control — https://owasp.org/Top10/2021/
- OWASP Top 10 **2025** (A01 Broken Access Control, SSRF folded in) — https://owasp.org/Top10/2025/0x00_2025-Introduction/ *(note: the 2021 page may still link 2025 as a Release Candidate; the 2025 pages present it as released — state the edition you target).*
- OWASP **Application Security Verification Standard (ASVS) v5.0.0** — https://owasp.org/www-project-application-security-verification-standard/
- OWASP **API Security Top 10 (2023)** — API1 BOLA, API5 BFLA.
- OWASP **Authorization Cheat Sheet** and **Access Control Cheat Sheet** — https://cheatsheetseries.owasp.org/

### Online Resources

- Google **Zanzibar** paper (ReBAC reference design) and **OpenFGA** docs — https://openfga.dev/
- **Open Policy Agent (OPA)** / Rego and AWS **Cedar** — externalized policy engines for ABAC/ReBAC.
- Supabase **Row Level Security** docs — https://supabase.com/docs/guides/database/postgres/row-level-security
- CWE entries: **CWE-862**, **CWE-863**, **CWE-639**, **CWE-285**, **CWE-269** — https://cwe.mitre.org/

### Practice Exercises

1. **IDOR hunt**: in the investing API, attempt to read another user's `picks`/`scan_runs` by changing the id with a low-priv session. Confirm both the app filter *and* RLS would block it; fix any that don't.
2. **BFLA test**: call `POST /api/regenerate` with a viewer-level principal and assert a 403 from the centralized policy gate.
3. **RLS deny-by-default audit**: list every table, confirm RLS is enabled, and grep policies for `using (true)`; convert each to an owner/visibility predicate with `WITH CHECK`.
4. **Mass-assignment fuzz**: POST extra fields (`role`, `is_public`, `owner_id`) to update endpoints and verify they are ignored, not bound.
5. Build a minimal **OpenFGA** model for "users → members of teams → editors of folders" and write tests for horizontal escalation.
