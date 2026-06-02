# Supabase Auth Security

> **Category**: supabase-baas-database · **Stack**: Supabase · **OWASP/CWE**: OWASP A07:2025 Authentication Failures, A01:2025 Broken Access Control, A02:2025 Security Misconfiguration; CWE-287 (Improper Authentication), CWE-384 (Session Fixation), CWE-613 (Insufficient Session Expiration), CWE-863 (Incorrect Authorization) · **Severity**: High · **Investing-relevance**: Google OAuth via `@supabase/ssr` is the only identity gate in the investing web app; if the middleware trusts `getSession()` instead of `getUser()`, every RLS policy keyed on `auth.uid()` (e.g. `user_profiles`) is built on a forgeable identity.

## Profile

### What It Is

Supabase Auth (the service formerly and internally known as **GoTrue**) is the identity layer that issues and validates the JWTs every other Supabase subsystem trusts. When a user signs in — email/password, magic link, OAuth (Google, GitHub, …), or SSO — Auth mints a short-lived **access token** (a signed JWT) plus a long-lived **refresh token**. PostgREST, Storage, Realtime, and your RLS policies all make authorization decisions purely from the claims in that access token: `sub` (the user id), `role` (`authenticated` / `anon`), `email`, `aud`, and any app/user metadata.

This is the load-bearing fact: **in Supabase, "who you are" is whatever a valid JWT says you are.** There is no separate session lookup on every request by default — RLS reads `auth.uid()` (from the `sub` claim) and `auth.jwt()` (the whole token) and trusts them. So Auth security is really three things working together:

1. **Minting** correctly — strong password/MFA policy, OAuth done with **PKCE**, no email enumeration on the way in.
2. **Transporting** the token safely — `@supabase/ssr` cookie handling, refresh-token **rotation**, no tokens in `localStorage` on a server-rendered app.
3. **Verifying** the token before trusting it — `getUser()` (revalidates against the Auth server), correct JWT signature verification, and policies that consume `auth.uid()` / `auth.jwt()` safely.

Get any one of those wrong and the other two stop mattering.

### Why It Matters (impact / blast radius)

The blast radius of an Auth flaw is the entire database, because every RLS policy is downstream of the token. A forged or stolen access token doesn't bypass *one* check — it satisfies *all* of them, for that user, everywhere.

- **Spoofable server identity** → the canonical Supabase footgun: trusting `getSession()` server-side. `getSession()` decodes whatever is in the cookie **without revalidating it against the Auth server**. Cookies are attacker-supplied data; a tampered or replayed cookie can make your server believe in a user (or a role) that the Auth server would reject. Every `auth.uid()`-gated row is then reachable. (OWASP A07.)
- **Email enumeration** → differential responses on signup/reset/login let an attacker harvest which emails are registered — a precursor to credential stuffing and targeted phishing. (CWE-204 / OWASP A07.)
- **Weak password / no MFA** → credential stuffing and reuse compromise accounts directly; without MFA there's no second factor to stop it.
- **Refresh-token theft without rotation** → a leaked refresh token is a forever-session unless rotation + reuse-detection is on; with rotation, a stolen-and-reused token gets the whole family revoked.
- **`service_role` confusion** → using the elevated key in any client-reachable path bypasses RLS entirely. Auth becomes irrelevant because the request never enters the `authenticated` role.

For investing: the web app's identity is Google OAuth through `@supabase/ssr`, refreshed in `web/middleware.ts` on every request. `user_profiles` is governed by `auth.uid() = id`. If middleware or a Server Component trusts `getSession()`, that single policy — and any future per-user table — is defeated by a forged cookie.

### Where It Appears (affected stacks/components)

- **`@supabase/ssr` Next.js apps** — `createServerClient` in middleware, Server Components, Route Handlers, and Server Actions; cookie get/set wiring.
- **OAuth callback routes** — `/auth/callback` exchanging a `code` for a session (the PKCE exchange).
- **RLS policies** — every `USING` / `WITH CHECK` that calls `auth.uid()` or `auth.jwt()`.
- **Edge runtimes** — Cloudflare Pages/Workers, Vercel Edge: cookie and `Set-Cookie` handling differs from Node and is easy to get subtly wrong.
- **Native/SPA clients** — implicit vs PKCE flow choice; token storage.
- **The Auth dashboard config** — password policy, MFA enforcement, "confirm email", leaked-password protection, rate limits, redirect allow-list.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10:2025** — **A07 Authentication Failures** (session/credential handling), **A01 Broken Access Control** (the RLS layer Auth feeds), **A02 Security Misconfiguration** (`service_role` exposure, open redirect allow-list).
- **CWE-287** Improper Authentication, **CWE-384** Session Fixation, **CWE-613** Insufficient Session Expiration, **CWE-204** Observable Response Discrepancy (enumeration), **CWE-863** Incorrect Authorization, **CWE-522** Insufficiently Protected Credentials.
- **CVE note** — there is **no Supabase Auth / GoTrue RLS-bypass CVE** to cite here. Do **not** attribute generic PostgREST or "Supabase RLS bypass" CVEs to Auth; the real-world failures in this space are misconfiguration (missing RLS, `getSession()` trust), not a platform vulnerability. CVE-2025-48757 (CVSS 9.3, CWE-863) is a *missing-RLS* failure in AI-generated Lovable apps, vendor-disputed, and not an Auth flaw — see `28-supabase-rls`.

## Attack Surface & Techniques

### Attack Vectors

- **Forged session cookie** — tamper with or replay the `sb-*-auth-token` cookie and rely on the server calling `getSession()` (no revalidation) instead of `getUser()`. The forged `sub`/`role` flows straight into RLS.
- **Implicit-flow token leakage** — the legacy implicit OAuth flow returns the access token in the URL **fragment**; it lands in history, referrers, and logs. PKCE is the fix.
- **Authorization-code interception** — without PKCE, an intercepted OAuth `code` can be redeemed by an attacker. PKCE binds the code to a per-request `code_verifier`.
- **Open-redirect / dangling redirect** — a permissive redirect allow-list lets an attacker route the OAuth callback (and its `code`/token) to a site they control.
- **Email enumeration** — different status/body/timing for "email exists" vs "doesn't" on signup, login, and password reset.
- **Credential stuffing / weak passwords** — no minimum entropy, no leaked-password check, no MFA → reused passwords get popped.
- **Refresh-token replay** — exfiltrate a refresh token (XSS, log leak, MITM on a non-HTTPS path); without rotation + reuse detection it is a permanent credential.
- **`service_role` reachable from the client** — the elevated, RLS-bypassing key shipped to the browser or used on an unauthenticated public endpoint. Game over for Auth.

### Real-World Examples / CVEs

The dominant real-world failure mode is **`getSession()` trust on the server**, not a CVE. It is so common it is the single most repeated warning in Supabase's own SSR docs.

```ts
// BAD — Server Component / middleware trusting an unrevalidated cookie.
// The cookie is attacker-controllable; getSession() does NOT verify it
// against the Auth server. A forged 'sub' becomes auth.uid() in RLS.
import { createServerClient } from '@supabase/ssr';

export async function getCurrentUser(supabase: ReturnType<typeof createServerClient>) {
  const { data } = await supabase.auth.getSession();   // <-- decodes cookie, no revalidation
  return data.session?.user ?? null;                    // trusting forgeable input
}
```

```ts
// GOOD — getUser() makes a network call to the Auth server and verifies
// the access token. This is the ONLY identity check you should trust
// server-side. Use getSession() only to read tokens you've already verified.
import { createServerClient } from '@supabase/ssr';

export async function getCurrentUser(supabase: ReturnType<typeof createServerClient>) {
  const { data, error } = await supabase.auth.getUser(); // <-- revalidated
  if (error) return null;
  return data.user;                                       // safe to trust
}
```

A second classic: choosing the implicit flow (or never setting PKCE) for a server-rendered or native app.

```ts
// BAD — implicit flow returns the access token in the URL fragment.
// Token ends up in browser history, Referer headers, and analytics.
const supabase = createClient(url, anonKey, {
  auth: { flowType: 'implicit' },                         // legacy, leaky
});
```

```ts
// GOOD — PKCE flow: the token is exchanged server-side via a one-time code
// bound to a code_verifier. Default in @supabase/ssr; set it explicitly
// for browser clients on an SSR app.
const supabase = createClient(url, anonKey, {
  auth: { flowType: 'pkce', detectSessionInUrl: true },   // code -> session, no token in URL
});
```

### Threat Model (who, what, severity)

| Who | Capability | What they target | Severity |
|---|---|---|---|
| Unauthenticated attacker | HTTP, can craft cookies/headers | `getSession()` trust → forged `sub`/`role`; enumeration on auth endpoints | **High** |
| Network MITM (downgraded/HTTP path) | Read/replay tokens | Refresh-token theft, access-token replay | **High** |
| Phisher | Drives OAuth flow | Open-redirect callback, implicit-flow fragment capture | **Medium–High** |
| Credential-stuffer | Breach corpora | Weak/reused passwords without MFA or leaked-password check | **High** |
| Insider / leaked secret | Holds a key | `service_role` key misuse → full RLS bypass (an Auth-adjacent, not Auth, failure) | **Critical** |
| Authenticated user | Valid token | IDOR if policies don't actually use `auth.uid()` per-row | **High** |

## Mitigations

### Primary Defenses

- [ ] **Always use `getUser()` to establish identity server-side.** Never authorize on `getSession()` — it does not revalidate. Treat `getSession()` strictly as "read the tokens I already verified."
- [ ] **Use the PKCE flow** for SSR, native, and any non-trivial client. `@supabase/ssr` defaults to PKCE; do not switch to `implicit`.
- [ ] **Lock the redirect allow-list** in the Auth settings to your exact callback URLs (no wildcards that admit attacker hosts).
- [ ] **Enforce a strong password policy** — minimum length (12+), require character classes if you must, and enable **leaked-password protection** (HaveIBeenPwned check) so breached passwords are rejected.
- [ ] **Enable MFA (TOTP)** and enforce it for privileged accounts via an AAL (assurance level) check in RLS / app logic.
- [ ] **Turn off email enumeration leaks** — keep "Confirm email" on and ensure signup/reset return uniform responses (Supabase's default flows are designed to be non-enumerable; don't add a custom endpoint that reveals existence).
- [ ] **Keep refresh-token rotation on** (Supabase rotates by default) and keep **reuse detection** enabled so a replayed token revokes the family.
- [ ] **Keep `service_role` server-only.** Never ship it to the browser; never use it on an unauthenticated public endpoint. Migrate to scoped `sb_secret_...` keys.
- [ ] **Verify JWTs with the asymmetric signing key (JWKS)** when you validate tokens outside Supabase, so verification needs no shared secret and survives key rotation.
- [ ] **Short access-token TTL** (default ~1 hour is reasonable); rely on rotation for UX, not on long-lived access tokens.

### Secure Code Patterns

**Middleware that refreshes the session and re-sets cookies (Next.js App Router).** This is the investing-app shape: refresh on every request, then call `getUser()` to gate.

```ts
// GOOD — web/middleware.ts: refresh tokens, re-set cookies on req AND res,
// and authorize on getUser(). Do not insert logic between createServerClient
// and getUser() (Supabase warns this can cause hard-to-debug logouts).
import { NextResponse, type NextRequest } from 'next/server';
import { createServerClient } from '@supabase/ssr';

export async function middleware(request: NextRequest) {
  let response = NextResponse.next({ request });

  const supabase = createServerClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
    {
      cookies: {
        getAll: () => request.cookies.getAll(),
        setAll: (cookiesToSet) => {
          cookiesToSet.forEach(({ name, value }) => request.cookies.set(name, value));
          response = NextResponse.next({ request });
          cookiesToSet.forEach(({ name, value, options }) =>
            response.cookies.set(name, value, options)); // re-set on the RESPONSE too
        },
      },
    },
  );

  const { data: { user } } = await supabase.auth.getUser(); // revalidated identity

  if (!user && request.nextUrl.pathname.startsWith('/app')) {
    const url = request.nextUrl.clone();
    url.pathname = '/login';
    return NextResponse.redirect(url);
  }
  return response;
}

export const config = { matcher: ['/((?!_next/static|_next/image|favicon.ico).*)'] };
```

**OAuth (Google) callback — the PKCE code exchange.**

```ts
// GOOD — app/auth/callback/route.ts: exchange the one-time code for a session.
// The code_verifier (set during signInWithOAuth) is read from the cookie store.
import { NextResponse } from 'next/server';
import { createServerClient } from '@supabase/ssr';
import { cookies } from 'next/headers';

export async function GET(request: Request) {
  const { searchParams, origin } = new URL(request.url);
  const code = searchParams.get('code');
  const next = searchParams.get('next') ?? '/';
  // Validate redirect target against an allow-list to avoid open redirect.
  const safeNext = next.startsWith('/') && !next.startsWith('//') ? next : '/';

  if (code) {
    const cookieStore = await cookies();
    const supabase = createServerClient(/* url, anonKey, { cookies: ... } */);
    const { error } = await supabase.auth.exchangeCodeForSession(code);
    if (!error) return NextResponse.redirect(`${origin}${safeNext}`);
  }
  return NextResponse.redirect(`${origin}/auth/auth-code-error`);
}
```

**RLS using `auth.uid()` correctly and performantly** — wrap the volatile call in a `select` so Postgres caches it per statement (lint `0003_auth_rls_initplan`), and scope to a role.

```sql
-- GOOD — per-user access on user_profiles. (select auth.uid()) is cached
-- per statement; TO authenticated skips the policy for anon entirely.
alter table public.user_profiles enable row level security;

create policy "profiles are self-only"
on public.user_profiles
for select
to authenticated
using ( (select auth.uid()) = id );

create policy "users update their own profile"
on public.user_profiles
for update
to authenticated
using      ( (select auth.uid()) = id )    -- which rows are visible to update
with check ( (select auth.uid()) = id );   -- which rows may be written

create index if not exists idx_user_profiles_id on public.user_profiles (id);
```

```sql
-- GOOD — gate on a custom claim or MFA level read from auth.jwt().
-- Require step-up (AAL2 = MFA satisfied) before exposing sensitive rows.
create policy "sensitive rows require MFA"
on public.billing_secrets
for select
to authenticated
using ( (select auth.jwt() ->> 'aal') = 'aal2' );
```

```sql
-- BAD — bare auth.uid() re-evaluated per row, no role scoping.
-- On a large table this is the documented >100x slowdown, and the missing
-- TO clause runs the policy for anon too.
create policy "self only"
on public.user_profiles for select
using ( auth.uid() = id );   -- not wrapped in (select ...), no TO authenticated
```

### Defense in Depth

- **Verify tokens locally with JWKS** in any service that consumes Supabase JWTs (a Cloudflare Worker, a separate API). With asymmetric signing keys you fetch the public JWKS and verify the `RS256`/`ES256` signature, the `iss`, `aud`, and `exp` — no shared secret, and key rotation is zero-downtime. Never accept a token whose signature you have not checked.
- **Re-check authorization in the data layer, not just the app.** Even with a correct `getUser()` gate in middleware, keep RLS on every table. Middleware can be bypassed (see `16-nextjs-middleware-authz` / the `x-middleware-subrequest` class); RLS cannot, because it runs in Postgres.
- **Separate the `service_role` path.** The investing API (Cloudflare Workers + Hono) uses `service_role` for writes and so bypasses RLS — those endpoints must do their **own** authorization (the timing-safe bearer check in `src/services/auth.ts`) and Zod validation, because no RLS will save them. Add rate limiting to those POSTs.
- **Rotate to the new key format.** Move from legacy `anon`/`service_role` JWTs to `sb_publishable_...` / scoped, rotatable `sb_secret_...` keys; secret keys are rejected in browsers (HTTP 401) and auto-revoked if leaked to a public repo.
- **Cookie hardening** — `@supabase/ssr` sets `HttpOnly`, `Secure`, `SameSite=Lax` by default; keep them. On the edge, confirm `Set-Cookie` actually reaches the response (the re-set-on-response step above) or sessions silently fail to refresh.

### Detection & Monitoring

- **Run the Supabase Security Advisor / linter.** It flags missing RLS, `auth_rls_initplan` (unwrapped `auth.uid()`), mutable function `search_path`, and leaked-password protection being off.
- **Watch Auth audit logs** for spikes in failed logins, password resets, and refresh-token reuse events (the signal that rotation caught a stolen token — investigate the family revocation).
- **Alert on `service_role` usage from unexpected IPs/paths.** Any browser-origin request bearing the secret key is an incident.
- **Monitor enumeration probing** — bursts of signup/reset attempts across many distinct emails from one source.
- **Track session age / token-issuance anomalies** — a refresh token still active far past expected device lifetimes, or logins from impossible-travel locations.

## How to Apply

### Decision Checklist

1. **Is identity established server-side with `getUser()`?** If any server path authorizes on `getSession()`, fix it first — nothing else matters until then.
2. **Is the flow PKCE?** SSR/native must not use `implicit`.
3. **Is the redirect allow-list tight?** No wildcard hosts.
4. **Password policy:** min length set, leaked-password protection on?
5. **MFA:** available, and enforced (via AAL check) for anything sensitive?
6. **Refresh rotation + reuse detection:** on (default) and not disabled?
7. **Does every per-user table have RLS using `(select auth.uid())` and `TO authenticated`?** Indexed?
8. **Is `service_role` provably absent from all client bundles and unauthenticated endpoints?**
9. **Do external token consumers verify the JWT signature (JWKS), `iss`, `aud`, `exp`?**
10. **Is there rate limiting on auth and on `service_role`-backed POSTs?**

### Common Mistakes

1. **Authorizing on `getSession()` server-side.** The number-one Supabase Auth bug. Cookies are forgeable; `getSession()` doesn't revalidate. Use `getUser()`.
2. **Using `service_role` to "just make it work."** It bypasses RLS, so Auth and policies become decorative. Keep it server-only and re-authorize manually where you use it.
3. **Forgetting to re-set cookies on the response** in middleware/route handlers — sessions appear to "randomly log out" because the refreshed token never reaches the browser.
4. **Inserting code between `createServerClient` and `getUser()`** in middleware — Supabase warns this causes intermittent, hard-to-debug session loss.
5. **Leaving `flowType: 'implicit'`** (or never enabling PKCE) on a server-rendered/native app, leaking access tokens in URLs.
6. **Open redirect allow-list** (`*` or broad patterns) that lets the OAuth callback be hijacked.
7. **Unwrapped `auth.uid()` in RLS** (`auth.uid() = id` instead of `(select auth.uid()) = id`) — correctness is fine, performance collapses on big tables.
8. **Missing `WITH CHECK`** on INSERT/UPDATE policies — readable rows are scoped but a user can write rows they don't own.
9. **No `TO authenticated`/`TO anon`** clause, so the policy runs for the wrong role (and pays the cost).
10. **Assuming middleware auth is sufficient** and skipping RLS — middleware can be bypassed; the database check cannot.

### Integration with Other Topics

- **`28-supabase-rls`** — the policy layer that consumes `auth.uid()`/`auth.jwt()`; Auth is meaningless without correct RLS, and vice-versa.
- **`29-supabase-keys-and-roles`** (and key model in `28`) — `anon` vs `service_role`, the new `sb_publishable_/sb_secret_` format, leaked-key revocation.
- **`16-nextjs-middleware-authz`** — why middleware (incl. the `x-middleware-subrequest` bypass class) must not be your only authz gate.
- **`11-security-headers-csp`** — CSP/`Secure`/`SameSite` cookie hardening that protects the tokens Auth issues.
- **`36-jwt-security`** / **`35-oauth-oidc`** — generic JWT verification (JWKS, `aud`/`iss`/`exp`) and the OAuth/PKCE mechanics underneath Supabase Auth.
- **`52-securing-vibecoded-checklist`** — the audit pass that catches `getSession()` trust and missing RLS in AI-generated apps (the CVE-2025-48757 failure class).

## Resources

### Essential Reading

- Supabase — **Server-Side Auth for Next.js** (`@supabase/ssr`): the canonical `getUser()`-not-`getSession()` and cookie-wiring guidance.
- Supabase — **Auth / Passwords, MFA, and Rate Limits** docs (password policy, leaked-password protection, TOTP enrollment).
- Supabase — **RLS performance & best practices** (`0003_auth_rls_initplan`): wrapping `auth.uid()`/`auth.jwt()`, `TO` clauses, indexing.
- OWASP — **Authentication Cheat Sheet** and **Session Management Cheat Sheet**.
- OWASP — **Top 10:2025** A07 Authentication Failures, A01 Broken Access Control.

### Online Resources

- https://supabase.com/docs/guides/auth/server-side/nextjs
- https://supabase.com/docs/guides/auth/auth-mfa
- https://supabase.com/docs/guides/auth/passwords
- https://supabase.com/docs/guides/api/api-keys
- https://supabase.com/docs/guides/troubleshooting/rls-performance-and-best-practices-Z5Jjwv
- https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html
- https://owasp.org/Top10/2025/

### Practice Exercises

1. **Break it on purpose.** In a scratch project, write a Server Component that gates on `getSession()`. Hand-craft a cookie with a different `sub`, hit a `user_profiles` row, and confirm the read succeeds. Swap to `getUser()` and confirm it now fails. This makes the abstract concrete.
2. **PKCE trace.** Capture the Google OAuth round-trip; confirm a `code` (not a token) returns to your callback and that no access token ever appears in a URL fragment.
3. **Rotation reuse test.** Capture a refresh token, let the client rotate once, then replay the old token. Verify the whole token family is revoked and the session is killed.
4. **RLS perf.** Seed a table with ~1M rows. Compare `EXPLAIN ANALYZE` for `auth.uid() = id` vs `(select auth.uid()) = id`, with and without an index on `id`. Record the speedup.
5. **MFA step-up.** Add an `aal2`-required policy to a sensitive table; verify an AAL1 (password-only) session is denied and an AAL2 (MFA-completed) session is allowed.
