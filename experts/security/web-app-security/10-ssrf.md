# Server-Side Request Forgery (SSRF)

> **Category**: web-app-security · **Stack**: Web · **OWASP/CWE**: OWASP A01:2025 Broken Access Control (SSRF folded in), CWE-918 (SSRF), CWE-200 (Information Exposure), CWE-441 (Confused Deputy) · **Severity**: High · **Investing-relevance**: The Next.js image optimizer (`/_next/image`) and any server-side `fetch()` in the edge frontend or Hono API can be coerced into reaching internal services, Cloudflare/AWS metadata, or the Supabase admin surface — turning a "load this image" feature into an internal-network probe.

## Profile

### What It Is

SSRF is when an attacker makes *your server* issue an HTTP (or other-protocol) request to a destination the attacker chooses. The application accepts a URL — or a hostname, an image source, a webhook target, a "fetch this for me" parameter — and faithfully requests it server-side. Because that request originates from inside your trust boundary, it reaches places the attacker's own machine cannot: `localhost`, internal admin panels, private VPC services, container orchestrators, and cloud metadata endpoints.

The root cause is a *confused deputy*: the server has network privileges the attacker lacks, and the attacker borrows them by controlling the request target. The fix is structural — the server must decide where it is allowed to connect from a fixed allowlist, never from attacker input.

In OWASP Top 10:2025, **SSRF (CWE-918) no longer has its own slot**; it was folded into **A01 Broken Access Control**, reflecting that SSRF is fundamentally an authorization failure on outbound requests.

### Why It Matters (impact / blast radius)

A single SSRF primitive commonly escalates to:

- **Cloud credential theft.** On AWS, `http://169.254.169.254/latest/meta-data/iam/security-credentials/` returns temporary IAM credentials if IMDSv1 is reachable — the classic Capital One 2019 breach pattern. Equivalent metadata endpoints exist on GCP and Azure.
- **Internal reconnaissance and pivoting.** Port-scanning the private network, hitting unauthenticated internal dashboards (Kubernetes API, Redis, Elasticsearch, admin consoles) that assume "only internal traffic reaches me."
- **Reading internal-only data** the front door never exposes, or proxying arbitrary remote content *through your domain* (so it inherits your TLS, your CORS, your reputation).
- **Bypassing network ACLs and WAFs**, because the request comes from a trusted internal IP.

Blast radius scales with what the *server* can reach. On Cloudflare Workers/Pages there is no AWS IMDS, which removes the worst metadata-theft path — but SSRF can still reach Supabase, internal APIs, link-local addresses, and (via the `cf-connecting-ip`/binding surface) other tenant infrastructure, and it can proxy attacker content through your trusted origin.

### Where It Appears (affected stacks/components)

- **Next.js image optimizer** (`/_next/image`): fetches a remote image server-side. Misconfigured `remotePatterns`/`domains` (especially the wildcard `hostname: "**"`) make it a general-purpose SSRF proxy.
- **Server-side `fetch()`** in Route Handlers, Server Components, Server Actions, and middleware — any time a URL (or part of one) comes from the request.
- **Webhooks and callbacks**: "POST results to this URL", OAuth redirect/JWKS fetching, "import from URL", PDF/HTML-to-image renderers, link previews/unfurlers, RSS/feed fetchers.
- **File and document processors** that follow remote references (SVG `<image href>`, XML external entities, Markdown image fetch).
- **Proxy/relay endpoints** that take a `url=` parameter.
- **The Hono API** (`api.stockpickers.app`) if any endpoint fetches a user-supplied URL or forwards to a host derived from input.

## Attack Surface & Techniques

### Attack Vectors

- **Basic SSRF (in-band)**: the response body is returned to the attacker. `?url=http://169.254.169.254/...` and the metadata document comes straight back.
- **Blind SSRF**: no response is returned, but side effects are observable (timing, error vs. success, an out-of-band DNS/HTTP callback the attacker controls). The Next.js image optimizer is a textbook *blind* SSRF: you can make it hit `http://localhost:2345/api/...` and infer reachability from status/latency even though you don't see the body.
- **Cloud metadata abuse**: AWS IMDS at `http://169.254.169.254/` (also the same address for link-local), GCP `metadata.google.internal` (requires `Metadata-Flavor: Google`), Azure IMDS (requires `Metadata: true`). The crown jewel is short-lived IAM credentials.
- **Internal range targeting**: loopback (`127.0.0.0/8`, `::1`), link-local (`169.254.0.0/16`, `fe80::/10`), RFC 1918 private ranges (`10/8`, `172.16/12`, `192.168/16`), unique-local IPv6 (`fc00::/7`), and `0.0.0.0`.
- **Filter-bypass tricks**: decimal/octal/hex IP encodings (`http://2130706433/` = `127.0.0.1`), IPv4-mapped IPv6 (`[::ffff:127.0.0.1]`), `[::]`, alternate schemes (`gopher://`, `dict://`, `file://`, `ftp://`), redirect chasing (allowed host 302-redirects to an internal one), and userinfo confusion (`http://expected.com@169.254.169.254/`).
- **DNS rebinding**: the attacker's domain first resolves to a public IP (passes the allowlist check), then re-resolves to `127.0.0.1`/internal between the validation request and the actual fetch (TOCTOU). Short TTLs make this practical. This defeats naive "resolve once, check the IP, then fetch by hostname" logic.

### Real-World Examples / CVEs

- **CVE-2024-34351** — Next.js SSRF via the `/_next/image` endpoint. When the `Host` header was forged to point at an internal host, the optimizer would server-side fetch from that host (the Server-Action/RSC content-type handshake turned it into a usable SSRF). **Fixed in Next.js 14.1.1.** Upgrade and pin a strict `remotePatterns` allowlist.
- **CVE-2025-6087** — SSRF in `@opennextjs/cloudflare` via the `/_next/image` endpoint (advisory **GHSA-rvpw-p7vw-wj3m**). An uncontrolled call to native `fetch()` let an unauthenticated attacker make the server request arbitrary external URLs and proxy the content through the site's domain. **This is directly relevant to the investing stack**, which runs Next.js on Cloudflare via OpenNext — confirm the deployed adapter version is patched and that image optimization is locked to a real allowlist (or disabled if unused).
- **Capital One (2019)** — the canonical real-world SSRF-to-cloud-credential breach: a WAF/proxy SSRF reached AWS IMDSv1 and exfiltrated IAM role credentials, leading to a ~100M-record disclosure. The post-incident industry response is exactly why **IMDSv2** exists.
- **CWE-918** is the canonical weakness ID. For SSRF classes without a specific patched version in front of you, describe the class rather than inventing a CVE — and verify any version claim against the vendor advisory before acting.

### Threat Model (who, what, severity)

- **Who**: primarily unauthenticated internet attackers hitting any URL-accepting endpoint (image optimizer, webhook config, "import from URL"); then authenticated users probing internal reachability; then anyone who can influence a hostname the server later fetches.
- **What they want**: cloud/IAM credentials (on AWS), internal service access and lateral movement, exfiltration of internal-only data, and a trusted proxy to launder attacker content through your origin.
- **Severity**: **High**, and **Critical** in any environment with a reachable IMDSv1 metadata endpoint or unauthenticated internal services. SSRF is rarely the final objective — it is the foothold that chains into credential theft and internal compromise.

## Mitigations

### Primary Defenses

- [ ] **Allowlist outbound destinations.** The server must choose the target host from a fixed set of known-good hosts, not from user input. For Next.js images, set explicit `remotePatterns` with concrete hostnames — never the wildcard `hostname: "**"`.
- [ ] **Block internal, loopback, and link-local ranges** (`127.0.0.0/8`, `::1`, `169.254.0.0/16`, `fe80::/10`, RFC 1918, `fc00::/7`, `0.0.0.0`) on every server-side fetch that touches user input. Validate the *resolved IP*, not just the string.
- [ ] **Enforce AWS IMDSv2** (session-token, PUT-required) and set the hop limit to 1, or disable IMDS entirely where unused. IMDSv2 blocks most SSRF/open-proxy abuse because a simple GET no longer returns credentials. (Not applicable on Cloudflare Workers/Pages — there is no IMDS — but mandatory for any AWS-hosted component.)
- [ ] **Resolve once, pin the IP, and fetch that IP** to defeat DNS rebinding: resolve the hostname, validate the IP against the blocklist, then connect to *that exact IP* with the original `Host`/SNI — don't re-resolve.
- [ ] **Disable or restrict redirects** on server-side fetches, and re-validate the target after every redirect hop (a permitted host can 302 to an internal one).
- [ ] **Restrict schemes to `https`/`http`** and reject `file:`, `gopher:`, `dict:`, `ftp:`, etc.
- [ ] **Apply egress controls at the network layer**: a deny-by-default egress policy / firewall so even a successful SSRF cannot reach the metadata IP or internal subnets.

### Secure Code Patterns

**Next.js image optimizer — never wildcard the allowlist.**

```ts
// BAD: any host the optimizer can reach becomes an SSRF target (blind SSRF proxy)
// next.config.ts
const nextConfig = {
  images: {
    remotePatterns: [{ protocol: "https", hostname: "**" }], // matches EVERYTHING
  },
};
export default nextConfig;
```

```ts
// GOOD: explicit, concrete allowlist of hosts you actually load images from
// next.config.ts
const nextConfig = {
  images: {
    remotePatterns: [
      { protocol: "https", hostname: "cdn.stockpickers.app" },
      { protocol: "https", hostname: "avatars.githubusercontent.com" },
      // add only hosts you control or trust; no wildcards in hostname
    ],
  },
};
export default nextConfig;
// If you don't use next/image with remote URLs at all, prefer `unoptimized: true`
// or serve only local/static images so the /_next/image SSRF surface disappears.
```

**Server-side `fetch()` of a user-supplied URL — validate the resolved IP.**

```ts
// BAD: fetches whatever the user asks for — straight SSRF
export async function GET(req: Request) {
  const target = new URL(req.url).searchParams.get("url")!;
  const res = await fetch(target); // reaches 169.254.169.254, localhost, internal APIs
  return new Response(await res.text());
}
```

```ts
// GOOD: scheme + host allowlist, resolved-IP block, pinned connection, no redirects
import { lookup as dnsLookup } from "node:dns/promises";
import { isIP } from "node:net";
import { Agent } from "undici";
import ipaddr from "ipaddr.js";

const ALLOWED_HOSTS = new Set(["cdn.stockpickers.app", "api.stockpickers.app"]);

function isBlockedIp(ip: string): boolean {
  const addr = ipaddr.parse(ip);
  const range = addr.range(); // "loopback" | "private" | "linkLocal" | "uniqueLocal" | ...
  return ["loopback", "private", "linkLocal", "uniqueLocal", "reserved", "unspecified"].includes(range);
}

async function safeFetch(rawUrl: string): Promise<Response> {
  const url = new URL(rawUrl);
  if (url.protocol !== "https:") throw new Error("scheme not allowed");
  if (!ALLOWED_HOSTS.has(url.hostname)) throw new Error("host not allowed");

  // Resolve once and validate the resolved IP.
  const { address, family } = await dnsLookup(url.hostname);
  if (!isIP(address) || isBlockedIp(address)) throw new Error("blocked target IP");

  // Actually PIN the IP: connect to the validated address, but keep the original
  // hostname for Host/SNI/cert validation. The custom lookup returns the IP we
  // already checked, so the connection cannot be re-resolved to an internal host
  // (closes the DNS-rebinding TOCTOU window).
  const dispatcher = new Agent({
    connect: {
      lookup: (_host, _opts, cb) => cb(null, address, family),
    },
  });

  // redirect: "manual" so a 30x to an internal host is NOT auto-followed;
  // re-validate and re-pin per hop if you choose to follow redirects manually.
  return fetch(url, { dispatcher, redirect: "manual", signal: AbortSignal.timeout(5000) });
}
```

> Note on edge runtimes: the Cloudflare/edge runtime does not expose Node's `dns`/`net`, so resolve-and-pin must run on a Node runtime (or be delegated to a trusted fetch service / Cloudflare's outbound controls). On the edge, lean on the *allowlist + scheme + no-redirect* controls and on network-layer egress policy.

**AWS metadata — require IMDSv2 (for any AWS-hosted component).**

```bash
# BAD: IMDSv1 — a single GET via SSRF returns IAM credentials
curl http://169.254.169.254/latest/meta-data/iam/security-credentials/role-name

# GOOD: enforce IMDSv2 (token required) + hop limit 1; SSRF GETs no longer work
aws ec2 modify-instance-metadata-options \
  --instance-id i-0123456789abcdef0 \
  --http-tokens required \
  --http-put-response-hop-limit 1
```

### Defense in Depth

- **Network egress policy (most durable control).** Deny-by-default outbound from the workload; allow only the specific hosts/ports it needs. A correctly egress-fenced service is unexploitable for metadata/internal SSRF even with a code bug. On Cloudflare, scope what Workers can reach and avoid wiring secrets/admin surfaces into the public request path.
- **Isolate the metadata endpoint.** Enforce IMDSv2, set hop limit 1, and block `169.254.169.254` at the firewall for anything that doesn't need it.
- **Validate at the boundary** (Zod): if a field is a URL, parse it, constrain scheme/host, and reject anything that isn't a real `https` URL before it reaches any fetch.
- **Separate the "fetch" capability.** Route all outbound user-influenced fetches through a single hardened gateway/library (one place to patch, log, and rate-limit) instead of scattering raw `fetch()` calls.
- **Least privilege on the credentials SSRF could steal.** If an attacker does reach IMDS or a token store, scope those roles/tokens tightly. In this stack, the Supabase `service_role` key bypasses RLS — keep it out of any code path reachable from a URL-fetch primitive. See `28-supabase-rls` and `39-secrets-management`.
- **No rate limiting today on the investing POST endpoints** makes blind-SSRF probing cheaper; add rate limiting so an attacker can't sweep the internal network at speed. See `38-rate-limiting-and-dos`.

### Detection & Monitoring

- **Alert on outbound requests to internal/link-local/metadata IPs** from application workloads — any hit on `169.254.169.254` from app code is an incident.
- **Log the resolved destination of every server-side fetch** (host + resolved IP), not just the URL string, so rebinding and redirect pivots are visible.
- **Watch the image optimizer** for `/_next/image?url=` values pointing at IPs, `localhost`, private ranges, or non-image hosts.
- **Out-of-band canaries**: route an internal collaborator/DNS canary so blind-SSRF callbacks are detected even when nothing is returned to the attacker.
- **Static analysis**: Semgrep/CodeQL taint rules from request input to `fetch`/`http.get` sinks; flag user-influenced URLs reaching outbound calls. See `55-logging-monitoring-detection`.

## How to Apply

### Decision Checklist

1. Does this code path make a server-side request whose **destination** is influenced by user input (URL, hostname, image src, webhook, redirect)? If yes, it's an SSRF candidate.
2. Is the target chosen from a **fixed allowlist**, or from attacker-controllable data? It must be the former.
3. Do I validate the **resolved IP** (post-DNS) against internal/loopback/link-local ranges — and pin that IP for the actual connection (rebinding defense)?
4. Are **redirects** disabled or re-validated per hop, and is the **scheme** restricted to `http(s)`?
5. For Next.js: is `remotePatterns` a concrete allowlist with **no `**` wildcard**, and is the Next.js / OpenNext adapter patched (≥ 14.1.1; OpenNext past CVE-2025-6087)?
6. On AWS: is **IMDSv2 enforced** with hop limit 1? At the network layer, is **egress deny-by-default**?
7. Could a successful SSRF reach a privileged credential (IMDS role, `service_role` key, internal admin API)? If so, that path needs the hardest review.

### Common Mistakes

1. **Wildcarding `remotePatterns` (`hostname: "**"`).** This turns `/_next/image` into an open SSRF proxy and is shockingly common because the danger isn't obvious.
2. **Validating the hostname string instead of the resolved IP.** `internal.corp` or an IP literal in decimal/hex sails past a regex; resolve and check the actual IP.
3. **Resolving once for the check, then fetching by hostname.** DNS rebinding flips the second resolution to `127.0.0.1`. Pin the validated IP.
4. **Following redirects.** A permitted host 302-redirects to `169.254.169.254`; if you auto-follow, you're owned. Use `redirect: "manual"` and re-validate.
5. **Blocklisting only `127.0.0.1` and `localhost`.** You'll miss `0.0.0.0`, `[::1]`, `2130706433`, `[::ffff:127.0.0.1]`, link-local, and IPv6 unique-local.
6. **Leaving IMDSv1 enabled** on AWS components "because it works." One SSRF and your IAM credentials walk out the door.
7. **Treating SSRF as low-severity because it's "blind."** Blind SSRF still maps the internal network, hits unauthenticated services, and triggers side effects — and timing/status leaks plenty.
8. **Scattering raw `fetch()` of user URLs** across the codebase instead of funneling them through one hardened helper you can audit and patch.

### Integration with Other Topics

- `08-xss` / `11-security-headers-csp` — CSP `connect-src` limits *client-side* request targets; SSRF is the server-side analog and needs server-side egress allowlisting.
- `16-nextjs-middleware-authz` / `17-nextjs-server-actions` — Server Actions and Route Handlers are where user-influenced server `fetch()` lives; validate URLs there.
- `19-nextjs-route-handlers-ssrf` — the `/_next/image` SSRF surface, Route Handler outbound fetches, and a strict `remotePatterns` allowlist (cross-reference for the Next.js-specific deep dive).
- `34-owasp-api-top-10` — Zod-validate any URL/host field in the Hono API before it reaches an outbound call.
- `38-rate-limiting-and-dos` — rate limiting blunts blind-SSRF network sweeps; the investing POST endpoints currently lack it.
- `43-cloudflare-workers-pages-security` / `45-waf-ddos-bot` — egress controls, metadata isolation, and what the edge runtime can reach.
- `28-supabase-rls` / `39-secrets-management` — keep the RLS-bypassing `service_role` key and other secrets unreachable from any fetch primitive.
- `52-securing-vibecoded-checklist` — AI-generated code frequently emits raw `fetch(userUrl)` and wildcard image configs; review every outbound call.

## Resources

### Essential Reading

- OWASP Top 10:2025 — A01 Broken Access Control (SSRF folded in): https://owasp.org/Top10/2025/
- OWASP Server-Side Request Forgery Prevention Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html
- AWS — Use IMDSv2 (configuring the instance metadata service): https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-instance-metadata-service.html

### Online Resources

- CWE-918 (Server-Side Request Forgery): https://cwe.mitre.org/data/definitions/918.html
- PortSwigger Web Security Academy — SSRF: https://portswigger.net/web-security/ssrf
- Next.js SSRF advisory CVE-2024-34351 (`/_next/image`, fixed 14.1.1): https://github.com/vercel/next.js/security/advisories
- OpenNext Cloudflare SSRF advisory (CVE-2025-6087 / GHSA-rvpw-p7vw-wj3m): https://github.com/opennextjs/opennextjs-cloudflare/security/advisories/GHSA-rvpw-p7vw-wj3m
- Assetnote — Digging for SSRF in Next.js apps: https://www.assetnote.io/resources/research/digging-for-ssrf-in-nextjs-apps

### Practice Exercises

1. Stand up a local Next.js app with `remotePatterns: [{ hostname: "**" }]`, confirm `/_next/image?url=http://localhost:PORT/...` reaches an internal service (blind SSRF), then lock `remotePatterns` to a real allowlist and verify the probe fails.
2. Write a `safeFetch` helper that allowlists scheme+host, resolves and pins the IP, and disables redirects; feed it `http://2130706433/`, `http://[::ffff:127.0.0.1]/`, and a host that 302-redirects to `169.254.169.254`, and confirm all three are blocked.
3. Demonstrate DNS rebinding against a naive validator (resolve-then-fetch-by-name) using a short-TTL record that flips to `127.0.0.1`, then fix it with resolve-and-pin and re-test.
4. On a throwaway EC2 instance, retrieve IAM creds via IMDSv1, then enforce IMDSv2 with hop limit 1 and confirm the plain GET no longer returns credentials.
5. Audit the investing repo for every server-side `fetch()` whose URL or host derives from request input; list them and confirm each is allowlisted or routed through a hardened gateway.
