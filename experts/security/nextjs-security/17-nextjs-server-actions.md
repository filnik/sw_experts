# Next.js Server Actions Security

> **Category**: nextjs-security · **Stack**: Next.js · **OWASP/CWE**: OWASP A01:2021 Broken Access Control, A03 Injection, A05 Security Misconfiguration; CWE-285 (Improper Authorization), CWE-862 (Missing Authorization), CWE-918 (SSRF) · **Severity**: High · **Investing-relevance**: Any mutation the investing app exposes (regenerate scans, mutate `user_profiles`, write `picks`) as a Server Action is a public POST endpoint — each one needs its own auth + Zod check, not a UI gate.

## Profile

### What It Is

A **Server Action** is a function marked with the `'use server'` directive that runs on the server but is callable from the client. Next.js compiles each action into a **publicly reachable POST endpoint** identified by an opaque action ID. You never declare a route, a controller, or a method — but one exists, and anyone with the action ID can invoke it directly with `curl`.

This is the single most important mental model: **a Server Action is an API endpoint with no visible URL.** It is not "a server function the form calls." It is an unauthenticated HTTP handler until you make it otherwise. The `'use server'` directive is an *export* boundary, not a *security* boundary.

Server Actions ship with one built-in protection — a CSRF check that compares the request `Origin` against the `Host` / `X-Forwarded-Host` header and rejects mismatches. That defends against cross-site form submission. It does **nothing** for authorization, input validation, IDOR, or a logged-in user calling an action they shouldn't. Those are entirely your responsibility, inside every action body.

### Why It Matters (impact / blast radius)

The blast radius is whatever the action does. Because actions are often written inline next to a form ("just delete the row"), developers reason about them as if the surrounding page's auth gate applies. It does not — the page render and the action invocation are separate requests, and a hidden form field or a closed-over server value is fully attacker-controllable.

- **Missing authorization** → the classic break: `deletePick(id)` works for any authenticated (or anonymous) caller who guesses the action ID and an `id`. This is CWE-862 / OWASP A01, the #1 web risk.
- **Trusting arguments** → arguments arrive as serialized form/RPC data. A hidden `<input name="role" value="user">` or an encoded closure variable can be swapped to `admin`. Never trust them.
- **Relative-redirect SSRF** → `redirect()` built from a user-controlled `Host` header was exploitable on self-hosted setups (CVE-2024-34351).
- **Data exfiltration via closures** → values a Server Action closes over are serialized and sent to the client (encrypted by default since Next 14, but treat any closed-over secret as exposed if encryption is ever disabled or the key leaks).

For investing: a `regenerateScan()` or `updateProfile()` action without an in-body `auth.uid()` check lets an attacker mutate `scan_runs` / `user_profiles` regardless of RLS, because Server Actions frequently run with the Supabase **service_role** key path on the server.

### Where It Appears (affected stacks/components)

- **App Router pages/components** using `'use server'` (inline or in a separate `actions.ts`).
- **Forms** with `<form action={serverAction}>` and `useFormState` / `useActionState`.
- **Client components** importing an action and calling it as a function (becomes a `fetch` POST).
- **Edge/proxy deployments** (Cloudflare Pages, Vercel, custom reverse proxies) where `X-Forwarded-Host` handling and `allowedOrigins` matter.
- **Self-hosted `next start` / `output: standalone`** — most exposed to header-spoofing classes of bugs.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10:2021** — A01 Broken Access Control, A03 Injection, A05 Security Misconfiguration, A10 SSRF. *(OWASP Top 10:2025 — the final edition published 6 Nov 2025 at owasp.org/Top10/2025/ — folds SSRF into A01:2025 Broken Access Control; cite the edition explicitly.)*
- **CWE-285** Improper Authorization, **CWE-862** Missing Authorization, **CWE-918** SSRF, **CWE-20** Improper Input Validation.
- **CVE-2024-34351** — Server Actions SSRF via `Host` header on relative redirects (self-hosted), CVSS 7.5, CWE-918. Fixed in **Next.js 14.1.1**.
- **CVE-2025-29927** — middleware auth bypass via spoofed `x-middleware-subrequest`; not a Server Action bug per se, but the reason **you must not rely on middleware as the sole authz gate** in front of actions. Fixed **12.3.5 / 13.5.9 / 14.2.25 / 15.2.3**.

## Attack Surface & Techniques

### Attack Vectors

- **Direct invocation** — replay a captured POST with the action ID and crafted body; no browser, no form, no UI gate. The action runs.
- **Argument tampering** — modify hidden inputs or the serialized RPC payload (`id`, `userId`, `role`, `amount`). The server receives exactly what the attacker sends.
- **IDOR** — pass another tenant's resource id. Without an ownership check the action mutates someone else's data.
- **Dead-action exposure** — an action that is no longer referenced by any UI **still exists as an endpoint** unless the build eliminates it. Old, half-deprecated actions are prime targets.
- **CSRF when `allowedOrigins` is mis-set** — a wildcard like `['*']` or an overly broad pattern re-opens cross-site invocation.
- **SSRF via redirects/fetches** — actions that `redirect()` or `fetch()` using request-derived hosts/URLs (CVE-2024-34351 class).
- **Closure leakage** — secrets/PII captured in a closure are serialized to the client; relying on the default encryption as your *only* control is fragile.

### Real-World Examples / CVEs

```ts
// BAD — inline action, no auth, no validation, trusts the hidden field.
// File: app/admin/users/page.tsx
export default function Page() {
  async function setRole(formData: FormData) {
    'use server';
    // This is a PUBLIC POST endpoint. The page being /admin means nothing here.
    const userId = formData.get('userId') as string;
    const role = formData.get('role') as string; // attacker sets role=admin
    await db.user.update({ where: { id: userId }, data: { role } });
  }
  return (
    <form action={setRole}>
      <input type="hidden" name="userId" value="..." />
      <input type="hidden" name="role" value="user" /> {/* trivially tampered */}
      <button>Save</button>
    </form>
  );
}
```

- **CVE-2024-34351 (SSRF, self-hosted).** A relative `redirect()` inside a Server Action constructed an absolute URL from the attacker-controlled `Host` header, letting the server be coerced into requesting internal addresses. Fixed in **14.1.1**. Lesson: never derive redirect/fetch targets from request headers; pin an allow-list of hosts.
- **CVE-2025-29927 (middleware bypass).** A spoofed `x-middleware-subrequest` header made Next.js skip middleware entirely. If your *only* authz gate for the page hosting an action was middleware, the action was reachable with no checks. Fixed **12.3.5 / 13.5.9 / 14.2.25 / 15.2.3**. Lesson: authorize **inside** the action (in the Data Access Layer), never solely at the edge.

### Threat Model (who, what, severity)

| Who | Capability | What they do | Severity |
|-----|-----------|--------------|----------|
| Unauthenticated internet | Knows/guesses an action ID | Replays POST directly; no UI needed | **High** if any action lacks an auth check |
| Authenticated low-priv user | Valid session | Tampers `userId`/`role`/`id` (IDOR, priv-esc) | **High** |
| Malicious site | Victim's browser | Cross-site POST if `allowedOrigins` mis-set or CSRF check bypassed | Medium–High |
| Network/proxy attacker | Controls headers (self-hosted) | `Host`/`X-Forwarded-Host` spoof → SSRF / redirect (CVE-2024-34351) | High (self-hosted) |
| Curious user | DevTools | Reads closed-over values serialized to the client | Medium |

## Mitigations

### Primary Defenses

- [ ] **Authorize inside every single action.** Re-fetch the session/user at the top of the action body and check both authentication *and* the specific permission for the specific resource. Do not rely on the page, layout, or middleware.
- [ ] **Validate and parse every argument with a schema** (Zod). Treat all args — including hidden fields and closed-over values — as attacker input.
- [ ] **Enforce ownership (no IDOR).** After validation, confirm the authenticated principal owns/can-act-on the target resource (e.g., `where: { id, userId: session.user.id }`, or rely on Supabase RLS with the user's JWT — never the service_role key for user-initiated mutations).
- [ ] **Keep Next.js patched.** Be on a release that fixes CVE-2024-34351 (≥14.1.1) and CVE-2025-29927 (≥14.2.25 / ≥15.2.3); track new advisories.
- [ ] **Set `serverActions.allowedOrigins` deliberately.** Default is same-origin; add only the exact proxy hostnames you front the app with. **Never `['*']`.**
- [ ] **Never build redirect/fetch targets from request headers.** Use a fixed origin or an allow-list; pass the request explicitly where the API requires it.
- [ ] **Eliminate dead actions.** Delete unused `'use server'` exports; an unreferenced action is still a live endpoint.
- [ ] **Centralize logic in a Data Access Layer (DAL)** so the auth + validation + ownership checks live in one tested place, not copy-pasted per action.

### Secure Code Patterns

```ts
// GOOD — actions.ts: auth, validation, and ownership all inside the action body.
'use server';

import { z } from 'zod';
import { redirect } from 'next/navigation';
import { getCurrentUser } from '@/lib/auth';        // re-reads the session server-side
import { createSupabaseRLSClient } from '@/lib/supabase'; // user-scoped, NOT service_role

const SetRoleInput = z.object({
  userId: z.string().uuid(),
  role: z.enum(['user', 'editor']), // 'admin' deliberately NOT assignable here
});

export async function setRole(_prev: unknown, formData: FormData) {
  // 1. Authentication — re-establish identity, never trust the caller's claim.
  const user = await getCurrentUser();
  if (!user) return { error: 'unauthenticated' };

  // 2. Authorization — explicit permission for THIS operation.
  if (!user.permissions.includes('manage_roles')) {
    return { error: 'forbidden' };
  }

  // 3. Validation — parse, do not cast. Rejects tampered/extra fields.
  const parsed = SetRoleInput.safeParse({
    userId: formData.get('userId'),
    role: formData.get('role'),
  });
  if (!parsed.success) return { error: 'invalid_input' };

  // 4. Ownership / tenant scoping — RLS via the user's JWT enforces it at the DB.
  const supabase = await createSupabaseRLSClient();
  const { error } = await supabase
    .from('user_profiles')
    .update({ role: parsed.data.role })
    .eq('id', parsed.data.userId);
  if (error) return { error: 'update_failed' };

  return { ok: true };
}
```

```ts
// GOOD — never derive redirect/fetch targets from request headers (anti CVE-2024-34351).
'use server';
const SAFE_ORIGIN = process.env.APP_ORIGIN!; // pinned, e.g. https://stockpickers.app

export async function goToReceipt(id: string) {
  // Relative redirect to an internal route is fine; do NOT new URL(path, hostHeader).
  redirect(`/receipts/${encodeURIComponent(id)}`); // resolved relative to SAFE_ORIGIN config
}
```

```ts
// next.config.ts — deliberate, minimal allowedOrigins (only your real proxy host).
import type { NextConfig } from 'next';

const config: NextConfig = {
  experimental: {
    serverActions: {
      // Same-origin is allowed by default; add ONLY exact proxy hostnames.
      allowedOrigins: ['stockpickers.app', 'app.stockpickers.app'],
      // bodySizeLimit guards against oversized action payloads.
      bodySizeLimit: '1mb',
    },
    // Optional defense-in-depth: flag accidental flow of tainted values to the client.
    taint: true,
  },
};
export default config;
```

```ts
// GOOD — Taint API marks server-only data so React throws if it reaches the client.
// (experimental_taint* are exported from 'react'; requires experimental.taint = true)
import { experimental_taintObjectReference } from 'react';

export async function getUser(id: string) {
  const user = await db.user.findUnique({ where: { id } });
  experimental_taintObjectReference(
    'Do not pass the full user record to the client',
    user,
  );
  return user; // returning this to a client component will now throw at build/runtime
}
```

### Defense in Depth

- **`server-only` package.** Import `'server-only'` at the top of modules holding secrets or DB clients so the build *throws* if they are ever pulled into a client bundle.
- **Taint API** (`experimental_taintObjectReference`, `experimental_taintUniqueValue` from `react`, with `experimental.taint: true`). A guardrail against accidental data exposure — defensive only, **not** a substitute for not loading secrets in the first place.
- **Least-privilege DB access.** For user-initiated mutations use an RLS-scoped Supabase client (user JWT), not the `service_role` key. Reserve `service_role` for trusted backend jobs only.
- **`bodySizeLimit`** on `serverActions` to cap payload size.
- **Strip dangerous headers at the proxy/WAF** (e.g., `x-middleware-subrequest`, untrusted `X-Forwarded-Host`) on self-hosted/edge deployments.
- **Rate limiting** in front of action endpoints — they are unauthenticated by default and replayable.

### Detection & Monitoring

- **Log inside actions**: principal id, action name, target resource id, and the authz decision (allow/deny). Denied authz attempts on actions are a strong abuse signal.
- **Grep CI gate** for `'use server'` files lacking an auth import/call (a lint rule or a custom check that fails the build).
- **Dependency/CVE scanning** (`npm audit`, Dependabot, OSV) pinned to catch new Next.js advisories.
- **Watch for direct, formless POSTs** to action endpoints (no `Referer`/`Origin` matching a real page) — indicates scripted invocation.
- **Alert on `service_role` usage from request-scoped code paths** — it should never appear in a user-initiated Server Action.

## How to Apply

### Decision Checklist

1. **Is this a mutation or sensitive read?** → It needs auth + validation + ownership inside the action, full stop.
2. **Where does authorization happen?** → Inside the action body (or its DAL), re-reading the session — never only middleware/layout.
3. **Are all arguments parsed by a schema?** → Including hidden fields and closed-over values.
4. **Could the id be someone else's?** → Add an ownership/tenant check or rely on RLS with the user's JWT.
5. **Does it redirect/fetch using any header value?** → Pin the origin; do not trust `Host`/`X-Forwarded-Host`.
6. **Is `allowedOrigins` minimal and non-wildcard?**
7. **Is every `'use server'` export still used?** → Delete dead actions.
8. **Is Next.js patched** past the relevant CVEs?

### Common Mistakes

1. **Treating the page's auth gate as the action's auth gate.** They are separate requests; the action is independently reachable.
2. **Trusting hidden form fields or encoded closure args** (`role`, `userId`, `isAdmin`) as if the client can't change them.
3. **Relying solely on middleware for authz** — bypassable (CVE-2025-29927) and not a per-action check anyway.
4. **Using the `service_role` key for user-initiated mutations**, bypassing RLS and turning a missing check into a full-table write primitive.
5. **`allowedOrigins: ['*']`** (or omitting the proxy host and then "fixing" it with a wildcard), re-enabling CSRF.
6. **Building `redirect()`/`fetch()` URLs from the `Host` header** (CVE-2024-34351 class).
7. **Leaving deprecated actions in the codebase** — an unreferenced endpoint is still live.
8. **Casting instead of parsing** (`formData.get('x') as string`) — no validation, accepts anything.
9. **Putting secrets in `NEXT_PUBLIC_*`** and assuming closures hide them — both end up client-readable.

### Integration with Other Topics

- **16-nextjs-middleware-authz** — why middleware is not a sufficient gate for actions (CVE-2025-29927) and how the DAL pattern complements it.
- **18-nextjs-data-exposure-rsc** — closures, Taint API, `server-only`, and `NEXT_PUBLIC_*` secret leakage in more depth.
- **11-security-headers-csp** — `Origin`/`Host` handling, CSP, and proxy header hygiene that backs the CSRF defense.
- **09-csrf** — the general CSRF model behind the built-in `Origin`-vs-`Host` check.
- **28-supabase-rls** — enforcing ownership at the database with the user's JWT instead of the `service_role` key inside actions.
- **25-python-input-validation** (python-backend) and **35-oauth-oidc / 36-jwt-security** — the same Zod-validate + authorize discipline applied server-wide.
- **52-securing-vibecoded-checklist** — quick audit list for auto-generated actions that skip auth/validation.

## Resources

### Essential Reading

- Next.js — *Security in Server Components and Server Actions* (official blog): https://nextjs.org/blog/security-nextjs-server-components-actions
- Next.js docs — `serverActions` config (`allowedOrigins`, `bodySizeLimit`): https://nextjs.org/docs/app/api-reference/config/next-config-js/serverActions
- Next.js docs — `taint` config: https://nextjs.org/docs/app/api-reference/config/next-config-js/taint
- OWASP Top 10:2021 A01 Broken Access Control: https://owasp.org/Top10/A01_2021-Broken_Access_Control/

### Online Resources

- CVE-2024-34351 (Server Actions SSRF) advisory: https://github.com/advisories/GHSA-fr5h-rqp8-mj6g
- CVE-2025-29927 (middleware bypass) — NVD: https://nvd.nist.gov/vuln/detail/CVE-2025-29927
- Next.js Data Access Layer guidance (auth in the DAL): https://nextjs.org/docs/app/building-your-application/authentication
- `server-only` package: https://www.npmjs.com/package/server-only

### Practice Exercises

1. **Find the endpoint.** Build a trivial `deleteItem(id)` action behind an `/admin` page, then invoke it with `curl` (action ID from the network tab) while logged out. Confirm it runs, then add an in-body auth check and confirm it now 403s.
2. **Tamper the hidden field.** Add `<input type="hidden" name="role">`, submit with DevTools to set `role=admin`, observe the privilege escalation, then fix it with a Zod `enum` that excludes `admin`.
3. **Schema-harden.** Replace every `formData.get(...) as string` in an action with a single `z.object().safeParse(...)` and reject on failure.
4. **Kill a dead action.** Add a `legacyExport()` action, remove its only caller, and confirm via the network tab that the endpoint still responds. Delete it; confirm it's gone.
5. **Lock origins.** Set `allowedOrigins` to your real host, then attempt a cross-origin POST and confirm rejection; observe what `['*']` would have allowed.
6. **Taint a record.** Enable `experimental.taint`, taint a full user object, try to return it to a client component, and watch the build/runtime throw.
