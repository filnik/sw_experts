# Next.js Data Exposure & RSC Serialization

> **Category**: nextjs-security · **Stack**: Next.js · **OWASP/CWE**: OWASP A01:2021 Broken Access Control, A04:2021 Insecure Design · CWE-200 (Exposure of Sensitive Information), CWE-359 (PII Exposure) · **Severity**: High · **Investing-relevance**: A Server Component that passes whole Supabase rows to a Client Component can leak private `picks`, `user_profiles`, or service-role-fetched data into the client bundle/HTML.

## Profile

### What It Is

React Server Components (RSC) run on the server and can read secrets, hit the database with the service-role key, and touch the filesystem. They then render and pass props to Client Components. The critical detail: **anything a Server Component passes as a prop to a Client Component is serialized and shipped to the browser** — embedded in the RSC payload (the streamed `self.__next_f` flight data) and visible in DevTools, view-source, and network responses.

Data exposure here is not a "bug" in one function; it is a *design* failure. You fetch a rich object on the server (a full user row, an API response, a config object) and hand the whole thing to a presentational client component that only needed two fields. The other fields — `password_hash`, `stripe_customer_id`, `email`, internal flags, the service-role token you accidentally stuffed into an object — ride along to the client.

This topic covers four defenses Next.js/React give you:
- **The Data Access Layer (DAL)** — centralizing data fetching + authorization so you never scatter raw queries.
- **`server-only`** — a package that makes a module throw at build time if it is ever imported into client code.
- **DTO shaping** — explicitly mapping DB records to plain, minimal objects before they cross the server→client boundary.
- **The React Taint API** (`experimental_taintObjectReference`, `experimental_taintUniqueValue`) — a defensive net that crashes the render if a tainted object/value reaches a client boundary.

### Why It Matters (impact / blast radius)

- **PII / secret leakage to every visitor.** Leaked data is in the HTML and RSC payload of the page — no exploit needed; "view source" is enough. Search engines and CDN caches may persist it.
- **Privilege bypass.** In the App Router with the service-role key (which bypasses Supabase RLS), the server can read *any* row. If you over-fetch and over-serialize, you defeat RLS entirely by shipping rows the user should never see.
- **Token compromise.** A serialized object containing an access token, API key, or session secret is a full account/system takeover.
- **Compliance exposure.** Leaking emails, names, or financial holdings (e.g. a user's portfolio) is a GDPR/CCPA reportable incident.
- **Silent.** Unlike a 500 error, over-serialization works perfectly — the UI looks fine while the secret sits in the payload. It is found in pentests, not QA.

### Where It Appears (affected stacks/components)

- **App Router Server Components** passing props to `'use client'` components.
- **Server Actions** returning rich objects to the client (return values are serialized too).
- **`loader`/`fetch` results** spread directly into JSX props.
- **ORM/Supabase query results** (`select('*')`) passed downstream without shaping.
- **`generateMetadata`, layouts, templates** that embed fetched data.
- **`NEXT_PUBLIC_*` env vars** — a different mechanism but the same class of leak: they are **inlined into the client bundle** at build time. Never put a secret behind a `NEXT_PUBLIC_` prefix.
- **Investing repo:** `web/` Server Components fetching `picks`/`scan_runs`/`user_profiles` from Supabase, especially anything using the service-role key server-side.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10:2021** — A01 Broken Access Control, A04 Insecure Design, A05 Security Misconfiguration.
- **OWASP Top 10:2025 (RC1, Nov 2025 — not yet final)** — A01 Broken Access Control, A02 Security Misconfiguration.
- **CWE-200** Exposure of Sensitive Information to an Unauthorized Actor; **CWE-359** Exposure of Private Personal Information; **CWE-212** Improper Removal of Sensitive Information Before Storage or Transfer.
- Next.js guidance: *Security in Next.js Server Components and Server Actions* — https://nextjs.org/blog/security-nextjs-server-components-actions

## Attack Surface & Techniques

### Attack Vectors

1. **Whole-record serialization.** `select('*')` → spread into a client component. Every column ships, including ones you forgot existed.
2. **`NEXT_PUBLIC_` secret inlining.** A secret prefixed `NEXT_PUBLIC_` is baked into JS the browser downloads. Trivially extracted.
3. **Server Action return leakage.** An action does an authorized write but returns the full updated row (with other users' data or internal columns) to the caller.
4. **Object-graph leakage.** You pass a "safe" object that holds a reference to an unsafe one (e.g. `user.account.secretKey`); the serializer walks the whole graph.
5. **Error/exception leakage.** Throwing an `Error` whose message or `cause` contains a secret; in production Next.js redacts messages, but custom error objects passed as props are serialized verbatim.
6. **Cache/HTML persistence.** Leaked data is captured by full-route caching, CDN edge caching (Cloudflare Pages), or `<script>`-embedded flight data and served to other users.

### Real-World Examples / CVEs

The data-exposure class rarely gets a CVE because it is application-specific misconfiguration, not a framework bug — but the framework history is full of adjacent leaks and access-control failures you must defend against in the same layer:

- **CVE-2025-29927** (CVSS 9.1, **CWE-285**) — Authorization bypass: a spoofed internal `x-middleware-subrequest` header makes Next.js skip middleware entirely. Self-hosted `next start` / `output: standalone` most at risk; Vercel/Netlify mitigated at the edge. Affected: `<11.1.4` no fix; **fixed in 12.3.5 / 13.5.9 / 14.2.25 / 15.2.3**. *Lesson: never rely on middleware as your only authorization gate — do real authz in the DAL, right next to the data.*
- **CVE-2024-46982** (CVSS 7.5, CWE-639/CWE-525) — Pages Router SSR cache poisoning → stored XSS, which can also surface cached data to the wrong user. Affected `13.5.1–14.2.9`; **fixed 13.5.7 / 14.2.10**. App Router and Vercel-hosted unaffected.
- **CVE-2025-48068** (local dev only) — Dev-server source-code exposure via missing origin/WebSocket validation. Affected `13.0–<14.2.30`, `15.0–<15.2.2`; **fixed 14.2.30 / 15.2.2**.

The defining real-world pattern remains: an engineer writes `const user = await db.user.find(id); return <Profile user={user} />` where `<Profile>` is a client component — and `user.hashedPassword` ends up in the page payload.

### Threat Model (who, what, severity)

| Actor | Capability | Goal | Severity |
|---|---|---|---|
| Anonymous visitor | View source / DevTools / network tab | Harvest PII, secrets, other users' rows from the page payload | High |
| Authenticated user | Inspect own page's RSC payload | Read columns/rows they are not authorized for (RLS bypass via over-fetch) | High |
| Automated scraper / SEO crawler | Index cached HTML | Mass-collect leaked PII at scale | High |
| Supply-chain attacker | Read public client bundle | Extract an inlined `NEXT_PUBLIC_` secret / token | Critical |

## Mitigations

### Primary Defenses

- [ ] **Never pass whole DB records across the server→client boundary.** Map to a DTO with an explicit allow-list of fields.
- [ ] **Build a Data Access Layer (DAL).** All data access + authorization lives in one tagged module; components never query the DB directly.
- [ ] **Mark sensitive modules `import 'server-only'`** so they fail the build if pulled into client code.
- [ ] **Audit every `'use client'` component's props** — assume each prop is public.
- [ ] **Never prefix a secret with `NEXT_PUBLIC_`.** Keep secrets server-only (no prefix); inlined client envs are public.
- [ ] **Select explicit columns** (`select('id, title')`), never `select('*')` on tables with sensitive columns.
- [ ] **Shape Server Action return values** — return only what the client needs, not the full row.
- [ ] **Enable the React Taint API** (`experimental.taint: true`) and taint user objects + secret values as a backstop.
- [ ] **Do authorization at the data layer**, not only in middleware (see CVE-2025-29927).

### Secure Code Patterns

**1. Never pass whole records — shape a DTO**

```typescript
// BAD: whole Supabase row crosses into a Client Component.
// Every column (email, internal flags, anything added later) ships to the browser.
// app/profile/page.tsx (Server Component)
import { createClient } from '@/lib/supabase/server'
import ProfileCard from './ProfileCard' // 'use client'

export default async function Page() {
  const supabase = createClient()
  const { data: user } = await supabase.from('user_profiles').select('*').single()
  return <ProfileCard user={user} /> // <-- entire row serialized to client
}
```

```typescript
// GOOD: map to an explicit, minimal DTO before crossing the boundary.
import { createClient } from '@/lib/supabase/server'
import ProfileCard from './ProfileCard'

type ProfileDTO = { id: string; displayName: string; avatarUrl: string | null }

export default async function Page() {
  const supabase = createClient()
  const { data } = await supabase
    .from('user_profiles')
    .select('id, display_name, avatar_url') // explicit columns
    .single()

  const dto: ProfileDTO = {
    id: data!.id,
    displayName: data!.display_name,
    avatarUrl: data!.avatar_url,
  }
  return <ProfileCard user={dto} /> // only safe fields cross the boundary
}
```

**2. The Data Access Layer (DAL) + `server-only`**

```typescript
// GOOD: lib/dal.ts — single place for fetching + authorization + DTO shaping.
import 'server-only' // throws at build time if imported into client code
import { cache } from 'react'
import { createClient } from '@/lib/supabase/server'

export const getCurrentUser = cache(async () => {
  const supabase = createClient()
  const { data: { user }, error } = await supabase.auth.getUser()
  if (error || !user) return null
  return user
})

// Authorization is enforced HERE, beside the data — not only in middleware.
export async function getMyPicks() {
  const user = await getCurrentUser()
  if (!user) throw new Error('Unauthorized')

  const supabase = createClient()
  const { data } = await supabase
    .from('picks')
    .select('id, ticker, thesis, created_at') // never select('*')
    .eq('owner_id', user.id)

  // Return a DTO array — caller cannot accidentally leak extra columns.
  return (data ?? []).map((p) => ({
    id: p.id,
    ticker: p.ticker,
    thesis: p.thesis,
    createdAt: p.created_at,
  }))
}
```

**3. React Taint API as a backstop**

```typescript
// GOOD: next.config.ts — enable taint checking.
import type { NextConfig } from 'next'
const config: NextConfig = { experimental: { taint: true } }
export default config
```

```typescript
// GOOD: lib/dal.ts — taint the raw object and any secret value.
import 'server-only'
import {
  experimental_taintObjectReference as taintObjectReference,
  experimental_taintUniqueValue as taintUniqueValue,
} from 'react'

export async function getUserRecord(id: string) {
  const user = await db.users.findById(id)

  // If this whole object is ever passed to a Client Component, the render crashes.
  taintObjectReference(
    'Do not pass the full user record to the client. Map to a DTO.',
    user,
  )
  // Taint a specific secret value wherever it travels.
  taintUniqueValue(
    'Do not expose the session token to the client.',
    user, // lifetime: GC'd with this object
    user.sessionToken,
  )
  return user
}
```

> Taint is **defensive only**. It is a runtime tripwire, not a substitute for shaping DTOs and authorizing in the DAL. `taintUniqueValue` cannot protect a value derived from the secret (e.g. a substring), and it does not cover all primitives — treat it as a second line, not the wall.

**4. Environment variables**

```typescript
// BAD: a secret is inlined into the client bundle and downloadable by anyone.
const adminKey = process.env.NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY // NEVER
```

```typescript
// GOOD: secrets have NO NEXT_PUBLIC_ prefix and are read only in server code.
// (Reading this in a Client Component yields undefined — by design.)
const serviceKey = process.env.SUPABASE_SERVICE_ROLE_KEY // server-only

// Only genuinely-public values get the prefix:
const url = process.env.NEXT_PUBLIC_SUPABASE_URL
const anon = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY // anon key is public BY DESIGN (RLS guards it)
```

### Defense in Depth

- **RLS as the floor, not the ceiling.** Supabase Row Level Security must enforce per-user access even if a query over-fetches (see `28-supabase-rls`). The service-role key bypasses RLS — restrict it to the backend Worker, not the Next.js client/edge layer.
- **Serialize-safe types only.** Class instances, functions, `Date` edge cases, and circular graphs can leak or break. Prefer plain objects shaped by your DTO mapper.
- **CSP + headers.** A strong Content-Security-Policy limits exfiltration if something else goes wrong (see `11-security-headers-csp`).
- **Edge cache hygiene.** On Cloudflare Pages, never cache pages that embed per-user data; set `Cache-Control: private, no-store` for authenticated routes (see `43-cloud-edge-security`).
- **Strip `x-middleware-subrequest` at the proxy/WAF** and keep Next.js patched (CVE-2025-29927) so authz can't be skipped.

### Detection & Monitoring

- **Grep for spreads across the boundary.** Lint for `<Client {...row}/>` patterns and `select('*')`.
- **Snapshot the RSC payload in tests.** Render a page, fetch the HTML, assert that known-sensitive strings (`password`, `service_role`, test emails) do **not** appear.
- **CI secret-pattern scan** of the built client bundle (`.next/static`) for high-entropy strings and known key prefixes (`sb_secret`, `sk_live_`, JWTs).
- **Custom ESLint rule** banning `process.env.NEXT_PUBLIC_*` names that match a secret allow-list (e.g. anything containing `SECRET`, `SERVICE_ROLE`, `TOKEN`, `KEY` other than `ANON_KEY`).
- **Type-level guardrails.** Make DAL functions return branded DTO types so a raw row type is a compile error at a client boundary.

## How to Apply

### Decision Checklist

- Does this data cross from a Server Component/Action into a `'use client'` component or a return value? → **Shape a DTO; assume it's public.**
- Could this module ever be imported by client code? → **Add `import 'server-only'`.**
- Am I selecting `*` from a table with any sensitive column? → **Switch to explicit columns.**
- Is this env var a secret? → **No `NEXT_PUBLIC_` prefix. Read it only server-side.**
- Am I relying on middleware alone for access control? → **No. Authorize in the DAL too.**
- Is the route authenticated/personalized? → **Disable caching; do not let the CDN store the payload.**
- Have I enabled `experimental.taint` and tainted my raw user/secret objects? → **Do it as a backstop.**

### Common Mistakes

1. **`select('*')` then spreading into a client component** — the #1 cause; every present and future column leaks.
2. **Passing the raw `auth.getUser()` / session object to the client** — it can contain tokens and provider metadata.
3. **Prefixing a secret with `NEXT_PUBLIC_`** because "it wasn't working" client-side — that makes it public forever in shipped bundles.
4. **Returning the full updated row from a Server Action** instead of a minimal confirmation/DTO.
5. **Treating `server-only` as optional** — without it, a refactor silently pulls a DB module into the client graph.
6. **Assuming taint = safe** — it is a tripwire, not access control; it doesn't cover derived values or every primitive.
7. **Authorizing only in middleware** — bypassable (CVE-2025-29927) and absent for non-routed data access; authorize where the data is read.
8. **Embedding per-user data in a cacheable/edge-cached page** — one user's payload served to others.

### Integration with Other Topics

- **16-nextjs-middleware-authz** — why authz must live in the DAL, not just middleware (CVE-2025-29927).
- **17-nextjs-server-actions-csrf** — Server Action input/output safety; origin checks.
- **11-security-headers-csp** — CSP as an exfiltration backstop for leaked-data scenarios.
- **28-supabase-rls** — RLS as the enforcement floor; service-role key handling.
- **39-secrets-management** — env var hygiene, `NEXT_PUBLIC_` rules, key rotation.
- **43-cloud-edge-security** — Cloudflare Pages cache rules for authenticated routes.
- **52-securing-vibecoded-checklist** — quick audit list for AI-generated Server/Client component boundaries.

## Resources

### Essential Reading

- Next.js — *Security in Next.js (Server Components & Server Actions)*: https://nextjs.org/blog/security-nextjs-server-components-actions
- Next.js — *Taint config reference*: https://nextjs.org/docs/app/api-reference/config/next-config-js/taint
- Next.js — *Authentication / Data Access Layer guide*: https://nextjs.org/docs/app/guides/authentication
- React — *Taint APIs* (`experimental_taintObjectReference`, `experimental_taintUniqueValue`): https://react.dev/reference/react/experimental_taintObjectReference

### Online Resources

- OWASP Top 10:2021 — A01 Broken Access Control: https://owasp.org/Top10/A01_2021-Broken_Access_Control/
- OWASP Top 10:2025 (RC) overview: https://owasp.org/Top10/2025/
- CWE-200 Exposure of Sensitive Information: https://cwe.mitre.org/data/definitions/200.html
- CVE-2025-29927 (middleware authz bypass): https://nvd.nist.gov/vuln/detail/CVE-2025-29927

### Practice Exercises

1. **Find the leak.** Take a page that does `select('*')` and `<Card {...row}/>`. Render it, open the network tab, and locate a sensitive column in the RSC flight payload. Then refactor to a DTO and confirm it's gone.
2. **Build a DAL.** Move all Supabase queries for `picks` into `lib/dal.ts`, add `import 'server-only'`, enforce `owner_id === user.id`, and return branded DTOs. Make the raw row type un-assignable at a client boundary.
3. **Trip the taint wire.** Enable `experimental.taint`, taint a user object in the DAL, then deliberately pass it to a Client Component and observe the render crash with your message.
4. **Bundle-scan in CI.** Add a CI step that greps `.next/static` for `service_role`, `sk_live_`, and a JWT regex; fail the build on a hit. Seed a fake secret to prove it catches.
5. **Cache audit.** Confirm an authenticated, personalized route is not edge-cached on Cloudflare Pages by inspecting `Cache-Control` and `cf-cache-status` headers.
