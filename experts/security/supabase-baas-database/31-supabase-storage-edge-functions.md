# Supabase Storage & Edge Functions Security

> **Category**: supabase-baas-database · **Stack**: Supabase · **OWASP/CWE**: OWASP Top 10:2025 A01 Broken Access Control / A02 Security Misconfiguration, CWE-863 (Incorrect Authorization), CWE-862 (Missing Authorization), CWE-285 (Improper Authorization), CWE-434 (Unrestricted Upload) · **Severity**: Critical · **Investing-relevance**: A public bucket or an Edge Function that ships the `service_role`/`sb_secret_...` key (which bypasses RLS) turns "upload an avatar" or "run a serverless webhook" into read/write over the entire database — leaking `scan_runs`, `picks`, and `user_profiles` and clobbering portfolio data.

## Profile

### What It Is

Supabase Storage and Edge Functions are two surfaces where the same two failures keep recurring: **a privileged key escaping to a place an attacker can reach**, and **an object/endpoint that is reachable without the authorization you assumed was there**.

**Supabase Storage** stores files in buckets backed by S3-compatible object storage, but every object is also a *row* in the `storage.objects` table — so access is governed by Postgres **Row-Level Security (RLS)** exactly like any other table. A **public bucket** serves objects to anyone with the URL (no auth, no policy check); a **private bucket** requires either an RLS-passing request or a server-issued **signed URL**. The bug class is treating "private bucket" as a synonym for "secure" while writing no `storage.objects` policy, or making a bucket public for convenience and leaking a guessable key namespace.

**Edge Functions** are Deno-based serverless functions deployed to Supabase's edge. They receive the caller's JWT in the `Authorization` header, hold their own **secrets** (set via the dashboard/CLI, injected as environment variables), and very often instantiate a Supabase client with the **`service_role`** key — which **bypasses RLS entirely**. The bug class is: assuming the platform authorizes the function for you (it does not enforce your app's authZ), echoing or leaking the service-role key, missing/misconfigured CORS, and trusting the request body without validation.

The throughline with the rest of this panel: **the publishable/`anon` (now `sb_publishable_...`) key is browser-safe and RLS-bound; the `service_role` (now `sb_secret_...`) key is RLS-bypassing and server-only.** Storage RLS and Edge Function authZ are where that distinction is most often blurred.

### Why It Matters (impact / blast radius)

- **Full-database compromise via a leaked secret key.** The `service_role` / `sb_secret_...` key bypasses RLS. If it ends up in a public bucket, a client bundle, a logged request, or an Edge Function that reflects its env, an attacker can read and write **every** table — in the investing stack, dump `user_profiles`, flip `scan_runs.is_public`, or overwrite `picks`.
- **Cross-tenant file access via missing Storage RLS or a public bucket.** Without a `storage.objects` policy (or with a careless public bucket) any authenticated — or anonymous — caller can list and download objects under another user's prefix. Guessable keys (`avatars/1.png`, `invoices/<seq>.pdf`) make enumeration trivial.
- **Unauthenticated function invocation.** Edge Functions are publicly addressable. If the function does not verify the caller (and does its own authZ), anyone on the internet can trigger it — write rows, send emails, burn quota, or pivot using the function's elevated client.
- **CORS-enabled credential theft / CSRF-style abuse.** A reflected or `*` CORS origin combined with `Access-Control-Allow-Credentials` lets a malicious site read responses or drive authenticated calls from a victim's browser.
- **Stored XSS / content smuggling from uploads.** A public bucket serving an attacker-uploaded `.svg`/`.html` with a sniffable content-type runs script in whatever origin loads it (see 14-file-upload-path-traversal).
- **Durable blast radius.** A leaked key works until rotated; a public object stays public; a missing policy is exploitable on every request. These are standing exposures, not one-shot bugs.

### Where It Appears (affected stacks/components)

- **Storage buckets**: avatar/document/CSV uploads, generated reports/exports, public assets. Public-vs-private choice, `storage.objects` policies, and signed-URL issuance.
- **Edge Functions**: webhooks (Stripe, GitHub), scheduled jobs, AI/LLM proxies, admin actions, anything needing a server secret or service-role write. Secrets, CORS, and `verify_jwt`/authZ config.
- **The S3-compatible path**: third-party tools and CI using S3 keys against the storage endpoint.
- **Investing stack analog**: the project runs its writes through **Cloudflare Workers + Hono** using the **Supabase `service_role` key** (RLS-bypassing) behind bearer tokens (`FULLSCAN_SECRET`, `GEOMONITOR_TOKEN`) with a timing-safe compare and an env-driven CORS allow-list — the *same* threat model as a Supabase Edge Function: privileged key + public endpoint + you-own-the-authZ. (Notably there is **no rate limiting** on those POST endpoints.)

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10:2025 A01 — Broken Access Control** (missing/weak Storage RLS, unauthenticated function calls) and **A02 — Security Misconfiguration** (public buckets, over-exposed/leaked keys, permissive CORS).
- **CWE-863** Incorrect Authorization · **CWE-862** Missing Authorization · **CWE-285** Improper Authorization — the access-control core of this topic.
- **CWE-434** Unrestricted Upload of File with Dangerous Type — the upload-validation half.
- **CWE-942** Permissive Cross-domain Policy with Untrusted Domains — the CORS half.
- **CVE-2025-48757** (illustrative; see below) — CVSS 9.3 Critical, CWE-863: missing RLS in AI-generated apps allowed unauthenticated read/write to arbitrary tables.

## Attack Surface & Techniques

### Attack Vectors

1. **Service-role / secret-key exposure.** Key committed to git, bundled into the client, set as a `NEXT_PUBLIC_*` env, returned/logged by an Edge Function, or stored in a public bucket. Anyone holding it bypasses RLS on the whole project. (Supabase auto-revokes `sb_secret_...` keys detected in public GitHub and rejects them in browsers with HTTP 401 — a backstop, not a control to rely on.)
2. **Public bucket + guessable keys.** Bucket set public "to make images load"; object keys are sequential or user-id-derived, so an attacker enumerates and downloads everyone's files with no auth.
3. **Missing `storage.objects` policy on a private bucket.** With no SELECT/INSERT/UPDATE/DELETE policy (and standing grants), the bucket behaves more permissively than intended for the bound role, or the app falls back to service-role and stops checking ownership.
4. **Unauthenticated/under-authorized function.** `verify_jwt` disabled (or the function never re-derives the user from the JWT) so it runs for anonymous callers, or it trusts a `user_id` from the request body instead of `auth.uid()`.
5. **Confused-deputy via service-role in a function.** The function authenticates the *caller* but then performs writes with the service-role client using attacker-supplied identifiers — an authenticated low-priv user drives privileged writes for arbitrary rows.
6. **Permissive CORS.** `Access-Control-Allow-Origin: *` (or reflecting `Origin`) plus `Allow-Credentials: true`; malicious origins read responses or drive authenticated requests.
7. **Unvalidated upload / request body.** No magic-byte check, no size cap, trusting client `Content-Type` and filename (CWE-434); unvalidated JSON body into a service-role write.
8. **Signed-URL misuse.** Over-long TTLs, signing a path the *client* chose, or signing with the service-role client without an ownership check — a signed URL is a bearer capability for exactly that object.
9. **Metadata/RPC over-exposure.** Historically the OpenAPI spec was reachable via the `anon` key, easing schema discovery; Supabase removed `anon`-key OpenAPI access in a 2025 changelog, but over-exposed RPCs and an over-broad `public` schema still aid enumeration.

### Real-World Examples / CVEs

- **CVE-2025-48757** — **CVSS 3.1 9.3 Critical, CWE-863 (Incorrect Authorization).** Insufficient/missing RLS in **Lovable** (AI-generated apps) through 2025-04-15 allowed **unauthenticated read and write to arbitrary tables** in the underlying Supabase project. It is **vendor-disputed** and is a flaw in *AI-generated application code that omitted RLS*, **not** a vulnerability in Supabase's platform. I cite it as the canonical example of the **missing-RLS / public-by-default** class that dominates Storage and Edge Function incidents: the same root cause (no policy, or a privileged key reachable client-side) applies directly to `storage.objects` and to functions that skip authZ. The fix is to generate and enforce RLS (and to keep secret keys server-side).
- **No verifiable PostgREST RLS-bypass CVE exists.** A circulating blog claim attributes an RLS bypass to "CVE-2022-35912" — that ID is a **Grails RCE**, not PostgREST. PostgREST's GitHub Security Advisories page lists no published advisories. Treat any "PostgREST/Supabase RLS-bypass CVE" as unconfirmed and do not cite it.

> I cite only CVEs I am confident are real. The dominant risk on these surfaces is **misconfiguration and key handling**, not a single CVE — the class-level mitigations below protect you regardless of any advisory.

### Threat Model (who, what, severity)

- **Who** — anyone who can reach a function URL or a bucket URL (often the entire internet), plus any low-privilege authenticated user. No special position is needed: these endpoints are public by design.
- **What they need** — one of: a leaked secret key, a public bucket with guessable keys, a function that doesn't enforce your authZ, a missing `storage.objects` policy, or permissive CORS.
- **Severity** — **Critical** when a service-role/`sb_secret_...` key leaks or a function performs privileged writes without authZ (full read/write of the database). **High** for cross-tenant file read via missing Storage RLS or a public bucket. **High** for unauthenticated function invocation with side effects.

## Mitigations

### Primary Defenses

- [ ] **Keep secret keys server-only.** The `service_role` / `sb_secret_...` key lives only in Edge Function secrets / server env — **never** in client code, `NEXT_PUBLIC_*`, git, logs, or a bucket. Prefer the **new `sb_secret_...` format**: scoped, individually rotatable, browser-rejected, and auto-revoked if leaked publicly.
- [ ] **Default to private buckets + short-lived signed URLs.** Make a bucket public only for genuinely public, non-sensitive assets. For everything user-owned, use a private bucket and issue time-limited `createSignedUrl` / `createSignedUploadUrl` from the server.
- [ ] **Write `storage.objects` RLS policies keyed on `bucket_id` and path.** Scope SELECT/INSERT/UPDATE/DELETE to the owner's prefix using `storage.foldername(name)`; set `TO authenticated`/`TO anon` explicitly and use both `USING` and `WITH CHECK`.
- [ ] **Re-derive the user inside every Edge Function.** Verify the JWT and read `auth.uid()` server-side; **never** trust a `user_id`/role from the request body. Keep `verify_jwt` enabled unless the endpoint is intentionally public (e.g., a signature-verified webhook).
- [ ] **Do authZ in the function even when using service-role.** If you must use the RLS-bypassing client, perform the ownership/role check explicitly before every privileged read/write — the service-role client will happily touch any row.
- [ ] **Use a strict CORS allow-list.** Echo only known origins from an allow-list (never `*` with credentials); set minimal methods/headers; handle `OPTIONS` preflight explicitly.
- [ ] **Validate uploads and request bodies.** Cap size, sniff real type by magic bytes (not extension/`Content-Type`), generate the storage key server-side, and validate JSON bodies with a schema (Zod/Valibot) before any write.
- [ ] **Rotate keys and prefer asymmetric JWT signing keys** (e.g. ECC/RSA) so JWTs verify locally and keys rotate with zero downtime.

### Secure Code Patterns

**Bucket privacy + signed URLs** — public bucket vs. private bucket with server-issued, server-chosen-key signed URLs:

```typescript
// BAD: public bucket + client-chosen, guessable key. Anyone can enumerate.
const key = `invoices/${invoiceId}.pdf`;              // sequential, public
await supabase.storage.from("invoices").upload(key, file); // public bucket
const url = supabase.storage.from("invoices").getPublicUrl(key).data.publicUrl;
```

```typescript
// GOOD: private bucket; SERVER chooses the key and issues a short-lived signed URL.
import { createClient } from "@supabase/supabase-js";

const admin = createClient(SUPABASE_URL, SB_SECRET_KEY); // service-role, server-only

// upload: server picks an unguessable, owner-scoped key
const key = `invoices/${user.id}/${crypto.randomUUID()}.pdf`;
const { data: up } = await admin
  .storage.from("invoices")
  .createSignedUploadUrl(key);          // expires quickly, bound to this key

// download: re-check ownership, then sign for a short TTL
if (invoice.owner_id !== user.id) throw new Error("forbidden");
const { data: dl } = await admin
  .storage.from("invoices")
  .createSignedUrl(key, 60);            // 60s, single object
```

**`storage.objects` RLS** — scope objects to the owner's path prefix:

```sql
-- BAD: no policy at all on a private bucket, app then falls back to service-role
--      for reads and stops checking who owns the object. Cross-tenant by omission.

-- GOOD: per-owner-prefix policy; both USING and WITH CHECK; explicit role.
create policy "own-folder-read"
on storage.objects for select
to authenticated
using (
  bucket_id = 'invoices'
  and (storage.foldername(name))[1] = (select auth.uid())::text
);

create policy "own-folder-write"
on storage.objects for insert
to authenticated
with check (
  bucket_id = 'invoices'
  and (storage.foldername(name))[1] = (select auth.uid())::text
);
-- Note: wrap auth.uid() as (select auth.uid()) so Postgres caches it per
-- statement (lint 0003_auth_rls_initplan); index the owning column on heavy buckets.
```

**Edge Function authorization** — trust the JWT, not the body; do authZ before service-role writes:

```typescript
// BAD: verify_jwt off (or ignored); user_id comes from the body; service-role write.
Deno.serve(async (req) => {
  const { user_id, amount } = await req.json();        // attacker controls user_id
  const admin = createClient(SUPABASE_URL, Deno.env.get("SB_SECRET_KEY")!);
  await admin.from("ledger").insert({ user_id, amount }); // RLS bypassed, any user
  return new Response("ok");
});
```

```typescript
// GOOD: derive the caller from the JWT, validate the body, then act as that user.
import { createClient } from "jsr:@supabase/supabase-js@2";
import { z } from "npm:zod";

const Body = z.object({ amount: z.number().int().positive().max(1_000_000) });

Deno.serve(async (req) => {
  const auth = req.headers.get("Authorization") ?? "";
  if (!auth.startsWith("Bearer ")) return new Response("unauthorized", { status: 401 });

  // RLS-bound client that carries the CALLER's JWT — writes are authorized by RLS.
  const supabase = createClient(
    Deno.env.get("SUPABASE_URL")!,
    Deno.env.get("SUPABASE_ANON_KEY")!,            // publishable/anon, NOT service-role
    { global: { headers: { Authorization: auth } } },
  );

  const { data: { user }, error } = await supabase.auth.getUser(); // revalidates token
  if (error || !user) return new Response("unauthorized", { status: 401 });

  const parsed = Body.safeParse(await req.json());
  if (!parsed.success) return new Response("bad request", { status: 400 });

  // user_id is the AUTHENTICATED user; RLS still enforces row ownership.
  const { error: insErr } = await supabase
    .from("ledger")
    .insert({ user_id: user.id, amount: parsed.data.amount });
  if (insErr) return new Response("forbidden", { status: 403 });

  return new Response(JSON.stringify({ ok: true }), {
    headers: { "Content-Type": "application/json" },
  });
});
```

**CORS** — allow-list, not wildcard; explicit preflight:

```typescript
// BAD: reflects any origin AND allows credentials — any site can drive auth'd calls.
const headers = {
  "Access-Control-Allow-Origin": req.headers.get("Origin") ?? "*",
  "Access-Control-Allow-Credentials": "true",
};
```

```typescript
// GOOD: allow-list check; only echo a known origin; minimal methods/headers.
const ALLOWED = new Set([
  "https://app.example.com",
  "https://stockpickers.app",
]);
function corsHeaders(origin: string | null) {
  const allow = origin && ALLOWED.has(origin) ? origin : "";
  return {
    "Access-Control-Allow-Origin": allow,
    "Vary": "Origin",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "authorization, content-type",
  };
}
Deno.serve((req) => {
  const cors = corsHeaders(req.headers.get("Origin"));
  if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });
  // ... handle request, spreading `cors` into the response headers ...
  return new Response("ok", { headers: cors });
});
```

**Signature-verified public webhook** — when `verify_jwt` is intentionally off (no Supabase JWT), authenticate the *sender* instead:

```typescript
// GOOD: a Stripe-style webhook can't carry a Supabase JWT, so verify the
// provider signature (timing-safe) before doing anything. Never just trust the body.
const sig = req.headers.get("stripe-signature") ?? "";
const event = await stripe.webhooks.constructEventAsync(
  await req.text(), sig, Deno.env.get("STRIPE_WEBHOOK_SECRET")!,
); // throws on bad/forged signature
```

### Defense in Depth

- **Network/edge guards.** Put functions behind WAF/rate limits where possible; Supabase Edge Functions and the investing Workers endpoints both benefit from per-IP/per-token rate limiting (the investing POST endpoints currently have **none** — add it). Cap request body size at the edge.
- **Schema hygiene under the API.** Enable RLS on every exposed table, `REVOKE` default grants from `anon`/`authenticated`, and prefer a dedicated exposed schema (e.g. `api`) over `public` so a forgotten table isn't silently reachable (see 28-supabase-rls / 32-postgres-security).
- **Re-encode and scan uploads.** Strip polyglot/EXIF payloads by re-encoding images server-side; AV-scan in a quarantine prefix before serving; serve user content with `X-Content-Type-Options: nosniff` and `Content-Disposition: attachment` for non-renderable types (see 14-file-upload-path-traversal, 11-security-headers-csp).
- **Least-privilege keys.** Use scoped `sb_secret_...` keys per function/integration so one leak is contained and individually rotatable; don't share one omnipotent key everywhere.
- **No secret echoing.** Functions must never return env, headers, or stack traces verbatim; gate verbose errors behind a server-only debug flag.

### Detection & Monitoring

- **Run the Supabase Security Advisor** (lints) and the **one-click RLS audit** regularly: it flags tables (including the storage path) with RLS off or no policy, and mutable function search paths.
- **Watch for leaked-key revocations** in the dashboard/audit log — an `sb_secret_...` auto-revocation means the key was found public; rotate and hunt the leak.
- **Alert on anonymous Edge Function invocations** and on functions instantiating the service-role client; log the derived `auth.uid()` per privileged write so confused-deputy patterns are visible.
- **Monitor Storage access logs** for cross-prefix reads, public-bucket toggles, and bursts of signed-URL issuance.
- **Secret scanning in CI** (gitleaks/trufflehog) plus GitHub push protection to catch `sb_secret_...`/`service_role` JWTs before they merge.
- **CORS regression test** — assert that an off-allow-list `Origin` receives no `Access-Control-Allow-Origin` and no credentials.

## How to Apply

### Decision Checklist

1. Is this bucket genuinely public and non-sensitive? If not, make it **private** and serve via short-lived signed URLs with **server-chosen** keys.
2. Does every private bucket have `storage.objects` policies scoping objects to the owner's prefix, with `USING` + `WITH CHECK` and an explicit role?
3. Does the Edge Function re-derive the caller from the JWT (`getUser()`) and run its **own** authZ — never trusting a body-supplied `user_id`/role?
4. If the function uses the service-role/`sb_secret_...` client, is there an explicit ownership/role check before every privileged operation?
5. Is the secret key **only** in server-side function secrets/env — absent from client code, `NEXT_PUBLIC_*`, git, logs, and buckets? Is it the rotatable `sb_secret_...` format?
6. Is CORS an **allow-list** (no `*` with credentials), with explicit preflight handling?
7. Are uploads size-capped, magic-byte-validated, and stored under server-generated keys? Are JSON bodies schema-validated?
8. Is there rate limiting on public functions/endpoints with side effects?
9. Have I run the Security Advisor / RLS audit after the latest schema or policy change?

### Common Mistakes

1. **Shipping the `service_role` key client-side** (in a bundle, `NEXT_PUBLIC_*`, or a public bucket) — instant full-database read/write. The single highest-severity mistake on this surface.
2. **Making a bucket public for convenience** with guessable keys, exposing every user's files to anonymous enumeration.
3. **Private bucket, no `storage.objects` policy** — then routing reads through the service-role client and forgetting the ownership check, so it's cross-tenant by omission.
4. **Trusting a `user_id`/role from the request body** instead of `auth.uid()` from the verified JWT — classic confused deputy with a service-role client.
5. **Disabling `verify_jwt` without adding an alternative sender check** (provider signature, shared secret), leaving the function open to the internet.
6. **`Access-Control-Allow-Origin: *` together with `Allow-Credentials: true`**, or reflecting any `Origin` — turns the browser into the attacker's proxy.
7. **Validating uploads by extension/`Content-Type` only** and keeping the client filename as the key (CWE-434, traversal); not capping size.
8. **Over-long or service-role-signed URLs** for client-chosen paths — a signed URL is a bearer token for that object; long TTLs and unchecked paths are leak amplifiers.
9. **No rate limiting** on public functions/webhooks — abuse, quota burn, and brute force go unthrottled (the investing POST endpoints today).
10. **Returning env/headers/stack traces** from a function, leaking secrets and schema.

### Integration with Other Topics

- **28-supabase-rls** — `storage.objects` is just another RLS-governed table; the wrapped-`auth.uid()` performance pattern, `TO authenticated`/`anon`, and `USING`/`WITH CHECK` rules apply identically here.
- **29-supabase-keys-and-roles** — the publishable/`sb_publishable_...` vs `service_role`/`sb_secret_...` distinction, leaked-key auto-revocation, and asymmetric JWT signing keys that this topic depends on.
- **32-postgres-security** — schema/grant hygiene (`REVOKE` from `anon`/`authenticated`, dedicated `api` schema, removed OpenAPI-over-`anon`) that backstops a forgotten Storage/table policy.
- **14-file-upload-path-traversal** — magic-byte validation, server-generated keys, signed URLs, `nosniff`, and re-encoding for the upload half of Storage security.
- **11-security-headers-csp** — `X-Content-Type-Options: nosniff`, `Content-Disposition`, and CSP for serving user content safely.
- **16-nextjs-middleware-authz** — `@supabase/ssr` session refresh and `getUser()` (never `getSession()`) server-side, mirroring the JWT re-derivation a function must do.
- **25-python-input-validation** — schema-validating function bodies and request payloads at the boundary, matching the investing API's Zod-validated, timing-safe-bearer POST endpoints.
- **43-cloudflare-workers-pages-security** — the same privileged-key-plus-public-endpoint model for Cloudflare Workers using the Supabase service-role key, plus edge rate limiting and CORS.
- **52-securing-vibecoded-checklist** — AI-generated functions and buckets routinely skip RLS, leak the service-role key, and use `*` CORS (cf. CVE-2025-48757); audit them explicitly against this checklist.

## Resources

### Essential Reading

- Supabase Storage — Access Control (RLS on `storage.objects`) — https://supabase.com/docs/guides/storage/security/access-control
- Supabase Storage — Signed URLs — https://supabase.com/docs/guides/storage/serving/downloads
- Supabase Edge Functions — Secrets / environment variables — https://supabase.com/docs/guides/functions/secrets
- Supabase Edge Functions — Auth (`verify_jwt`, deriving the user) — https://supabase.com/docs/guides/functions/auth
- Supabase — API keys (`sb_publishable_...` / `sb_secret_...`, legacy `anon`/`service_role`) — https://supabase.com/docs/guides/api/api-keys
- Supabase — Securing your API (RLS opt-in, grants, schema exposure) — https://supabase.com/docs/guides/api/securing-your-api
- OWASP Top 10:2025 — https://owasp.org/Top10/2025/

### Online Resources

- Supabase Edge Functions — CORS guide — https://supabase.com/docs/guides/functions/cors
- Supabase RLS performance & best practices (`(select auth.uid())`, indexing) — https://supabase.com/docs/guides/troubleshooting/rls-performance-and-best-practices-Z5Jjwv
- Supabase 2025 security retrospective (leaked-key revocation, advisors) — https://supabase.com/blog/supabase-security-2025-retro
- CVE-2025-48757 (missing RLS in AI-generated apps; CWE-863) — https://nvd.nist.gov/vuln/detail/CVE-2025-48757
- CWE-863 Incorrect Authorization — https://cwe.mitre.org/data/definitions/863.html · CWE-862 Missing Authorization — https://cwe.mitre.org/data/definitions/862.html
- MDN — CORS — https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS

### Practice Exercises

1. **Public-to-private migration** — start with a public bucket and sequential keys; enumerate another user's file. Switch to a private bucket, add a per-owner-prefix `storage.objects` policy, move to server-issued signed URLs with server-chosen keys, and confirm cross-tenant read now fails.
2. **Confused-deputy fix** — build an Edge Function that inserts using a body-supplied `user_id` with the service-role client; write a row as another user. Refactor to derive `auth.uid()` from the verified JWT and use the RLS-bound (anon) client, and confirm RLS blocks the cross-user write.
3. **CORS lockdown** — deploy a function with `Access-Control-Allow-Origin: *` + credentials; demonstrate a foreign origin reading the response. Replace it with an allow-list and verify an off-list `Origin` gets no ACAO header.
4. **Key-leak drill** — commit an `sb_secret_...` key to a throwaway public repo and observe auto-revocation; then rotate to a scoped `sb_secret_...` key and confirm browser requests are rejected with 401.
5. **Upload validation** — accept an avatar by extension only and upload a `.png` whose body is `<svg><script>`; serve it from a public bucket and trigger script. Add magic-byte validation, a size cap, a server-generated key, a private bucket, and `nosniff`, and confirm the payload is rejected and never executes.
