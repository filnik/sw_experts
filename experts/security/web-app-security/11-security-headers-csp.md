# Security Headers & CSP

> **Category**: web-app-security · **Stack**: Web · **OWASP/CWE**: OWASP Top 10:2025 A02 Security Misconfiguration, A05 Injection (XSS), CWE-79, CWE-693 (Protection Mechanism Failure), CWE-1021 (Improper Restriction of Rendered UI Layers / clickjacking), CWE-16 · **Severity**: High · **Investing-relevance**: A strict nonce-based CSP plus HSTS, `frame-ancestors 'none'`, and COOP on the Next.js dashboard turns most stored/DOM-XSS sinks into non-events and prevents clickjacking of the Supabase-authenticated UI — cheap, edge-deployable defense in depth for a small team.

## Profile

### What It Is

Security response headers are a set of HTTP headers that instruct the browser to enforce additional security constraints on a page: which scripts may run (Content-Security-Policy), whether the site may be framed (`frame-ancestors` / X-Frame-Options), whether HTTPS is mandatory (Strict-Transport-Security), how MIME types are handled (X-Content-Type-Options), how much referrer data leaks (Referrer-Policy), which powerful browser features are allowed (Permissions-Policy), and how the page is isolated from cross-origin documents (COOP/COEP).

They are **not** a primary defense — they are a defense-in-depth layer that reduces the blast radius of bugs you missed. CSP in particular is the most important: a well-built **CSP Level 3** policy (nonces + `strict-dynamic`) neutralizes the *exploitation* of most XSS bugs even when the injection itself slipped through output encoding.

The modern, recommended CSP shape is **nonce-based with `strict-dynamic`**, not host-allowlist-based. Host allowlists are brittle (one allowlisted CDN with a JSONP endpoint or open redirect defeats the whole policy) and high-maintenance. A nonce policy ties trust to a per-response random token; `strict-dynamic` propagates that trust to scripts loaded by already-trusted scripts, so you stop maintaining domain lists entirely.

### Why It Matters (impact / blast radius)

- **CSP is the XSS containment layer.** Output encoding can fail; Trusted Types and a strict CSP mean that even an injected `<script>` or `onerror=` handler won't execute, because it lacks the per-response nonce. This is the difference between "a bug" and "a session/portfolio-data breach."
- **HSTS kills SSL-stripping and downgrade MITM.** Without it, a first plaintext request (typed URL, stale link, captive portal) is hijackable. `preload` removes even the first-request window.
- **`frame-ancestors`/X-Frame-Options stop clickjacking** — overlaying a transparent malicious page over your real, authenticated UI to trick a logged-in user into clicking "approve"/"delete."
- **X-Content-Type-Options stops MIME sniffing**, where a browser reinterprets a user-uploaded "image" or JSON response as HTML/JS and executes it.
- **Referrer-Policy and Permissions-Policy reduce data and capability leakage** (tokens in `Referer`, rogue third-party access to camera/geolocation/`payment`).
- **COOP/COEP** isolate your window from cross-origin attackers (Spectre-class, `window.opener` tampering) and are *required* to enable `SharedArrayBuffer` and high-resolution timers.

The headers cost almost nothing to deploy and are independently testable, which is exactly why their absence is flagged as **A02 Security Misconfiguration**.

### Where It Appears (affected stacks/components)

- Any HTML-serving origin: Next.js (App Router `middleware`/`next.config.js`), Cloudflare Workers/Pages, Express/Hono, Nginx/Caddy, S3+CloudFront.
- Edge/CDN layers (Cloudflare Pages, CloudFront, Fastly) where headers are often *added or stripped* after the app runs — easy to get a header set in dev that the CDN silently overrides.
- API responses (still want `X-Content-Type-Options: nosniff`, no caching of sensitive JSON, and a restrictive CSP like `default-src 'none'` since APIs never render).
- SPAs and SSR apps where inline scripts/styles and third-party widgets (analytics, Turnstile, Stripe) fight against a strict CSP.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10:2025 A02 — Security Misconfiguration** (missing/weak headers) and **A05 — Injection** (CSP as XSS mitigation).
- **CWE-79** Improper Neutralization (XSS); **CWE-693** Protection Mechanism Failure; **CWE-1021** Improper Restriction of Rendered UI Layers (clickjacking); **CWE-16** Configuration.
- **W3C CSP Level 3** specification: https://www.w3.org/TR/CSP3/
- **OWASP CSP Cheat Sheet** and **Secure Headers Project** (OWASP).

## Attack Surface & Techniques

### Attack Vectors

- **XSS exploitation via missing/loose CSP.** No CSP, or a CSP containing `'unsafe-inline'`/`'unsafe-eval'`, or a host allowlist that includes an attacker-usable JSONP/CDN endpoint, lets injected script execute.
- **CSP bypass via allowlist weaknesses.** Allowlisting `https://*.googleapis.com` or a CDN that hosts a vulnerable AngularJS/JSONP file lets an attacker load executable code without a nonce. This is the core reason to abandon allowlists for `'strict-dynamic'`.
- **SSL stripping / downgrade.** A network attacker on the first plaintext hop redirects/rewrites HTTPS, harvesting credentials. HSTS (especially preloaded) prevents this.
- **Clickjacking / UI redress.** Framing the authenticated app in a hidden iframe to steal clicks. Defeated by `frame-ancestors`.
- **MIME confusion.** Serving user content with a wrong/sniffable `Content-Type` so the browser executes it. Defeated by `nosniff` + correct `Content-Type`.
- **Referrer leakage.** Full URL (with tokens/IDs in query string) sent in `Referer` to third parties. Defeated by `Referrer-Policy`.
- **Cross-window attacks.** `window.opener` reverse-tabnabbing, cross-origin information leaks. Mitigated by COOP and `rel="noopener"`.

### Real-World Examples / CVEs

- **Misconfiguration is the systemic CVE here, not a single product bug.** The dominant failure mode is shipping `'unsafe-inline'`/`'unsafe-eval'` "to make it work," or omitting headers entirely — captured by **OWASP A02 Security Misconfiguration**. Industry CSP-adoption studies (Google's large-scale crawls of the Alexa/Tranco top sites) repeatedly found that the large majority of deployed CSPs were **trivially bypassable** because they relied on host allowlists containing JSONP/redirect-capable origins — the empirical basis for the `'strict-dynamic'` recommendation in CSP3.
- **Clickjacking against framing-permissive apps** has driven real account-takeover and fund-movement incidents across the industry; the fix is always `frame-ancestors`.
- For concrete product CVEs in this panel, see the injection/Zip-Slip files (e.g., **CVE-2025-11002**, 7-Zip Zip-Slip/symlink path traversal → RCE, CVSS 7.0, patched in **25.00** on 2025-07-05 with **25.01** recommended — note sources cite both 25.00 and 25.01 as the fixed line). Header hardening is the layer that limits what such bugs can do in a browser context, not the root fix.

> Accuracy note: I am intentionally not attaching a specific CVE id to "missing CSP" — there isn't one; it is a configuration weakness class (CWE-693/CWE-16), and inventing a CVE here would be wrong.

### Threat Model (who, what, severity)

- **Who:** remote unauthenticated attackers (XSS payload authors, phishers running framed clones), and **network attackers** on the first hop (coffee-shop Wi-Fi, malicious proxy) for the HSTS/downgrade vector.
- **What they gain:** session/token theft and actions-as-user (XSS), credential capture (SSL strip), tricked privileged clicks (clickjacking), data leakage (referrer), capability abuse (Permissions-Policy gaps).
- **Severity:** **High.** Headers don't introduce vulnerabilities by themselves, but their absence is the multiplier that converts a contained bug into a breach. CSP + HSTS specifically carry the most weight.

## Mitigations

### Primary Defenses

- [ ] Ship a **strict nonce-based CSP**: `script-src 'nonce-{RANDOM}' 'strict-dynamic'; object-src 'none'; base-uri 'none';` with a sensible `default-src`/`style-src`. Generate the nonce with a CSPRNG, **per HTTP response**, never reuse or hardcode.
- [ ] **Never** use `'unsafe-inline'` or `'unsafe-eval'` in `script-src`. If you must support old browsers, add a host allowlist *after* the nonce as a fallback only — modern browsers ignore it when `'strict-dynamic'` is present.
- [ ] Enable **HSTS**: `Strict-Transport-Security: max-age=63072000; includeSubDomains; preload` (only add `preload`/`includeSubDomains` when *every* subdomain is HTTPS-ready).
- [ ] Set `X-Content-Type-Options: nosniff` on **every** response, and serve correct `Content-Type`s.
- [ ] Block framing with `Content-Security-Policy: frame-ancestors 'none'` (or a specific allowlist); keep `X-Frame-Options: DENY` only as a legacy fallback.
- [ ] Set `Referrer-Policy: strict-origin-when-cross-origin` (or `no-referrer` for sensitive flows).
- [ ] Set a deny-by-default `Permissions-Policy` (e.g. `camera=(), microphone=(), geolocation=(), payment=()`), opening only what you use.
- [ ] Add `Cross-Origin-Opener-Policy: same-origin`; add COEP/CORP only when you actually need cross-origin isolation (it can break third-party embeds).
- [ ] Adopt **Trusted Types** (`require-trusted-types-for 'script'`) to kill DOM-XSS sinks — see file 08-xss.
- [ ] Verify headers on the **deployed edge** (Cloudflare may add/strip), not just locally.

### Secure Code Patterns

**Next.js 15 (App Router) — nonce-based CSP via middleware.** A static CSP can live in `next.config.js`, but a *nonce* must be generated per request, so it belongs in middleware. Pages that read the nonce must render dynamically.

````typescript
// BAD — next.config.js: a "CSP" that defeats its own purpose.
// 'unsafe-inline' makes the policy decorative; any injected <script> runs.
const cspBad = "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'";
module.exports = {
  async headers() {
    return [{ source: "/(.*)", headers: [{ key: "Content-Security-Policy", value: cspBad }] }];
  },
};
````

````typescript
// GOOD — middleware.ts: per-response nonce + strict-dynamic CSP.
import { NextResponse, type NextRequest } from "next/server";

export function middleware(request: NextRequest) {
  // CSPRNG nonce, fresh per response. Edge runtime exposes Web Crypto.
  const nonce = Buffer.from(crypto.randomUUID()).toString("base64");

  const csp = [
    `default-src 'self'`,
    `script-src 'nonce-${nonce}' 'strict-dynamic' https: 'unsafe-inline'`, // https:/unsafe-inline ignored by modern browsers when strict-dynamic+nonce present (legacy fallback only)
    `style-src 'self' 'nonce-${nonce}'`,
    `img-src 'self' blob: data:`,
    `connect-src 'self' https://*.supabase.co https://api.stockpickers.app`,
    `frame-ancestors 'none'`,
    `base-uri 'none'`,
    `object-src 'none'`,
    `form-action 'self'`,
    `upgrade-insecure-requests`,
  ].join("; ");

  // Pass the nonce to the app via a request header so layouts can read it.
  const requestHeaders = new Headers(request.headers);
  requestHeaders.set("x-nonce", nonce);

  const response = NextResponse.next({ request: { headers: requestHeaders } });
  response.headers.set("Content-Security-Policy", csp);
  response.headers.set("Strict-Transport-Security", "max-age=63072000; includeSubDomains; preload");
  response.headers.set("X-Content-Type-Options", "nosniff");
  response.headers.set("Referrer-Policy", "strict-origin-when-cross-origin");
  response.headers.set("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()");
  response.headers.set("Cross-Origin-Opener-Policy", "same-origin");
  return response;
}

// Skip static assets/prefetches so they can stay cacheable.
export const config = {
  matcher: [
    { source: "/((?!_next/static|_next/image|favicon.ico).*)", missing: [{ type: "header", key: "next-router-prefetch" }] },
  ],
};
````

````tsx
// GOOD — app/layout.tsx: read the nonce and apply it to any inline script you control.
import { headers } from "next/headers";
import Script from "next/script";

export const dynamic = "force-dynamic"; // nonce requires per-request rendering

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  const nonce = (await headers()).get("x-nonce") ?? undefined;
  return (
    <html lang="en">
      <body>
        {children}
        {/* strict-dynamic propagates trust from this nonced loader to scripts it loads */}
        <Script src="https://analytics.example.com/loader.js" nonce={nonce} strategy="afterInteractive" />
      </body>
    </html>
  );
}
````

**Cloudflare Workers / Pages — inject a nonce and the CSP at the edge.** Use `HTMLRewriter` so the same nonce lands in both the header and the inline `<script>` tags. The Worker must trust *only* the nonce it generated, never one echoed by the origin.

````typescript
// BAD — static header, and a static/predictable nonce.
export default {
  async fetch(req: Request): Promise<Response> {
    const res = await fetch(req);
    const r = new Response(res.body, res);
    r.headers.set("Content-Security-Policy", "script-src 'nonce-abc123'"); // reused forever => useless
    return r;
  },
};
````

````typescript
// GOOD — per-request CSPRNG nonce, injected into header + matching <script> tags.
function makeNonce(): string {
  const bytes = new Uint8Array(16);
  crypto.getRandomValues(bytes);
  return btoa(String.fromCharCode(...bytes));
}

export default {
  async fetch(req: Request): Promise<Response> {
    const upstream = await fetch(req);
    const ct = upstream.headers.get("content-type") ?? "";
    if (!ct.includes("text/html")) return upstream; // only rewrite HTML

    const nonce = makeNonce();
    const csp = [
      `default-src 'self'`,
      `script-src 'nonce-${nonce}' 'strict-dynamic'`,
      `object-src 'none'`,
      `base-uri 'none'`,
      `frame-ancestors 'none'`,
    ].join("; ");

    const res = new Response(upstream.body, upstream);
    res.headers.set("Content-Security-Policy", csp);
    res.headers.set("Strict-Transport-Security", "max-age=63072000; includeSubDomains; preload");
    res.headers.set("X-Content-Type-Options", "nosniff");
    res.headers.set("Referrer-Policy", "strict-origin-when-cross-origin");
    res.headers.set("Permissions-Policy", "camera=(), microphone=(), geolocation=()");

    // Stamp the same nonce onto inline scripts the page expects to run.
    return new HTMLRewriter()
      .on("script:not([src])", { element(e) { e.setAttribute("nonce", nonce); } })
      .transform(res);
  },
};
````

**Hashes instead of nonces (static/cacheable pages).** When a page is fully static (no per-request rendering), use SHA-256 hashes of each inline script instead of a nonce: `script-src 'sha256-BASE64HASH...'`. Compute the hash over the exact bytes between the `<script>` tags. `strict-dynamic` works with a hashed root script too.

### Defense in Depth

- **Trusted Types** + DOMPurify for the DOM-XSS path (file 08-xss). CSP is the runtime backstop; encoding/sanitization is the front line.
- **Report-only rollout:** deploy `Content-Security-Policy-Report-Only` with a `report-to`/`report-uri` endpoint first, collect violations for 1–2 weeks, fix legitimate breakage, then flip to enforcing. Never enforce a brand-new CSP blind.
- **HSTS preload list submission** (`hstspreload.org`) after running `max-age` long with `includeSubDomains; preload` in production.
- **Subresource Integrity (SRI)** on any remaining `<script src>`/`<link>` from third parties you can't fully control.
- **`rel="noopener noreferrer"`** on `target="_blank"` links as a belt-and-suspenders alongside COOP.

### Detection & Monitoring

- **CSP violation reports:** wire `report-to`/`report-uri` to an endpoint (or a service like report-uri.com) and alert on spikes — they catch both real attacks and policy regressions after deploys.
- **Automated scanners:** Mozilla Observatory, `securityheaders.com`, and `csp-evaluator.withgoogle.com` (flags `unsafe-inline`, missing `object-src`, bypassable allowlists) in CI.
- **CI assertion:** add a test that fetches the deployed URL and asserts the presence/shape of each header — this catches the classic "CDN stripped my headers" regression.
- Treat any appearance of `'unsafe-inline'`/`'unsafe-eval'` in `script-src` as a build-failing finding.

## How to Apply

### Decision Checklist

- Serving HTML? → nonce-based CSP with `strict-dynamic`; pages dynamic. Fully static page? → hash-based CSP.
- API-only response? → `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'` + `nosniff`; no need for nonces.
- All subdomains HTTPS? → add `includeSubDomains; preload` to HSTS and submit to the preload list. Not sure? → omit `includeSubDomains` until verified.
- Need `SharedArrayBuffer` / cross-origin isolation? → add COEP + CORP (and audit every embed). Otherwise COOP `same-origin` alone is enough.
- Behind Cloudflare? → set headers in the Worker/`_headers`/Transform Rules and verify on the live edge; the origin's headers may be overridden.
- Third-party widgets (Turnstile, Stripe, analytics)? → load them via a nonced loader so `strict-dynamic` covers their child scripts; check the vendor's documented CSP requirements.

### Common Mistakes

1. **`'unsafe-inline'` in `script-src`** — makes the CSP cosmetic. The whole point is to forbid unauthorized inline script.
2. **Reusing or hardcoding the nonce** — a nonce must be unpredictable and regenerated every response, or it's just a public constant an attacker copies.
3. **Caching a page that carries a per-response nonce** — the cached nonce no longer matches new responses; legitimate scripts break, or worse, the nonce becomes effectively static. Don't cache nonce'd HTML at the CDN.
4. **Forgetting `object-src 'none'` and `base-uri 'none'`** — `<object>`/`<embed>` and `<base>` injection are classic CSP bypasses; `strict-dynamic` does not cover them.
5. **Host-allowlist CSP without `strict-dynamic`** — one JSONP/redirect-capable allowlisted origin defeats the policy. Prefer nonces.
6. **HSTS `includeSubDomains; preload` before all subdomains are HTTPS** — preload is hard to undo and can take a non-HTTPS subdomain offline.
7. **Setting headers only in `next.config.js` for a nonce CSP** — `next.config.js` is static; nonces require middleware/per-request logic.
8. **Relying on X-Frame-Options alone** — it's superseded by `frame-ancestors`; some browsers ignore the `ALLOW-FROM` variant. Use both, with CSP authoritative.
9. **Trusting the origin's nonce in a Worker** — only the layer that generated the nonce should set both header and script tags.

### Integration with Other Topics

- **08-xss** — CSP + Trusted Types is the runtime containment layer for XSS; output encoding/DOMPurify is the front line.
- **07-injection-sql-nosql** — defense-in-depth philosophy; headers don't fix injection, they cap browser-side impact.
- **16-nextjs-middleware-authz** — the same Next.js `middleware`/`proxy` that does authz is where you generate the nonce and set headers.
- **15-20 nextjs-security** — header placement (`next.config.js` vs middleware), edge runtime, and dynamic-rendering trade-offs.
- **43-46 cloud-edge-security** — Cloudflare Workers/Pages header injection, Transform Rules, and verifying headers survive the edge.
- **28-supabase-rls** — CSP `connect-src` must allowlist your Supabase URL; HttpOnly cookie + CSP together protect the session.
- **34-38 api-auth-security** — API responses still need `nosniff` and a `default-src 'none'` CSP.
- **52-securing-vibecoded-checklist** — "are security headers present and strict?" is a fast, high-value checklist item for AI-generated apps.

## Resources

### Essential Reading

- **W3C Content Security Policy Level 3** — the normative spec for nonces, hashes, and `strict-dynamic`: https://www.w3.org/TR/CSP3/
- **OWASP Content Security Policy Cheat Sheet**: https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html
- **OWASP Secure Headers Project** — recommended values and rationale for every header.
- **MDN HTTP Headers reference** — authoritative per-header semantics (CSP, HSTS, Permissions-Policy, COOP/COEP).

### Online Resources

- **Next.js — Content Security Policy guide**: https://nextjs.org/docs/app/guides/content-security-policy
- **Cloudflare Workers — Set security headers example**: https://developers.cloudflare.com/workers/examples/security-headers/
- **CSP Evaluator** (Google): https://csp-evaluator.withgoogle.com/
- **securityheaders.com** and **Mozilla Observatory** — scan and grade a live origin.
- **hstspreload.org** — check/submit HSTS preload status.

### Practice Exercises

1. **Report-only rollout.** Deploy a `Content-Security-Policy-Report-Only` nonce policy to the investing dashboard, wire `report-to` to a collector, and resolve every violation for a week before enforcing.
2. **Break and fix an allowlist.** Build a CSP that allowlists a JSONP-capable CDN, demonstrate the bypass, then rewrite it as a nonce + `strict-dynamic` policy and confirm the bypass no longer works.
3. **Edge verification.** Set headers in a Cloudflare Worker, then prove with `curl -I` against the live edge that a stricter origin header wasn't silently overridden — and add a CI test asserting each header.
4. **Hash vs nonce.** Convert a static marketing page from a nonce CSP to a hash-based CSP (`sha256-…`) and verify the inline script still runs after a byte-for-byte change breaks it.
5. **Clickjacking PoC.** Frame your own app in a hidden iframe to confirm a click can be stolen, then add `frame-ancestors 'none'` and confirm the browser refuses to render the frame.
