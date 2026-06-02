# Next.js Threat Model (App Router & RSC)

> **Category**: nextjs-security · **Stack**: Next.js · **OWASP/CWE**: A01:2021 Broken Access Control, A05:2021 Security Misconfiguration, CWE-200 (Exposure of Sensitive Information), CWE-668 (Exposure to Wrong Sphere), CWE-285 (Improper Authorization) · **Severity**: High · **Investing-relevance**: Decides where your Supabase service_role and bearer secrets are allowed to live so a Server Component never ships them to the browser bundle on Cloudflare Pages.

## Profile

### What It Is
The App Router (Next.js 13.4+) splits your code across **three** execution environments that share one file tree and look identical in source: **React Server Components (RSC)** that run only on the server/edge, **Client Components** (`'use client'`) that run in the browser *and* are pre-rendered on the server, and **Server Actions / Route Handlers** that run only on the server but are invoked from the client. Threat modeling Next.js is mostly about getting one question right for every line of code:

> **Where does this run, and what is allowed to cross the client/server boundary?**

Key parts of the model:
- **Server Components** can read secrets, hit the database, and use Node/edge APIs. Their *rendered output* (serialized props passed to Client Components) is sent to the browser — anything you put in a prop crosses the boundary.
- **Client Components** are fully shipped to the browser as JavaScript. Any value, import, or string literal reachable from a `'use client'` module is public.
- **The serialization boundary** is the dangerous seam: a Server Component can fetch a full user record and accidentally pass the whole object (including a password hash or an API token) as a prop into a Client Component.
- **`NEXT_PUBLIC_*` env vars are inlined into the client bundle at build time.** They are not "runtime config" — they are literally substituted into the JS that ships to browsers.
- **`server-only`** (and `client-only`) are guard packages that make a module *throw at build time* if it is imported into the wrong environment — a poison pill that turns a boundary mistake into a build failure.
- **`experimental_taintObjectReference` / `experimental_taintUniqueValue`** (from `react`, enabled via `experimental.taint: true`) let you mark a value so React throws if it is ever passed across the RSC→Client boundary.

### Why It Matters (impact / blast radius)
The blast radius of a boundary mistake is **silent, total, and shipped to every visitor**. There is no error, no 500, no log line — the secret is simply in `main-app-*.js` and discoverable with View Source. Concretely:

- **Secret in the client bundle.** A `service_role` key, `FULLSCAN_SECRET`, or any non-`NEXT_PUBLIC` token referenced from a Client Component is inlined into the browser bundle. For investing, a leaked Supabase `service_role` key means **full read/write of every user's `picks`, `scan_runs`, and `user_profiles`, bypassing all RLS**.
- **Over-fetched props.** A Server Component that fetches a row and passes it whole to a `'use client'` table leaks every column — even ones the UI never renders — into the RSC payload visible in the Network tab.
- **Authorization in the wrong place.** Middleware-only authz (see CVE-2025-29927 below) and "the client won't request it" assumptions both collapse because RSC payloads, Server Actions, and Route Handlers are all directly reachable by an attacker with `curl`.
- **Misconfigured `allowedOrigins`** on Server Actions opens CSRF-style cross-origin invocation of mutating actions.

For the investing stack on **Cloudflare Pages (edge runtime, Next.js 15 / React 19)** the edge twist matters: there is no Node `process` lifecycle to lean on, secrets are bound at the platform layer, and the same `NEXT_PUBLIC` inlining rules apply — `NEXT_PUBLIC_SUPABASE_ANON_KEY` and `NEXT_PUBLIC_API_URL` are *intended* to be public, but the build will just as happily inline a secret you mislabel.

### Where It Appears (affected stacks/components)
| Surface | What runs there | Primary risk |
|---------|-----------------|--------------|
| Server Components (`app/**/page.tsx` w/o `'use client'`) | Server/edge only; secrets OK | Over-fetched props crossing to Client Components |
| Client Components (`'use client'`) | Browser + server prerender | Any secret/import reachable here is public |
| Server Actions (`'use server'`) | Server only, POST-invoked | Missing authz; CSRF via origin misconfig |
| Route Handlers (`app/api/**/route.ts`) | Server only | Treated as trusted but directly callable |
| `web/middleware.ts` | Edge, every request | Authz bypass (CVE-2025-29927); SSRF on `next()` |
| `next.config.*` | Build/server | `env`, `serverActions.allowedOrigins`, `experimental.taint` |
| `.env*` / `NEXT_PUBLIC_*` | Build-time inlining | Mislabeled secret shipped to browser |

### Key References (OWASP/CWE/CVE IDs)
- **OWASP Top 10:2021** — A01 Broken Access Control, A03 Injection, A05 Security Misconfiguration, A10 SSRF.
- **OWASP Top 10:2025 (Release Candidate, Nov 2025 — not yet final)** — A01 Broken Access Control (now absorbs SSRF), A02 Security Misconfiguration, A03 Software Supply Chain Failures.
- **CWE-200** Exposure of Sensitive Information; **CWE-668** Exposure of Resource to Wrong Sphere; **CWE-285** Improper Authorization; **CWE-918** SSRF.
- **CVE-2025-29927** — middleware authorization bypass (CVSS 9.1, CWE-285).
- **CVE-2024-34351** — Server Actions SSRF via `Host` header (CVSS 7.5, CWE-918).
- Next.js: *"How to Think About Security in Next.js"* — https://nextjs.org/blog/security-nextjs-server-components-actions

## Attack Surface & Techniques

### Attack Vectors
1. **Secret inlining via the bundle.** Reference any non-`NEXT_PUBLIC` secret from code reachable by a Client Component (directly, or via a shared `lib/` module imported on both sides) and the bundler ships it. Attacker just reads the JS.
2. **Prop over-exposure across the RSC boundary.** A Server Component fetches `select('*')` and passes the object to a Client Component. The full object lands in the serialized RSC payload (visible in DevTools → Network → the `?_rsc=` / flight response), regardless of what the component renders.
3. **Direct invocation of "internal" endpoints.** Server Actions are POST endpoints with stable IDs; Route Handlers are public URLs. "Only our UI calls this" is false — anyone with `curl` can. Missing authz inside the action/handler = broken access control.
4. **Middleware-as-sole-authz.** Treating `middleware.ts` as the gate while CVE-2025-29927 (or simply a route the matcher misses) lets requests through. Authz belongs in the **Data Access Layer**, re-checked at the point of data access.
5. **Cross-origin Server Action invocation.** If `serverActions.allowedOrigins` is too broad (or a reverse proxy rewrites `Host`/`X-Forwarded-Host`), an attacker page can trigger mutating actions.
6. **Environment confusion at the edge.** On Cloudflare Pages, assuming a binding is "server-side runtime config" when it was actually read from a Client Component — the value still inlines.

### Real-World Examples / CVEs
**CVE-2025-29927 — Middleware authorization bypass (CVSS 9.1, CWE-285).** A spoofed internal `x-middleware-subrequest` header makes Next.js *skip middleware entirely*, so any auth/redirect logic in `middleware.ts` is bypassed. No fix exists for `<11.1.4`; fixed in **12.3.5 / 13.5.9 / 14.2.25 / 15.2.3**. Risk is highest for self-hosted `next start` and `output: 'standalone'`; Vercel and Netlify mitigated it at the edge. **Mitigation:** upgrade, strip `x-middleware-subrequest` at the proxy/WAF, and never use middleware as the sole authorization mechanism — enforce in the DAL.

**CVE-2024-34351 — Server Actions SSRF via `Host` header (CVSS 7.5, CWE-918).** On self-hosted deployments, a relative redirect inside a Server Action trusted the attacker-controlled `Host` header, enabling server-side request forgery. Fixed in **14.1.1**.

**CVE-2025-57822 — Middleware SSRF (fixed 14.2.32 / 15.4.7).** When `next()` is called without passing the request, user-supplied headers are forwarded, enabling SSRF. Pass the request explicitly: `NextResponse.next({ request })`.

**CVE-2024-46982 — Pages-Router SSR cache poisoning → stored XSS (CVSS 7.5).** Affected `13.5.1–14.2.9`; fixed **13.5.7 / 14.2.10**. App Router and Vercel-hosted apps were unaffected — but a relevant reminder that the *router model* changes your exposure.

> **Note on memory vs. facts:** the exact CVSS *vector strings* for several of these advisories could not be independently re-derived here; scores are quoted from the GitHub/NVD advisories. Always confirm affected/fixed ranges against the advisory before acting.

### Threat Model (who, what, severity)
| Actor | Capability | Target | Example threat | Severity |
|-------|-----------|--------|----------------|----------|
| Anonymous internet user | View Source / DevTools | Client bundle | Read a mislabeled secret inlined into JS | Critical |
| Anonymous internet user | Spoof `x-middleware-subrequest` | Protected routes | Skip middleware authz (CVE-2025-29927) | Critical |
| Authenticated user | `curl` a Server Action / Route Handler | Other users' data | Invoke action lacking its own authz check | High |
| Authenticated user | Inspect RSC flight payload | Over-fetched props | Read columns the UI never renders | High |
| Malicious web page | Auto-submit cross-origin POST | Server Actions | Trigger mutating action (broad `allowedOrigins`) | High |
| Operator / dev | Refactor shared `lib/` module | Boundary integrity | Pull a server secret into a client import path | High |
| Self-hosted deploy | Attacker-controlled `Host` header | Server Action redirect | SSRF (CVE-2024-34351) | High |

## Mitigations

### Primary Defenses
- [ ] **Default to Server Components**; add `'use client'` only at the leaf that genuinely needs interactivity. Push the boundary as far down the tree as possible.
- [ ] **Wrap every secret-bearing module in `import 'server-only'`** so a wrong-side import fails the build, not production.
- [ ] **Never reference a non-`NEXT_PUBLIC` secret from any code path reachable by a Client Component.** Audit shared `lib/` modules — they get bundled wherever imported.
- [ ] **Select only the fields you need** in Server Components and pass narrow, purpose-built DTOs as props — never raw DB rows.
- [ ] **Enforce authorization in the Data Access Layer**, re-checked at every read/write, not only in middleware (CVE-2025-29927).
- [ ] **Pin a fixed Next.js version** at or above the CVE-2025-29927 fix (15.2.3 / 14.2.25 / 13.5.9 / 12.3.5) and keep it patched.
- [ ] **Set `serverActions.allowedOrigins`** explicitly; default is same-origin only — keep it that way unless a known proxy domain requires otherwise.
- [ ] **Strip `x-middleware-subrequest`** at the CDN/WAF/proxy for self-hosted deployments.
- [ ] **Enable `experimental.taint`** and taint your highest-value objects (session, service-role client, raw user rows) as a defensive backstop.

### Secure Code Patterns
The single most common boundary bug — passing a whole fetched object across the RSC seam:

```tsx
// BAD: Server Component over-fetches and passes the raw row to a
// Client Component. Every column (including secrets/internal flags)
// is serialized into the RSC payload and visible in the Network tab.
import { createServiceClient } from '@/lib/supabase' // service_role!

export default async function ProfilePage({ params }: { params: { id: string } }) {
  const supabase = createServiceClient()
  const { data: user } = await supabase
    .from('user_profiles')
    .select('*')                       // BAD: pulls every column
    .eq('id', params.id)
    .single()
  return <ProfileCard user={user} />   // BAD: whole object crosses to client
}
```

```tsx
// GOOD: fetch with least privilege, project only what the UI needs,
// and hand the Client Component a narrow, intentional DTO.
import 'server-only'                   // GOOD: build fails if pulled client-side
import { createUserClient } from '@/lib/supabase' // anon/RLS-scoped client

export default async function ProfilePage({ params }: { params: { id: string } }) {
  const supabase = createUserClient()  // RLS enforced, no service_role
  const { data } = await supabase
    .from('user_profiles')
    .select('display_name, avatar_url') // GOOD: only public-facing fields
    .eq('id', params.id)
    .single()

  if (!data) return notFound()
  // GOOD: explicit, minimal DTO — nothing extra can leak.
  return <ProfileCard displayName={data.display_name} avatarUrl={data.avatar_url} />
}
```

Keep secrets out of the client bundle with `server-only` and correct env naming:

```ts
// BAD: lib/api.ts imported by BOTH server and client components.
// The non-public token gets inlined into the browser bundle.
export const FULLSCAN_SECRET = process.env.FULLSCAN_SECRET // BAD: not server-only
export async function regenerate() {
  return fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/regenerate`, {
    headers: { Authorization: `Bearer ${FULLSCAN_SECRET}` }, // BAD: ships to browser
  })
}
```

```ts
// GOOD: secret-bearing code is server-only; the secret is read on the
// server and never named in client-reachable modules.
import 'server-only' // GOOD: poison pill — throws if imported client-side

export async function regenerate() {
  const secret = process.env.FULLSCAN_SECRET // server env, NOT NEXT_PUBLIC
  if (!secret) throw new Error('FULLSCAN_SECRET not configured')
  return fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/regenerate`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${secret}` },
  })
}
```

Authorization must live with the data access, not only in middleware:

```ts
// BAD: middleware is the ONLY gate. CVE-2025-29927 (or a missed matcher
// path) lets the request through, and the action trusts it blindly.
'use server'
export async function deleteScanRun(id: string) {
  await db.from('scan_runs').delete().eq('id', id) // BAD: no authz here
}
```

```ts
// GOOD: re-verify identity AND ownership at the point of access.
'use server'
import 'server-only'
import { getSessionUser } from '@/lib/auth'

export async function deleteScanRun(id: string) {
  const user = await getSessionUser()            // GOOD: authenticate
  if (!user) throw new Error('unauthorized')
  const { data } = await db.from('scan_runs')
    .select('user_id').eq('id', id).single()
  if (data?.user_id !== user.id) throw new Error('forbidden') // GOOD: authorize
  await db.from('scan_runs').delete().eq('id', id)
}
```

Backstop with the Taint API for crown-jewel objects:

```ts
// GOOD: defensive taint — React throws if this ever crosses to a
// Client Component. Not a sole safeguard; pair with the patterns above.
import { experimental_taintObjectReference as taintObject } from 'react'
import 'server-only'

export async function getUserSecrets(id: string) {
  const row = await db.from('user_profiles').select('*').eq('id', id).single()
  taintObject('Do not pass full user_profiles row to the client', row.data)
  return row.data
}
```

### Defense in Depth
- **Build-time guard:** `server-only` on every secret/DB module turns boundary mistakes into failed CI builds.
- **Type-time guard:** narrow DTO types so the prop signature *cannot* accept a raw row.
- **Runtime guard:** `experimental.taint` for the few objects whose leakage would be catastrophic (session, service-role client).
- **Database guard:** RLS so that even a leaked anon key or an over-broad query can't read another user's rows (see `28-supabase-rls`). The `service_role` client bypasses RLS — keep it in `server-only` modules and out of any client-reachable path.
- **Edge/CDN guard:** strip `x-middleware-subrequest`, enforce CSP and security headers (`11-security-headers-csp`), and keep `allowedOrigins` tight.
- **Process guard:** pin and patch Next.js; track its advisories.

### Detection & Monitoring
- **Grep the built bundle** for known secret prefixes (`sb_secret`, service-role JWT shape, your `FULLSCAN_`/`GEOMONITOR_` token formats) in CI: fail the build if found.
- **Diff `NEXT_PUBLIC_*` usage** on every PR — adding a new public env var is a security-relevant change.
- **Inspect RSC flight payloads** in review for new routes: open the Network tab, find the `?_rsc=` response, confirm no unexpected fields.
- **Alert on 401/403 spikes** against Server Actions / Route Handlers (direct-invocation probing).
- **Track Next.js GHSA advisories** (Dependabot / `npm audit` / Socket) so middleware/SSRF CVEs surface fast.
- **Log Server Action / Route Handler authz failures** with the acting user id for non-repudiation.

## How to Apply

### Decision Checklist
- [ ] Does this component need browser interactivity? If not, **keep it a Server Component** (no `'use client'`).
- [ ] Does this module touch a secret or the DB? Add **`import 'server-only'`**.
- [ ] Is this value going to a Client Component as a prop? **Project it down to exactly the fields rendered.**
- [ ] Is this env var truly meant for the browser? Only then prefix it **`NEXT_PUBLIC_`** — otherwise it must never appear in client-reachable code.
- [ ] Does this Server Action / Route Handler **authenticate and authorize internally**, independent of middleware?
- [ ] Is `serverActions.allowedOrigins` **explicit and minimal**?
- [ ] Is Next.js **pinned at or above the CVE-2025-29927 fix** and patched?
- [ ] For the self-hosted/edge case, is `x-middleware-subrequest` **stripped upstream**?

### Common Mistakes
1. **Assuming RSC props are private.** They are serialized and sent to the browser — anything in a prop crossing to a Client Component is readable in the Network tab.
2. **`select('*')` then passing the row to a Client Component.** Leaks every column, not just what renders.
3. **Putting a secret in `NEXT_PUBLIC_*`** "because the build couldn't find it otherwise" — that means it was referenced client-side; fix the reference, don't make it public.
4. **Treating middleware as the authorization layer.** CVE-2025-29927 and matcher gaps make it bypassable; authorize in the DAL.
5. **A shared `lib/` module that imports a secret**, then imported (even transitively) by a Client Component — the secret gets bundled. `server-only` would have caught it.
6. **Forgetting Server Actions and Route Handlers are public endpoints.** "Our UI is the only caller" is never an access-control guarantee.
7. **Leaving `allowedOrigins` wide** (or letting a proxy rewrite `Host`/`X-Forwarded-Host`), enabling cross-origin action invocation.
8. **Relying on the Taint API as the only safeguard** — it's a defensive backstop, explicitly "not a sole safeguard" per the React/Next.js docs.

### Integration with Other Topics
- `16-nextjs-middleware-authz` — the CVE-2025-29927 deep dive and why authz belongs in the DAL.
- `17-nextjs-server-actions` *(next file)* — CSRF/origin defense and validation for `'use server'` endpoints.
- `11-security-headers-csp` — CSP and edge headers that harden the browser↔edge boundary.
- `28-supabase-rls` — the database boundary that contains the blast radius if a key or query leaks.
- `34-api-authentication` — bearer/session patterns reused by Route Handlers calling the Workers API.
- `39-secrets-management` — where `service_role`, `FULLSCAN_SECRET`, and friends should actually live.
- `43-cloud-edge-security` — Cloudflare Pages/Workers edge specifics for env binding and `Host`-header trust.
- `52-securing-vibecoded-checklist` — a pre-ship sweep that includes "grep the bundle for secrets."

## Resources

### Essential Reading
- Next.js — *"How to Think About Security in Next.js"* (Server Components & Server Actions): https://nextjs.org/blog/security-nextjs-server-components-actions
- Next.js docs — Server and Client Components / "When to use" boundary guidance.
- Next.js docs — `serverActions.allowedOrigins`: https://nextjs.org/docs/app/api-reference/config/next-config-js/serverActions
- Next.js docs — Taint configuration: https://nextjs.org/docs/app/api-reference/config/next-config-js/taint
- React docs — `experimental_taintObjectReference` / `experimental_taintUniqueValue`.

### Online Resources
- CVE-2025-29927 (NVD): https://nvd.nist.gov/vuln/detail/CVE-2025-29927
- CVE-2024-34351 advisory: https://github.com/advisories/GHSA-fr5h-rqp8-mj6g
- CVE-2024-46982 advisory: https://github.com/advisories/GHSA-gp8f-8m3g-qvj9
- OWASP Top 10:2025 (RC): https://owasp.org/Top10/2025/
- `server-only` package on npm (and `client-only`).

### Practice Exercises
1. **Find the leak:** in a sample app, reference a non-`NEXT_PUBLIC` secret from a Client Component, build it, then grep `.next/static/**/*.js` for the value. Add `server-only` and confirm the build now fails.
2. **Read the boundary:** open the Network tab on an App Router page, locate the `?_rsc=` flight response, and identify which props crossed from a Server Component to a Client Component.
3. **Lock down an action:** take a Server Action with no internal authz, then add authentication + ownership checks, and write a `curl` that proves direct invocation is now rejected.
4. **Taint a crown jewel:** wrap the Supabase service-role client in a `server-only` module, taint it with `experimental_taintObjectReference`, and watch React throw when you try to pass it to a Client Component.
5. **Patch posture:** check your project's Next.js version against the CVE-2025-29927 fixed ranges; if behind, write the upgrade PR and add a WAF rule stripping `x-middleware-subrequest`.
6. **Origin audit:** set `serverActions.allowedOrigins` explicitly, then attempt a cross-origin POST to an action and confirm it is rejected.
