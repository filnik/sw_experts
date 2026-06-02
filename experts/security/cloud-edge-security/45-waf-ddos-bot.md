# WAF, DDoS & Bot Protection

> **Category**: cloud-edge-security · **Stack**: Cloud · **OWASP/CWE**: OWASP A05:2021 Security Misconfiguration · A03:2021/A05:2025 Injection · CWE-693 (Protection Mechanism Failure) · CWE-770 (Allocation of Resources Without Limits or Throttling) · CWE-799 (Improper Control of Interaction Frequency) · **Severity**: High · **Investing-relevance**: The Cloudflare Pages frontend and `api.stockpickers.app` Worker sit behind Cloudflare's edge — WAF, DDoS, Bot Management and Rate Limiting are the only network-layer defenses for `POST /api/regenerate` and `/api/geomonitor/event`, which today have **no application-level rate limiting**.

## Profile

### What It Is

A **Web Application Firewall (WAF)** inspects HTTP(S) requests at the edge and blocks, challenges, or logs those matching attack signatures (SQLi, XSS, path traversal, SSRF, known-bad payloads) before they reach your origin. **DDoS protection** absorbs and filters volumetric and protocol attacks across the network and application layers. **Bot management** scores each request's likelihood of being an automated client and lets you gate scrapers, credential-stuffers, and inventory bots. **Rate limiting** caps request frequency per client/key to stop brute force, scraping, and abuse.

On Cloudflare these are distinct but composable systems evaluated in a defined order:

1. **WAF custom rules** (your hand-written logic) →
2. **WAF managed rules** (Cloudflare Managed Ruleset + **Cloudflare OWASP Core Ruleset**) →
3. **Rate Limiting rules** (the `http_ratelimit` phase, after custom rules) →
4. **DDoS managed rulesets** (L3/L4 network-layer + L7 HTTP DDoS, always-on on all plans).

The **Cloudflare OWASP Core Ruleset** is Cloudflare's implementation of the **OWASP ModSecurity Core Rule Set (CRS) v3.3.0**. It uses **anomaly scoring**: each matching rule adds to a per-request score, and the request is acted on when the score crosses a threshold. You tune aggressiveness with **Paranoia Levels PL1–PL4** (PL4 strictest, most false positives) and a **score threshold** (Low = 60, Medium = 40, High = 25 — a *lower* threshold blocks more aggressively).

### Why It Matters (impact / blast radius)

- **Availability**: An unprotected L7 endpoint can be flooded into exhaustion. Your `POST` endpoints invoke expensive work (scan regeneration, Supabase `service_role` writes) — a few thousand requests/minute can drive Worker CPU cost, Supabase load, and downstream API quota (Alpaca, Finnhub, FRED) into the ground.
- **Cost (economic DoS)**: On metered platforms, an attacker doesn't need to take you down — just make you pay. Bot traffic and L7 floods inflate Worker invocations, Supabase egress, and third-party API bills.
- **Data exposure**: A WAF is a compensating control for injection/SSRF bugs in code you haven't fixed yet. It catches generic payloads (`' OR 1=1`, `../../etc/passwd`, `<script>`) but is **not** a substitute for parameterized queries, input validation, or auth.
- **Account abuse**: Without rate limiting + bot scoring, login/OAuth and token-bearing endpoints are open to credential stuffing and token brute force.
- **Scraping / IP theft**: For an investing product, your `picks` and scan output are the product. Bots scraping public scan runs (`is_public=true`) at scale is a business risk, not just a security one.

Blast radius scales with how much real work an unauthenticated request triggers and how privileged the path behind it is. The `/api/regenerate` path — bearer-protected but unthrottled — is the worst case: one leaked token plus no rate limit equals unbounded expensive writes.

### Where It Appears (affected stacks/components)

- **Edge platforms**: Cloudflare (Pages/Workers), AWS WAF + Shield + CloudFront, Azure Front Door/WAF, GCP Cloud Armor, Fastly, Akamai. Concepts transfer; rule syntax and phase ordering do not.
- **L7 HTTP endpoints**: every public route — `GET /health`, the two `POST` endpoints, all Next.js routes and middleware-gated pages.
- **L3/L4**: SYN floods, UDP/amplification, ACK floods — handled by the network-layer DDoS ruleset, mostly transparent to app developers but worth understanding.
- **Auth & form endpoints**: login, OAuth callback, password reset, token-bearing APIs — the highest-value targets for bots and rate-based attacks.
- **Asset/cost-heavy routes**: image optimization (`/_next/image`), search, report generation, anything fanning out to paid APIs.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP A05:2021 Security Misconfiguration** — a missing/misconfigured WAF or absent rate limiting is a classic misconfiguration. (2025 RC1 keeps Security Misconfiguration as A02; treat 2025 numbering as draft.)
- **CWE-693 — Protection Mechanism Failure**: WAF bypass, fail-open behavior, or rules that never trigger.
- **CWE-770 — Allocation of Resources Without Limits or Throttling**: the precise mapping for "no rate limiting on expensive endpoints."
- **CWE-799 — Improper Control of Interaction Frequency**: brute force / credential stuffing enabled by missing rate limits.
- **OWASP ModSecurity Core Rule Set (CRS) v3.3.0** — the upstream of Cloudflare's OWASP Core Ruleset.
- Cloudflare docs: [OWASP Core Ruleset](https://developers.cloudflare.com/waf/managed-rules/reference/owasp-core-ruleset/) · [DDoS managed rulesets](https://developers.cloudflare.com/ddos-protection/managed-rulesets/).

## Attack Surface & Techniques

### Attack Vectors

- **L7 HTTP flood**: high-volume valid-looking GET/POST to a cheap-to-send, expensive-to-serve route. Defeats naive IP blocking because attackers rotate IPs (botnets, residential proxies).
- **L3/L4 volumetric**: SYN/UDP/ICMP/amplification floods aiming to saturate bandwidth or connection tables below the HTTP layer.
- **Slow attacks**: Slowloris-style (slow headers/body) and slow-read, holding connections open to exhaust concurrency.
- **WAF evasion**: payload obfuscation (URL/Unicode/double encoding, case mixing, comment injection, JSON/multipart smuggling, oversized bodies the WAF skips), HTTP request smuggling, and finding routes/parameters the ruleset doesn't inspect.
- **Bot abuse**: credential stuffing, scraping, scalping, carding (testing stolen cards), and fake-signup spam — increasingly from "headful" automation (Puppeteer/Playwright with real browser fingerprints) that beats simple UA/JS checks.
- **Rate-limit bypass**: rotating IPs, spoofing `X-Forwarded-For`/`CF-Connecting-IP` (only trust the edge-provided one), or distributing across keys when the limit is keyed too narrowly.
- **Economic / "fail-open" abuse**: forcing the WAF to fail open under load, or targeting endpoints the WAF doesn't sit in front of (e.g., direct-to-origin if the origin IP leaks and isn't locked to the edge).
- **Origin IP exposure**: if your origin's real IP is discoverable (DNS history, SSRF, leaked headers), attackers route *around* the edge entirely — the single most common way edge protections are neutralized.

### Real-World Examples / CVEs

- **CVE-2025-6087** (CVSS 7.8, High) — **SSRF via `/_next/image`** in `@opennextjs/cloudflare` < 1.3.0 and `create-cloudflare` (c3) < 2.49.3. The image-optimization endpoint could be coerced into fetching arbitrary URLs. **Fixed in `@opennextjs/cloudflare` 1.3.0 / `create-cloudflare` 2.49.3.** Directly relevant: a Next.js-on-Cloudflare-Pages stack is exactly this code path. A WAF custom rule restricting `/_next/image?url=` to an allowlist is a useful compensating control, but **upgrading is the fix** — do not rely on the WAF alone for a known SSRF.
- **Wrangler dev-server advisories (2023)** — **GHSA-cfph-4qqh-w828** and **GHSA-8c93-4hch-xgxp**: arbitrary file read / path traversal in the local dev server. Local-only, but a reminder that the dev tooling itself is attack surface.
- **Miniflare SSRF (2023)** — **GHSA-fwvg-2739-22v7**: SSRF in the local Workers simulator.
- **Pattern (no single CVE)**: WAF rules that are deployed in **"Log" / detection-only mode** and never promoted to "Block" — extremely common. The WAF is "on," dashboards look healthy, and nothing is actually being stopped.

> Verify versions before acting: the only CVE I assert here with affected/fixed versions is **CVE-2025-6087** (fixed in 1.3.0 / 2.49.3), which is in the verified brief. Do not invent IDs or versions for other issues.

### Threat Model (who, what, severity)

| Actor | Capability | Goal | Severity |
|---|---|---|---|
| Opportunistic scanner/botnet | Mass automated probes, generic payloads | Find any exploitable bug; commodity DDoS | Medium |
| Scraper / competitor | Distributed, browser-like bots | Harvest `picks`/scan data, IP theft | Medium–High |
| Credential-stuffing crew | Large credential lists, proxy pools | Account takeover via OAuth/login abuse | High |
| Targeted DDoS extortionist | Rented L3/4 + L7 capacity | Take you offline / ransom | High |
| Cost-abuse attacker | Modest sustained L7 to expensive routes | Inflate Worker/Supabase/API bills (economic DoS) | High |
| Skilled attacker w/ origin IP | Direct-to-origin requests | Bypass the entire edge | Critical |

## Mitigations

### Primary Defenses

- [ ] **Deploy the WAF in Block (not just Log) mode** once tuned. Start in Log, measure for a few days, then promote. A detection-only WAF is theater.
- [ ] **Enable the Cloudflare Managed Ruleset + OWASP Core Ruleset.** Begin at **Paranoia Level 1** with a moderate score threshold (Medium = 40), watch false positives, then raise PL or lower the threshold deliberately.
- [ ] **Keep L3/4 and L7 DDoS managed rulesets enabled** (default-on on all Cloudflare plans). Don't disable rules without a documented reason.
- [ ] **Add rate-limiting rules to every state-changing and expensive endpoint** — especially `POST /api/regenerate` and `POST /api/geomonitor/event`, which currently have none. Key by a meaningful identifier (bearer/JWT subject where present, else edge-provided client IP), not by something the client can forge.
- [ ] **Enable Bot Management / Bot Fight Mode** and gate sensitive routes on `cf.bot_management.score` in custom rules.
- [ ] **Lock the origin to the edge.** Restrict the Worker/origin so it only accepts traffic from Cloudflare (Authenticated Origin Pulls / Cloudflare Tunnel / allowlisted IPs). Never leak the origin IP.
- [ ] **Validate `Host`/method/content-type** at the edge; drop requests for routes/methods you don't serve.
- [ ] **Use challenges (Managed Challenge / JS Challenge), not hard blocks**, for ambiguous traffic so you don't lock out real users.
- [ ] **Treat the WAF as defense-in-depth, never the only control.** Parameterize queries, validate input (Zod), authn/authz, and patch known CVEs regardless of WAF coverage.

### Secure Code Patterns

**WAF + bot custom rule** — gate an expensive POST on bot score and require the bearer path (Cloudflare Rules expression language):

```text
# BAD: route is wide open at the edge; one valid token + a script = unbounded expensive writes.
# (no custom rule, no rate limit rule, no bot gate)

# GOOD: challenge likely-bot traffic to the regenerate endpoint; let good clients through to app auth.
(http.request.uri.path eq "/api/regenerate"
  and http.request.method eq "POST"
  and cf.bot_management.score lt 30)
# Action: Managed Challenge   (or Block for score < 2 = definitely automated)
```

**Rate Limiting rule** for an unthrottled endpoint (conceptually, configured in the `http_ratelimit` phase):

```text
# BAD: relying on application code that has no rate limiting at all (current /api/* state).

# GOOD: Rate Limiting rule
#   When:      http.request.uri.path eq "/api/regenerate" and http.request.method eq "POST"
#   Counting:  characteristics = [ip.src]  (edge-provided), period = 60s
#   Rate:      e.g. 5 requests / 60s
#   Action:    Block for 600s, response 429
# Add a second, stricter org-wide limit so distributed callers still hit a ceiling.
```

**Defense-in-depth at the application layer** — the WAF/rate limit is the outer ring, but the Worker should still throttle and validate (Hono example):

```typescript
// BAD: no per-caller throttle, trusting a client-supplied header for identity, no edge IP.
app.post("/api/regenerate", async (c) => {
  const id = c.req.header("x-client-id"); // forgeable
  await regenerate(); // unbounded
  return c.json({ ok: true });
});
```

```typescript
// GOOD: defense-in-depth. WAF/RL is the first ring; the Worker adds its own limiter
// keyed on the EDGE-provided IP (cf-connecting-ip), plus the existing timing-safe bearer check.
import { timingSafeEqual } from "node:crypto";

function authorized(req: Request, secret: string): boolean {
  const got = (req.headers.get("authorization") ?? "").replace(/^Bearer\s+/i, "");
  const a = new TextEncoder().encode(got);
  const b = new TextEncoder().encode(secret);
  return a.byteLength === b.byteLength && timingSafeEqual(a, b);
}

app.post("/api/regenerate", async (c) => {
  if (!authorized(c.req.raw, c.env.FULLSCAN_SECRET)) return c.json({ error: "unauthorized" }, 401);
  // cf-connecting-ip is set by Cloudflare and cannot be spoofed by the client.
  const ip = c.req.header("cf-connecting-ip") ?? "unknown";
  if (await tooMany(c.env.RL_KV, `regen:${ip}`, 5, 60)) {
    return c.json({ error: "rate limited" }, 429);
  }
  // ...Zod-validate body, then do the expensive work.
  return c.json({ ok: true });
});
```

**Compensating control for the `/_next/image` SSRF class** — useful while you upgrade, not instead of upgrading:

```text
# GOOD (interim): restrict the image optimizer to your own origin until @opennextjs/cloudflare >= 1.3.0 is deployed.
(http.request.uri.path eq "/_next/image"
  and not http.request.uri.query contains "url=https%3A%2F%2Fyour-allowed-host")
# Action: Block
# THEN: upgrade @opennextjs/cloudflare to >= 1.3.0 (CVE-2025-6087) and remove the crutch.
```

### Defense in Depth

- **Validate input in code (Zod), parameterize queries, enforce RLS** — the WAF catches generic payloads, not your specific logic bugs.
- **Layered rate limits**: a per-IP limit *and* a global/endpoint ceiling so distributed attacks still hit a wall.
- **Caching + static delivery**: serve cacheable responses from the edge so floods hit cache, not origin/Supabase.
- **Authenticated Origin Pulls / Tunnel**: make the origin reachable only via Cloudflare.
- **Graceful degradation**: timeouts, circuit breakers, and queueing for downstream APIs (Alpaca/Finnhub/FRED) so one upstream slowdown doesn't cascade.
- **Fail closed where it matters**: if bot scoring is unavailable, decide deliberately whether ambiguous traffic is challenged or allowed — don't let "fail open" be an accident.

### Detection & Monitoring

- **Watch WAF/Security Events**: blocked vs. challenged vs. allowed, top rules firing, top source ASNs/countries. A sudden spike in *allowed* anomalous traffic often means an evasion or a route the ruleset doesn't cover.
- **Alert on 429 rate and rate-limit-rule hits** — both a sign of attack and of a too-tight limit harming real users.
- **Track bot-score distribution** over time; a shift toward low scores on auth/expensive routes is an early credential-stuffing/scraping signal.
- **Monitor origin/Supabase/3rd-party-API load and cost**, not just request counts — economic DoS shows up in the bill before it shows up as downtime.
- **Log the matched rule + action + ray ID** so blocked legitimate users can be diagnosed quickly (key to fixing false positives fast).
- **Synthetic checks from outside the edge** to confirm DDoS/WAF aren't silently failing open.

## How to Apply

### Decision Checklist

1. **Which endpoints do expensive or privileged work?** Those get rate limits and bot gates first (`/api/regenerate`, `/api/geomonitor/event`).
2. **Block or Challenge?** Hard-block only unambiguous attacks; challenge ambiguous traffic to avoid false positives.
3. **What Paranoia Level / score threshold?** Start PL1 / Medium; tighten only with false-positive data in hand.
4. **How is the rate limit keyed?** Prefer authenticated identity; fall back to the *edge-provided* IP (`cf-connecting-ip`), never client headers.
5. **Is the origin locked to the edge?** If not, every other control is bypassable — fix this first.
6. **Detection-only or enforcing?** Confirm rules are actually in Block/Challenge mode, not stuck in Log.
7. **Any known CVE on a route?** (e.g., `/_next/image`) — patch the code; the WAF rule is only a stopgap.
8. **What's the false-positive budget?** Decide who reviews blocked-legit reports and how fast.

### Common Mistakes

1. **Leaving the WAF in Log/detection mode** and assuming it's protecting you.
2. **No rate limiting on expensive POST endpoints** — exactly the current `api.stockpickers.app` state; a leaked `FULLSCAN_SECRET` plus no throttle is unbounded cost.
3. **Treating the WAF as a substitute for fixing code** — SQLi/SSRF/XSS get patched, not just signature-blocked.
4. **Keying rate limits or identity on client-controllable headers** (`X-Forwarded-For`, custom `x-client-id`) instead of `cf-connecting-ip`.
5. **Leaking the origin IP** (DNS history, SSRF, debug headers) so attackers bypass the edge entirely.
6. **Cranking Paranoia Level to PL4 on day one**, generating a flood of false positives, then disabling the ruleset in frustration.
7. **Hard-blocking instead of challenging**, locking out real users on borderline scores.
8. **Geo/IP allowlists that break legitimate users** (VPNs, mobile carriers, travel) — use them as a signal, rarely as a hard gate.
9. **Forgetting OPTIONS/preflight and HEAD** in rule logic, so non-GET/POST methods slip through unmatched.

### Integration with Other Topics

- **16-nextjs-middleware-authz** — `web/middleware.ts` runs at the edge too; WAF/rate-limit decisions complement (don't replace) middleware authz.
- **11-security-headers-csp** — edge is the right place to enforce response headers alongside WAF rules.
- **28-supabase-rls** — RLS is the last line if the WAF is bypassed; the Worker's `service_role` writes are exactly what you don't want reachable by an unthrottled flood.
- **34-37 (api-auth-security)** — rate limiting is core to brute-force/credential-stuffing defense; pair with the timing-safe bearer check in `src/services/auth.ts`.
- **39-42 (secrets-supply-chain)** — CVE-2025-6087 lives at the dependency layer; WAF rules are a stopgap until you patch.
- **43-cloudflare-workers-pages-security / 44-serverless-edge-security** — edge CPU/memory limits shape how much per-request defense logic you can run; lean on platform WAF/RL rather than heavy in-Worker checks.
- **46-cors-and-network** — CORS and WAF both live at the edge boundary; don't let a permissive CORS policy undo a strict WAF.
- **52-securing-vibecoded-checklist** — "is there a WAF and rate limiting on expensive endpoints?" belongs on the go-live checklist.
- **53-56 (testing-monitoring-response)** — WAF/bot/RL telemetry feeds incident detection and response.

## Resources

### Essential Reading

- Cloudflare — [OWASP Core Ruleset](https://developers.cloudflare.com/waf/managed-rules/reference/owasp-core-ruleset/) (anomaly scoring, Paranoia Levels, thresholds).
- Cloudflare — [DDoS managed rulesets](https://developers.cloudflare.com/ddos-protection/managed-rulesets/) (L3/4 + HTTP/L7).
- OWASP — [ModSecurity Core Rule Set (CRS) project](https://coreruleset.org/) (upstream of Cloudflare's OWASP ruleset).
- OWASP — [Top 10 2021 A05 Security Misconfiguration](https://owasp.org/Top10/2021/) and the [2025 RC1 list](https://owasp.org/Top10/).
- CWE — [CWE-770](https://cwe.mitre.org/data/definitions/770.html), [CWE-799](https://cwe.mitre.org/data/definitions/799.html), [CWE-693](https://cwe.mitre.org/data/definitions/693.html).

### Online Resources

- Cloudflare — [Rate limiting rules](https://developers.cloudflare.com/waf/rate-limiting-rules/) and the `http_ratelimit` phase.
- Cloudflare — [Bot Management](https://developers.cloudflare.com/bots/) and `cf.bot_management.score`.
- Cloudflare — [Authenticated Origin Pulls](https://developers.cloudflare.com/ssl/origin-configuration/authenticated-origin-pull/) (lock origin to the edge).
- OWASP — [Automated Threats to Web Applications (OAT taxonomy)](https://owasp.org/www-project-automated-threats-to-web-applications/) for naming bot abuse precisely.
- GitHub Advisory — [GHSA for CVE-2025-6087](https://github.com/advisories) (`@opennextjs/cloudflare` SSRF).

### Practice Exercises

1. **Tune without locking users out**: deploy the OWASP ruleset in Log mode, replay legitimate `investing` traffic, identify the top false-positive rules, and write targeted exceptions before flipping to Block.
2. **Rate-limit `/api/regenerate`**: add per-IP (5/60s) and global ceilings keyed on `cf-connecting-ip`; verify a forged `X-Forwarded-For` cannot bypass it.
3. **Bot gate**: write a custom rule that Managed-Challenges `cf.bot_management.score < 30` on the POST endpoints; confirm a Playwright script gets challenged while a normal browser passes.
4. **Origin lockdown drill**: confirm the Worker/origin rejects requests that don't come through Cloudflare; try to reach it directly and verify it fails.
5. **CVE response**: simulate the `/_next/image` SSRF — add the interim WAF rule, then upgrade `@opennextjs/cloudflare` to ≥ 1.3.0 and remove the rule, documenting both steps.
6. **Economic-DoS tabletop**: model the cost of 100k unthrottled `/api/regenerate` hits across Worker invocations, Supabase load, and paid-API quota; decide which limits cap the bill.
