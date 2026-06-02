# Cross-Site Scripting (XSS)

> **Category**: web-app-security · **Stack**: Web · **OWASP/CWE**: OWASP Top 10:2025 A05 Injection, CWE-79 (Improper Neutralization of Input During Web Page Generation) · **Severity**: High · **Investing-relevance**: A stored-XSS bug in user-controlled fields (pick notes, profile display names) rendered into the Next.js dashboard could hijack authenticated Supabase sessions and exfiltrate portfolio data.

## Profile

### What It Is

Cross-Site Scripting is the injection of attacker-controlled markup or script into a page that another user's browser then parses and executes in the context of the vulnerable origin. The root cause is mixing untrusted data with the active content of a page without context-aware encoding or sanitization. Because the malicious script runs with the victim's origin, it can read cookies (those not `HttpOnly`), `localStorage`, `sessionStorage`, the DOM, and can make same-origin requests carrying the victim's credentials.

Three canonical flavors:

- **Reflected XSS** — payload travels in the request (query string, path, form field) and is echoed back unsanitized in the immediate response. Requires luring the victim to a crafted URL.
- **Stored (persistent) XSS** — payload is saved server-side (database, cache, file) and served to every viewer of the affected resource. Highest blast radius; no per-victim luring needed.
- **DOM-based XSS** — the vulnerability lives entirely in client-side JavaScript: a script reads from a source (`location.hash`, `document.referrer`, `postMessage`, `window.name`) and writes it into a dangerous sink (`innerHTML`, `document.write`, `eval`, `Function`, `setAttribute('src'...)`) without sanitization. The payload may never reach the server, so server-side filtering and WAFs miss it entirely.

A cross-cutting subtype is **mutation XSS (mXSS)**, where the browser's HTML parser "fixes up" sanitized-looking markup into something executable after it has passed a sanitizer — the reason you must use a battle-tested sanitizer, never a homegrown regex.

### Why It Matters (impact / blast radius)

XSS gives an attacker arbitrary code execution inside your origin's security context. Concretely:

- **Session/account takeover** — steal non-`HttpOnly` tokens, or simply ride the existing session to perform privileged actions (the script runs as the user).
- **Credential and data theft** — keylog login forms, scrape rendered PII/financial data, exfiltrate via fetch/beacon to an attacker host.
- **CSRF amplification** — same-origin requests defeat `SameSite` cookies and origin checks because they genuinely originate from your page.
- **Worming** — stored XSS in social/collaborative features self-propagates (Samy worm, MySpace 2005).
- **Defacement and phishing** — render fake login overlays on a trusted domain.

In a SPA like the investing dashboard, a single stored-XSS sink can read the in-memory Supabase JWT and call the API/`service_role`-backed endpoints as the victim.

### Where It Appears (affected stacks/components)

- Server-rendered templates that interpolate untrusted data without auto-escaping, or that disable it (`| safe`, `{{{ }}}`, `dangerouslySetInnerHTML`, `v-html`).
- Client-side code writing to DOM sinks (`innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, `eval`, `Function`, `el.style`, `a.href`/`javascript:` URLs).
- Rich-text/Markdown/HTML-email rendering, comment systems, user-supplied display names, file names, and any "preview" feature.
- Reflected error pages, search-result echoes, and redirect/`returnUrl` parameters.
- React: `dangerouslySetInnerHTML`, `href`/`src` from data, third-party widgets, and `ref`-based imperative DOM writes.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10:2025 A05 — Injection** (XSS is consolidated under Injection, not a standalone category).
- **CWE-79** — Improper Neutralization of Input During Web Page Generation.
- **CWE-80/83/87** — specific neutralization failures (script tags, attributes, alternate XSS syntax).
- **CWE-116** — Improper Encoding or Escaping of Output (the defensive root cause).

## Attack Surface & Techniques

### Attack Vectors

Each output **context** has its own escaping rules; a value safe in one context is dangerous in another. The contexts you must distinguish:

1. **HTML element body** — `<div>HERE</div>`. Encode `< > & " '`. Payload: `<img src=x onerror=alert(1)>`.
2. **HTML attribute (quoted)** — `<input value="HERE">`. Encode the quote and `&`; always quote attributes. Payload: `" onmouseover="alert(1)`.
3. **Unquoted attribute** — never do this; almost any whitespace/`>` breaks out.
4. **JavaScript context** — inside `<script>` or an event handler. Requires JS string escaping (Unicode `\xHH`), and is fragile — avoid injecting into JS entirely; pass data via `JSON.parse` of an HTML-encoded `<script type="application/json">` block or a data attribute.
5. **URL context** — `href`/`src`/`formaction`. Block dangerous schemes (`javascript:`, `data:`, `vbscript:`); URL-encode parameters. Payload: `href="javascript:alert(document.cookie)"`.
6. **CSS context** — `style` values; can trigger `expression()` (legacy) or load attacker URLs.

DOM-XSS specifically chains a **source** → **sink**. Common sources: `location.{href,search,hash,pathname}`, `document.{cookie,referrer,URL}`, `window.name`, `postMessage` data, `localStorage`. Dangerous sinks: `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write/writeln`, `eval`, `setTimeout`/`setInterval` with string args, `Function`, `el.setAttribute` for URL attrs, `location` assignment, `<script>.src`.

### Real-World Examples / CVEs

- **Samy worm (2005, MySpace)** — stored XSS that added the attacker as a friend and self-replicated to over one million users in ~20 hours (released Oct 4, 2005). The textbook demonstration of stored-XSS blast radius.
- **DOM-XSS via client-side routers and sanitizer bypasses** — `DOMPurify` has shipped fixes for mXSS bypasses over time; this is why pinning and updating your sanitizer matters (mutation-XSS payloads exploit parser quirks to resurrect stripped script after sanitization). Keep DOMPurify current and subscribe to its advisories rather than relying on a specific version forever.
- **`javascript:` URL sinks in React** — passing user-controlled strings to `href` renders `javascript:` links that execute on click; React only warns, it does not block these.

I am deliberately not citing version-specific framework XSS CVE numbers here from memory; verify the exact ID and fixed version in the vendor advisory before acting, because XSS CVEs are numerous and version-specific. The class-level guidance below is what protects you regardless of any single CVE.

### Threat Model (who, what, severity)

- **Who** — unauthenticated internet attackers (reflected, via crafted links / phishing), and any user who can persist content others view (stored). For DOM-XSS, anyone who can craft a URL or send a `postMessage`.
- **What they need** — one unsanitized sink reachable with their input. No special privileges for reflected/DOM; only write access to shared content for stored.
- **Severity** — **High to Critical**. Stored XSS on an authenticated, privileged page (admin, dashboard, anything with money/PII) is effectively account/origin takeover. Reflected/DOM is High but typically requires victim interaction.

## Mitigations

### Primary Defenses

- [ ] **Use framework auto-escaping and never disable it.** React/JSX, Angular, modern template engines auto-encode by default. Treat `dangerouslySetInnerHTML`, `v-html`, `| safe`, `{{{ }}}` as code-review red flags requiring justification.
- [ ] **Context-aware output encoding** as the primary control: encode untrusted data for the exact context (HTML body, attribute, JS, URL, CSS) at the point of output, using a maintained encoding library — not hand-rolled `replace()`.
- [ ] **Sanitize HTML with DOMPurify** when you genuinely must render user/rich-text HTML; never accept HTML through a regex filter.
- [ ] **Avoid dangerous sinks.** Prefer `textContent` over `innerHTML`; never pass strings to `eval`/`Function`/`setTimeout`.
- [ ] **Enforce Trusted Types** to make DOM-XSS sinks (`innerHTML` et al.) reject raw strings at the browser level (`require-trusted-types-for 'script'`).
- [ ] **Deploy a strict, nonce-based CSP** as defense in depth (see below).
- [ ] **Validate input** at boundaries (Zod schemas, allow-lists for URL schemes) — input validation complements, but never replaces, output encoding.
- [ ] **Set `HttpOnly` on session/auth cookies** so XSS cannot read them directly (does not stop session-riding, but raises the bar).

### Secure Code Patterns

Plain DOM — sink misuse vs. safe text:

```typescript
// BAD: untrusted value flows into an innerHTML sink (DOM-XSS)
const note = new URLSearchParams(location.search).get("note") ?? "";
document.getElementById("preview")!.innerHTML = note; // <img src=x onerror=...>
```

```typescript
// GOOD: write as text, never as markup
const note = new URLSearchParams(location.search).get("note") ?? "";
document.getElementById("preview")!.textContent = note;
```

React — `dangerouslySetInnerHTML` without and with sanitization:

```tsx
// BAD: rendering user-supplied HTML straight into the DOM
function PickNote({ html }: { html: string }) {
  return <div dangerouslySetInnerHTML={{ __html: html }} />; // stored XSS
}
```

```tsx
// GOOD: sanitize with DOMPurify before rendering rich text
import DOMPurify from "dompurify";

function PickNote({ html }: { html: string }) {
  const clean = DOMPurify.sanitize(html, {
    USE_PROFILES: { html: true }, // strip scripts, event handlers, javascript: URLs
  });
  return <div dangerouslySetInnerHTML={{ __html: clean }} />;
}
```

For most cases you do not need HTML at all — render plain text and let JSX escape it:

```tsx
// BEST: no HTML rendering, JSX auto-escapes everything
function PickNote({ note }: { note: string }) {
  return <p>{note}</p>;
}
```

User-controlled link — `javascript:` scheme bypass vs. scheme allow-list:

```tsx
// BAD: attacker sets profileUrl = "javascript:alert(document.cookie)"
<a href={profileUrl}>Website</a>
```

```tsx
// GOOD: allow-list safe schemes before binding to href
function safeHref(raw: string): string | undefined {
  try {
    const u = new URL(raw, window.location.origin);
    return ["http:", "https:", "mailto:"].includes(u.protocol)
      ? u.toString()
      : undefined;
  } catch {
    return undefined;
  }
}
// ...
<a href={safeHref(profileUrl) ?? "#"} rel="noopener noreferrer">Website</a>
```

Passing server data to client JS — never interpolate into a `<script>` body:

```tsx
// GOOD (Next.js App Router): serialize as JSON, parse on the client.
// Escaping < and > prevents </script> and <!-- HTML-context breakouts;
// escaping U+2028/U+2029 keeps the output valid as a JS string literal too,
// since those separators are line terminators that break parsing in some contexts.
const safeJson = JSON.stringify(data)
  .replace(/</g, "\\u003c")
  .replace(/>/g, "\\u003e")
  .replace(/\u2028/g, "\\u2028")
  .replace(/\u2029/g, "\\u2029");
<script
  type="application/json"
  id="bootstrap"
  dangerouslySetInnerHTML={{ __html: safeJson }}
/>
// For non-trivial payloads, prefer a vetted serializer (e.g. serialize-javascript),
// which handles these escapes plus regexes, dates, and other edge cases.
```

Trusted Types policy (locks DOM sinks to vetted output):

```typescript
// GOOD: define one named policy; the CSP below forbids all others
if (window.trustedTypes?.createPolicy) {
  window.trustedTypes.createPolicy("app-sanitizer", {
    createHTML: (input) =>
      DOMPurify.sanitize(input, { RETURN_TRUSTED_TYPE: false }),
  });
}
```

### Defense in Depth

**Content Security Policy (CSP Level 3), nonce-based — current best practice.** A host allow-list is brittle and frequently bypassable; use a per-response nonce plus `strict-dynamic` so any script you explicitly trust can load its own dependencies without you maintaining a host list:

```typescript
// GOOD: middleware.ts — generate a fresh, crypto-random nonce per response
import { NextResponse, type NextRequest } from "next/server";

export function middleware(req: NextRequest) {
  const nonce = btoa(crypto.randomUUID()); // unguessable, regenerated every request
  const csp = [
    `script-src 'nonce-${nonce}' 'strict-dynamic' https: 'unsafe-inline'`, // 'unsafe-inline' ignored by CSP3 browsers when a nonce is present (back-compat only)
    `object-src 'none'`,
    `base-uri 'none'`,
    `require-trusted-types-for 'script'`,
    `trusted-types app-sanitizer`,
  ].join("; ");

  const res = NextResponse.next();
  res.headers.set("Content-Security-Policy", csp);
  res.headers.set("x-nonce", nonce); // read in the layout to tag your own <script nonce>
  return res;
}
```

Key CSP rules:
- The nonce **must** be cryptographically random, unguessable, and **regenerated on every HTTP response** — a static/predictable nonce is no protection.
- `'strict-dynamic'` propagates trust from a nonced script to scripts it loads; this removes host-allowlist maintenance.
- `object-src 'none'` and `base-uri 'none'` close common bypass vectors.
- CSP is **defense in depth, not a primary fix** — it reduces the impact of an XSS you missed; it does not license you to skip output encoding.

Additional layers: `HttpOnly` + `Secure` + `SameSite` cookies (limits token theft and session-riding); subresource integrity (SRI) for third-party scripts; isolating untrusted embeds in sandboxed `iframe`s.

### Detection & Monitoring

- **CSP reporting** — ship `Content-Security-Policy-Report-Only` first with `report-to`/`report-uri` to surface violations (often the first signal of an injection attempt or a real XSS) before enforcing.
- **SAST/DAST** — Semgrep/CodeQL rules for `dangerouslySetInnerHTML`, `innerHTML`, `eval`, `document.write`; DAST/fuzzing for reflected and DOM sinks. ESLint `react/no-danger` and `no-unsanitized` plugins fail CI on risky sinks.
- **Dependency scanning** — keep DOMPurify and your framework patched; subscribe to advisories for sanitizer mXSS bypasses.
- **Runtime** — alert on anomalous outbound requests from the frontend origin (exfil beacons) and on CSP violation spikes.

## How to Apply

### Decision Checklist

1. Does this value contain untrusted input (user, URL, third party, even "trusted" DB data that was once user input)? Assume yes.
2. In what **context** is it rendered — HTML body, attribute, JS, URL, CSS? Apply the matching encoding.
3. Can I render it as **text** (`textContent`, JSX `{value}`) instead of HTML? If yes, do that and stop.
4. Do I truly need to render HTML? Then sanitize with DOMPurify, and prefer Trusted Types to enforce it at the sink.
5. Is auto-escaping disabled anywhere (`dangerouslySetInnerHTML`, `| safe`)? Justify it in review or remove it.
6. Are URL attributes scheme-allow-listed (`http(s)`/`mailto` only)?
7. Is a strict nonce-based CSP deployed with Trusted Types? Is the nonce per-response and random?

### Common Mistakes

1. **Blacklist/regex "sanitizers."** Stripping `<script>` misses `onerror`, `javascript:` URLs, SVG, and mXSS. Always use an allow-list-based, maintained sanitizer.
2. **Encoding for the wrong context.** HTML-encoding a value that lands inside a JS string or a `javascript:` URL does nothing useful.
3. **Trusting "internal" or DB data.** Stored XSS happens precisely because once-user-supplied data is treated as safe on the way out.
4. **Relying on CSP alone.** CSP mitigates impact; a permissive CSP (`unsafe-inline`, broad host allow-list) provides little protection.
5. **Using a static or guessable CSP nonce**, defeating the entire nonce mechanism.
6. **Putting user data into `eval`, `Function`, `setTimeout("...")`, or `document.write`.** Remove these sinks entirely.
7. **Assuming React is XSS-proof.** It auto-escapes text, but `dangerouslySetInnerHTML`, `href`/`src`, and `ref` DOM writes are wide-open if you feed them untrusted strings.
8. **Sanitizing on the server but re-introducing HTML on the client** (or vice versa) — sanitize at the rendering boundary, consistently.

### Integration with Other Topics

- **11-security-headers-csp** — the full CSP, Trusted Types, and security-header configuration this file references for defense in depth.
- **09-csrf** — XSS defeats CSRF defenses (same-origin requests); fixing XSS is a prerequisite for CSRF protection to mean anything.
- **16-nextjs-middleware-authz** — where to generate the per-response CSP nonce and propagate it to the App Router layout in the investing frontend.
- **18-nextjs-data-exposure-rsc** — server vs. client rendering, `dangerouslySetInnerHTML`, and React Server Components data-flow risks.
- **28-supabase-rls** — even with RLS, stored XSS lets an attacker act as the victim within their own row permissions; RLS is not an XSS control.
- **52-securing-vibecoded-checklist** — AI-generated components frequently reach for `dangerouslySetInnerHTML` and string DOM sinks; audit them specifically.
- **53-sast-dast-tools** — wiring CSP reporting, SAST/DAST, and ESLint sink rules into CI.

## Resources

### Essential Reading

- OWASP Cross-Site Scripting Prevention Cheat Sheet — https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html
- OWASP DOM-based XSS Prevention Cheat Sheet — https://cheatsheetseries.owasp.org/cheatsheets/DOM_based_XSS_Prevention_Cheat_Sheet.html
- OWASP Content Security Policy Cheat Sheet — https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html
- W3C Content Security Policy Level 3 — https://www.w3.org/TR/CSP3/
- CWE-79: Improper Neutralization of Input During Web Page Generation — https://cwe.mitre.org/data/definitions/79.html
- OWASP Top 10:2025 — https://owasp.org/Top10/2025/

### Online Resources

- DOMPurify (GitHub) — https://github.com/cure53/DOMPurify (read the security advisories, keep it patched)
- MDN: Trusted Types — https://developer.mozilla.org/en-US/docs/Web/API/Trusted_Types_API
- MDN: Content-Security-Policy header — https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy
- Google web.dev: Mitigate XSS with Trusted Types / strict CSP — https://web.dev/articles/strict-csp
- eslint-plugin-no-unsanitized — flags `innerHTML`/`document.write` sinks in CI.

### Practice Exercises

1. **DOM-XSS hunt** — in the investing frontend, grep for `innerHTML`, `dangerouslySetInnerHTML`, `eval`, `document.write`, and `href={`; for each, trace whether the value originates from `location`, `postMessage`, or user-controlled DB fields.
2. **Sanitize a rich-text field** — render a user "pick note" as HTML through DOMPurify, then attempt to bypass it with `<img onerror>`, `<svg>`, and a `javascript:` link; confirm all are neutralized.
3. **Deploy strict CSP** — add a per-response nonce in `middleware.ts`, set `script-src 'nonce-…' 'strict-dynamic'`, run in `Report-Only`, fix violations, then enforce; verify inline-script injection is blocked.
4. **Enforce Trusted Types** — add `require-trusted-types-for 'script'`, route all HTML through a single DOMPurify-backed policy, and confirm a raw-string `innerHTML` assignment now throws.
5. **Build a reflected-XSS lab** — echo a query param into a page unescaped, exploit it, then fix it with context-aware encoding and confirm the payload renders as inert text.
