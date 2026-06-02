# Next.js Caching Risks & CVE History

> **Category**: nextjs-security · **Stack**: Next.js · **OWASP/CWE**: OWASP A01:2021 Broken Access Control · OWASP A05:2021 Security Misconfiguration · CWE-525 (Information Exposure Through Browser Caching) · CWE-639 (Authorization Bypass Through User-Controlled Key) · CVE-2024-46982 · **Severity**: High · **Investing-relevance**: Public scan dashboards are heavily cached at the Cloudflare/Next.js layer — a poisoned cache entry could serve stale or attacker-crafted content to every visitor of a shared `scan_runs` page.

## Profile

### What It Is

Next.js ships an aggressive, multi-layer caching system: the **Full Route Cache** (rendered HTML/RSC payloads on the server), the **Data Cache** (`fetch()` results), the **Router Cache** (client-side), and `Cache-Control` headers it emits for CDNs. This is fantastic for performance and the single biggest source of subtle, high-impact security bugs in the framework's history.

**Cache poisoning** is the core risk: an attacker manipulates a request so that a *malicious or unintended* response gets stored under a cache key that *other users* will hit. Because Next.js (and the CDN in front of it) keys cache entries on the URL — and historically failed to incorporate certain request-influencing headers or internal request shapes into that key — a crafted request can cause one poisoned entry to be served to thousands of victims. Variants range from stored XSS (CVE-2024-46982) to denial of service via a cached error page (CVE-2025-49826).

This file covers Next.js caching threats, the verified 2024–2025 CVE history around them, and — equally important — the **upgrade and advisory-tracking hygiene** that keeps you ahead of the next one. Next.js is a fast-moving framework; security here is as much about *operational discipline* (pinning, patching, watching advisories) as about code.

### Why It Matters (impact / blast radius)

- **One request, many victims.** Cache poisoning is a force multiplier. A single crafted request poisons a shared entry; every subsequent visitor to that URL gets the bad response until the TTL expires or the cache is purged.
- **Stored XSS at scale.** CVE-2024-46982 turned SSR cache poisoning into *stored* XSS — the injected script persists in the cache and runs in every victim's browser, with full access to their session.
- **Denial of service.** CVE-2025-49826 let an attacker get a `204 No Content` cached for a page, so legitimate users received empty responses. Cheap to trigger, broad in effect.
- **Trust-boundary confusion on the edge.** When a CDN (Cloudflare, Vercel) caches in front of Next.js, the question "who owns the cache key?" is split across two systems. Mismatched keying assumptions between them are where poisoning lives.
- **It's silent.** A poisoned page returns 200 and looks normal to logs. You often discover it from user reports, not alerts.

### Where It Appears (affected stacks/components)

- **Pages Router SSR** — the original CVE-2024-46982 and the follow-up race condition (CVE-2025-32421) are Pages-Router-specific, exploiting internal markers like `__nextDataReq` and the `x-now-route-matches` / `x-middleware-prefetch` headers.
- **App Router** — generally *not* affected by the Pages-Router poisoning CVEs, but still uses the Full Route Cache and Data Cache, and is exposed to the cross-router DoS CVE-2025-49826 (cached 204).
- **Self-hosted `next start` / `output: 'standalone'`** — highest residual risk, because there is no platform edge stripping malicious internal headers and you own the CDN keying.
- **CDN-fronted deployments** (Cloudflare Pages/Workers, Vercel, Netlify) — the interaction between the CDN cache and Next.js's own cache is the critical surface. Vercel-hosted apps were noted as unaffected by CVE-2024-46982 due to edge handling, but do not generalize that to other CDNs.

For the *investing* project: Next.js 15 (App Router) runs on **Cloudflare Pages**. App Router avoids the Pages-Router poisoning CVEs, but public, cacheable pages (a shared `scan_runs` view served when `is_public=true`) are exactly the kind of high-fan-out, heavily-cached surface where any future poisoning bug would have maximum blast radius. Pin Next.js `>= 15.1.8` (clears the cached-204 DoS), and ensure user-specific data is *never* placed on a route that can be cached and served to anonymous visitors.

### Key References (OWASP/CWE/CVE IDs)

- **CVE-2024-46982** — Pages-Router SSR cache poisoning → stored XSS. CVSS 7.5. CWE-639 / CWE-525. Affected `13.5.1`–`14.2.9`; fixed **13.5.7 / 14.2.10**. App Router and Vercel-hosted unaffected.
- **CVE-2025-32421** — Race-condition cache poisoning (`__nextDataReq` + `x-now-route-matches`) that bypasses the CVE-2024-46982 patch. CVSS ~3.7, Pages Router. Fixed **14.2.24 / 15.1.6**.
- **CVE-2025-49826** — Cache-poisoning DoS via a cached HTTP `204`. CVSS 7.5. Affected `15.0.4-canary.51`–`<15.1.8`; fixed **15.1.8**.
- **OWASP Top 10:2021** — **A01** Broken Access Control, **A05** Security Misconfiguration. (OWASP Top 10:2025 is **RC1, Nov 2025 — not yet final**; expect A01 Broken Access Control and A02 Security Misconfiguration to remain the relevant categories.)
- **CWE-525** Information Exposure Through Browser Caching · **CWE-639** Authorization Bypass Through User-Controlled Key.

## Attack Surface & Techniques

### Attack Vectors

1. **Header-driven cache poisoning.** Send a request with an internal/unkeyed header (`x-middleware-prefetch`, `x-now-route-matches`, `__nextDataReq` marker) that changes Next.js's response *without* changing the cache key. The altered response gets stored for the normal URL and served to everyone.
2. **Stored XSS via poisoned SSR (CVE-2024-46982).** Trick the server into rendering a response that reflects attacker input as the *data* payload, then get that payload cached. Subsequent visitors execute the injected script.
3. **Race-condition poisoning (CVE-2025-32421).** Exploit a timing window in how Pages Router resolves `__nextDataReq` so a data response is cached under a page URL — bypassing the original 2024 patch.
4. **Cached-error DoS (CVE-2025-49826).** Force a `204 No Content` (or other empty/error response) into the cache for a real page, denying content to all users until the entry expires.
5. **Cache-key gaps for auth'd content.** A page that varies by cookie/session but is served with a cacheable `Cache-Control` (and no `Vary` / no `private`) can leak one user's rendered page to the next — classic CWE-525.
6. **CDN/Next.js keying mismatch.** The CDN strips or ignores a header that Next.js used to vary its response; the two disagree on the key, and the wrong variant is cached.

### Exploit mechanics (illustrative)

```bash
# BAD outcome (CVE-2024-46982 class): a crafted request with an internal
# header that does NOT enter the cache key causes a poisoned SSR response
# to be stored for the normal URL and served to every later visitor.
curl -i 'https://victim.example.com/product/42' \
  -H 'x-middleware-prefetch: 1' \
  -H 'x-now-route-matches: 1'
# Next.js renders a variant response; CDN/Next caches it under /product/42.
# Victims requesting /product/42 normally now receive the poisoned entry.
```

The exact trigger header/marker differs per CVE; the invariant is the same: **a request input changes the response but not the cache key.** Patches fix this either by excluding the response from caching or by folding the relevant input into the key.

### Real-World Examples / CVEs

- **CVE-2024-46982 (cache poisoning → stored XSS).** The flagship example. Affected `13.5.1`–`14.2.9`; **fixed in 13.5.7 / 14.2.10.** Pages Router only; App Router and Vercel-hosted deployments were unaffected. Demonstrated that a CDN-cacheable SSR response could carry an XSS payload to all subsequent visitors.
- **CVE-2025-32421 (race-condition cache poisoning).** A follow-up that **bypassed the 2024-46982 patch** via a race on `__nextDataReq` and `x-now-route-matches`. Lower severity (CVSS ~3.7) but a clear lesson: a single patch rarely closes an entire bug class. **Fixed in 14.2.24 / 15.1.6.**
- **CVE-2025-49826 (cached-204 DoS).** A poisoned `204 No Content` cached for a real route denied content to users. CVSS 7.5. Affected `15.0.4-canary.51`–`<15.1.8`; **fixed in 15.1.8.**
- **Adjacent — CVE-2025-29927 (middleware auth bypass).** Not a cache bug, but relevant because the bypassed middleware often *sets* `Cache-Control`/security headers; skipping it can change caching behavior. Fixed **12.3.5 / 13.5.9 / 14.2.25 / 15.2.3**. See `16-nextjs-middleware-authz`.
- **Adjacent — CVE-2024-34351 (Server Actions SSRF) and CVE-2025-57822 (middleware SSRF).** Self-hosted-relevant header-trust bugs fixed in **14.1.1** and **14.2.32 / 15.4.7** respectively; reinforce the same theme of trusting request-controlled headers.

> Verify every id/version before acting: cross-check against the GitHub Advisory Database (`github.com/advisories`) and NVD. Versions above are from advisories; CVSS vectors may differ slightly from your scanner's.

### Threat Model (who, what, severity)

- **Who:** Unauthenticated remote attackers (poisoning needs no account); opportunistic scanners replaying known Next.js CVE payloads; in DoS cases, low-skill actors.
- **What they want:** Mass stored XSS (session/credential theft of all visitors), defacement, denial of service, or leaking one user's content to another.
- **Severity:** **High** for the stored-XSS poisoning class (broad, persistent, unauthenticated). High for DoS on a revenue/availability-critical page. Lower for the race-condition variant but still a patch-required bypass.
- **Likelihood:** High if you run an affected version with a CDN in front and any user-influenced rendering; these CVEs have public details and are trivially scriptable.

## Mitigations

### Primary Defenses

- [ ] **Upgrade to a patched, supported minor.** Minimum baselines from the verified history: `>= 14.2.10` or `>= 13.5.7` (CVE-2024-46982), `>= 14.2.24` / `>= 15.1.6` (CVE-2025-32421), `>= 15.1.8` (CVE-2025-49826). On 15.x, staying on a recent patch (e.g. `15.2.3+`, which also clears CVE-2025-29927) covers all of the above.
- [ ] **Pin an exact Next.js version** in `package.json` (no `^`) and commit the lockfile, so deploys are reproducible and upgrades are deliberate, reviewed events.
- [ ] **Never serve user-specific content from a cacheable route.** Mark per-user/auth'd responses `Cache-Control: private, no-store` (or use dynamic rendering) so they can't be shared (CWE-525).
- [ ] **Strip internal Next.js headers at the edge.** Drop `x-middleware-subrequest`, `x-middleware-prefetch`, `x-now-route-matches`, and stray `__nextDataReq` markers from inbound external requests at your WAF/proxy/CDN.
- [ ] **Make the CDN and Next.js agree on the cache key.** Ensure the CDN respects `Vary` and does not cache responses Next.js intended as private; align keying explicitly.
- [ ] **Subscribe to advisories.** Watch the GitHub Advisory Database for `next`, enable Dependabot/Renovate, and read the Next.js security blog. Triage new advisories within days, not months.

### Secure Code Patterns

Do not place user data on a route that can be publicly cached:

```typescript
// BAD: a route that varies by user but is served cacheable.
// A CDN/Next cache can serve user A's rendered page to user B (CWE-525).
export const revalidate = 3600; // cached for everyone
export default async function AccountPage() {
  const user = await getCurrentUser();           // per-user data
  return <Dashboard portfolio={user.portfolio} />; // now potentially shared!
}
```

```typescript
// GOOD: force dynamic rendering and mark the response uncacheable.
import { headers } from 'next/headers';

export const dynamic = 'force-dynamic'; // never enters the Full Route Cache
export const revalidate = 0;

export default async function AccountPage() {
  await headers(); // opts the route into dynamic rendering
  const user = await getCurrentUser();
  return <Dashboard portfolio={user.portfolio} />;
}
```

Be explicit about which `fetch()` results are cached, and key dynamic data correctly:

```typescript
// BAD: caches a per-user API response under a shared Data Cache entry.
const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/me`); // default caching

// GOOD: opt user-specific fetches out of the Data Cache.
const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/me`, {
  cache: 'no-store',
});

// GOOD: public, shared data can be cached and revalidated intentionally.
const scans = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/scans/public`, {
  next: { revalidate: 300, tags: ['public-scans'] },
});
```

Strip internal headers and pin versions operationally:

```typescript
// GOOD: at the edge (Cloudflare Worker / proxy), drop internal Next.js
// headers from EXTERNAL requests before they reach the origin.
const INTERNAL = [
  'x-middleware-subrequest',
  'x-middleware-prefetch',
  'x-now-route-matches',
];
for (const h of INTERNAL) request.headers.delete(h);
```

```jsonc
// GOOD: package.json — pin an exact, patched version (no caret).
{
  "dependencies": {
    "next": "15.2.3"
  }
}
```

### Defense in Depth

- **Strong CSP** (`11-security-headers-csp`) blunts a poisoned-XSS payload even if poisoning succeeds — a strict `script-src` with nonces stops injected inline scripts from executing.
- **Authorization in the data layer**, not the render layer: enforce access in the Data Access Layer / Supabase RLS (`28-supabase-rls`) so a cached page can never leak data the viewer wasn't authorized to fetch in the first place.
- **`server-only` and the Taint API.** Mark server modules with the `server-only` package; for sensitive objects, React's `experimental_taintObjectReference` / `experimental_taintUniqueValue` (enabled via `experimental.taint: true`) make accidental client/cache exposure throw. Defensive only — not a primary control.
- **Short, intentional TTLs.** Smaller cache windows shrink the time a poisoned entry can be served and the cost of a manual purge.
- **Edge WAF rules** to reject requests carrying internal Next.js headers from the public internet.

### Detection & Monitoring

- **Dependency scanning in CI:** `npm audit`, `osv-scanner`, Dependabot, and Renovate. Fail the build on known Next.js advisories. See `40-dependency-scanning` and `52-securing-vibecoded-checklist`.
- **Cache-anomaly alerts:** monitor CDN cache-hit ratios and watch for spikes of empty/`204` responses on content routes (a cached-204 DoS signature).
- **Response integrity checks:** synthetic monitors that fetch key public pages and assert expected content/headers catch a poisoned or defaced cache entry.
- **Log internal-header arrivals:** alert when `x-middleware-subrequest` / `x-now-route-matches` appear on external requests — that's reconnaissance or active exploitation.
- **Track your running version:** surface the deployed Next.js version (build metadata) so you can instantly answer "are we vulnerable to advisory X?"

## How to Apply

### Decision Checklist

- Are we on a Next.js version at/above every patched baseline in the CVE table above? If not, **upgrade first**.
- Is the version **pinned exactly** with a committed lockfile?
- Does any cacheable route render **user-specific** content? If yes, force it dynamic / `no-store`.
- Are internal Next.js headers **stripped at the edge** for external requests?
- Do the **CDN and Next.js agree** on what is private vs. shareable, and on `Vary`?
- Is there a **CSP** that would contain an XSS payload if poisoning still occurred?
- Is **authorization enforced in the data layer** (RLS/DAL), independent of caching and middleware?
- Are we **subscribed to Next.js advisories** with automated dependency PRs and a triage SLA?

### Common Mistakes

1. **Treating caching as purely a performance concern.** It is a security boundary; per-user data on a shared cache key is a data leak (CWE-525).
2. **Using `^next` and an unpinned lockfile**, then being unable to tell which version (and which CVEs) production actually runs.
3. **Assuming "we're on a CDN, so we're fine."** A CDN that disagrees with Next.js on keying *causes* poisoning; only Vercel-specific mitigations were noted for CVE-2024-46982 — don't generalize them to Cloudflare/others.
4. **Patching one CVE and stopping.** CVE-2025-32421 specifically bypassed the CVE-2024-46982 fix; the *class* outlives any single patch.
5. **Relying on middleware to set `Cache-Control`** while middleware can be skipped (CVE-2025-29927) — set caching policy at a layer that can't be bypassed.
6. **Caching authenticated pages without `private`/`no-store`**, leaking one session's render to the next visitor.
7. **Ignoring canary/version ranges.** CVE-2025-49826 affected specific 15.x pre-releases; running canaries in production without tracking advisories is a trap.

### Integration with Other Topics

- **`15-nextjs-threat-model`** — situates caching within the overall Next.js attack surface.
- **`16-nextjs-middleware-authz`** — CVE-2025-29927 and why authz must not live (only) in middleware; bypassed middleware changes caching/headers.
- **`11-security-headers-csp`** — CSP as the containment layer for poisoned-XSS payloads; correct `Cache-Control`/`Vary`.
- **`28-supabase-rls`** — enforce access in the database so cached pages can't leak unauthorized data.
- **`40-dependency-scanning`** / **`42-secrets-supply-chain`** — automated advisory tracking, pinning, and lockfile discipline.
- **`43-cloudflare-edge-security`** (cloud-edge panel) — edge WAF rules to strip internal headers and align CDN keying.
- **`52-securing-vibecoded-checklist`** — the pre-ship checklist that should include "Next.js on a patched, pinned version."

## Resources

### Essential Reading

- Next.js Security blog: *How to Think About Security in Next.js* — `nextjs.org/blog/security-nextjs-server-components-actions`.
- Next.js Caching docs (Full Route Cache, Data Cache, Router Cache) — `nextjs.org/docs/app/building-your-application/caching`.
- OWASP Top 10:2021 — A01 Broken Access Control, A05 Security Misconfiguration. OWASP Top 10:2025 (RC1) — `owasp.org/Top10/2025/`.
- CWE-525 (Browser Caching) and CWE-639 (Authorization Bypass Through User-Controlled Key).

### Online Resources

- GitHub Advisory Database — search `next`: `github.com/advisories`. Key entries: GHSA-gp8f-8m3g-qvj9 (CVE-2024-46982).
- NVD — `nvd.nist.gov/vuln/detail/CVE-2024-46982`, `.../CVE-2025-49826`, `.../CVE-2025-32421`.
- Next.js taint config — `nextjs.org/docs/app/api-reference/config/next-config-js/taint`.
- Dependabot / Renovate docs for automated Next.js patch PRs.

### Practice Exercises

1. **Spot the leak.** Take a page rendering per-user portfolio data with `export const revalidate = 3600`. Reproduce the cross-user leak locally, then fix it with `force-dynamic` / `no-store` and confirm with response headers.
2. **Version audit.** From a `package.json` + lockfile, determine the exact Next.js version and list which of the CVEs in this file it is (or isn't) vulnerable to. Decide the minimum safe upgrade target.
3. **Edge header stripping.** Write a Cloudflare Worker (or middleware-adjacent proxy) snippet that deletes `x-middleware-subrequest`, `x-middleware-prefetch`, and `x-now-route-matches` from external requests, and add a test asserting they don't reach the origin.
4. **Advisory drill.** Set up Dependabot/Renovate on a sample repo, open a known-vulnerable Next.js version, and verify an automated PR is raised; practice triaging and merging it within an SLA.
5. **Cache-anomaly alert.** Design a synthetic monitor that fetches a public page and alerts on unexpected `204`s or changed body hashes (a poisoning/DoS signature).
