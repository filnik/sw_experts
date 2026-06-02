# Incident Response & Recovery

> **Category**: testing-monitoring-response · **Stack**: Cross · **OWASP/CWE**: OWASP Top 10:2025 A09 (Security Logging and Alerting Failures), CWE-778, CWE-223, CWE-532, CWE-117 · **Severity**: Critical · **Investing-relevance**: A leaked Supabase `service_role` key or `FULLSCAN_SECRET` is a single-secret breach that bypasses RLS for the whole DB — rotation speed is the only thing between "incident" and "catastrophe."

## Profile

### What It Is

Incident Response (IR) is the disciplined, pre-planned process you execute when a security event becomes a confirmed or suspected breach: detecting it, limiting damage, removing the attacker, restoring service, and learning from it. Recovery is the part that gets you back to a known-good, hardened state without reintroducing the compromise.

The classic model comes from **NIST SP 800-61 Rev. 2**, a four-phase lifecycle: **Preparation → Detection & Analysis → Containment, Eradication & Recovery → Post-Incident Activity**. Treat this as the historical/legacy framing — it is still a useful mental model and widely cited.

The current authority is **NIST SP 800-61 Rev. 3** (final, April 2025), which **replaces** Rev. 2 and reframes IR around the six **NIST CSF 2.0** functions: **Govern, Identify, Protect, Detect, Respond, Recover**. Govern and Identify/Protect formalize the "prepare" work as continuous, not a one-time setup; Detect/Respond/Recover map to the active incident. This file uses the colloquial lifecycle verbs (prepare, identify, contain, eradicate, recover, lessons learned) because they are what runbooks say, but maps them to CSF 2.0 where it matters.

IR is not a tool. It is a runbook, an on-call rotation, a communication tree, and a set of pre-authorized destructive actions (kill keys, revoke sessions, take an endpoint offline) that you have decided you are allowed to take *before* the 3 a.m. page.

### Why It Matters (impact / blast radius)

The cost of a breach is dominated by two variables you control during IR: **time-to-detect** and **time-to-contain**. A leaked admin credential that is rotated in 15 minutes is an embarrassing near-miss; the same credential live for three weeks is a data-exfiltration event with regulatory, legal, and reputational fallout.

Bad IR turns a small incident into a large one in predictable ways:

- **No containment plan** → the attacker pivots from one compromised Worker to the database, then to backups.
- **No rotation runbook** → the team argues at 3 a.m. about which key to rotate and what it will break, while the credential stays live.
- **Logging gaps (A09)** → you cannot answer "what did they touch?", so you must assume *everything* and notify *everyone*, maximizing legal exposure.
- **No legal/comms plan** → you blow statutory breach-notification deadlines (e.g., GDPR's 72 hours) or you tip off the attacker via a public commit/status page.
- **Blame culture** → engineers hide the root cause, so the same hole is exploited again.

For a small project like **investing**, the blast radius is concentrated. There is no rate limiting on the POST endpoints, the API uses the Supabase `service_role` key (which bypasses RLS), and `core/config.py` ships a hardcoded `FRED_API_KEY` fallback. A single leaked bearer token or service key is a full-database event. That concentration is exactly why a written rotation runbook is non-negotiable even for a two-person team.

### Where It Appears (affected stacks/components)

- **Edge/serverless**: Cloudflare Workers + Pages — secrets in Wrangler/env, no SSH host to "log into" and inspect; you rely entirely on logs and key revocation.
- **BaaS / database**: Supabase Postgres — `service_role` and `anon` keys, JWT secret, RLS policies. Rotating the JWT secret invalidates all sessions (a containment lever *and* a customer-impact event).
- **Third-party APIs**: Alpaca (trading), Telegram/Telethon, TruthSocial, X cookies, SimFin, Finnhub, FRED — each is a separate credential with its own rotation procedure and blast radius (Alpaca = money).
- **Source control**: GitHub — secret leaks in commit history, compromised CI tokens, malicious dependency injection.
- **Local infra**: macOS `launchd` daemons, `portfolio_state.json` (unencrypted real portfolio data), `.env` files on a developer laptop — endpoint compromise is an in-scope incident type.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10:2025 A09 — Security Logging and Alerting Failures** (renamed from the 2021 "Security Logging and Monitoring Failures"). Without adequate logging/alerting you cannot run IR at all.
- **CWE-778** Insufficient Logging · **CWE-223** Omission of Security-Relevant Information · **CWE-532** Insertion of Sensitive Information into Log File · **CWE-117** Improper Output Neutralization for Logs (log injection).
- **NIST SP 800-61 Rev. 3** (April 2025) — the current IR framework; Rev. 2 four-phase model is legacy.
- Worked example used below: **CVE-2021-44228 "Log4Shell"** (Apache Log4j2 JNDI RCE), affects **2.0-beta9 through 2.15.0** (NVD; the incomplete 2.15.0 fix is why 2.16.0/2.17.0 followed), fully fixed in **2.17.1**, CVSS 10.0, CWE-502 / CWE-917 — the canonical "drop everything, this is an incident" supply-chain event.

## Attack Surface & Techniques

### Attack Vectors

IR is triggered by a breach; the "attack surface" here is the set of failures that let an incident go undetected, unbounded, or unrecoverable.

- **Detection failure (A09 / CWE-778)**: auth failures, access-control denials, and server-side validation rejections are not logged, so brute force and enumeration are invisible.
- **Forensic-omission (CWE-223)**: logs lack the context (who, source IP, request ID, target resource) needed to scope the breach.
- **Secret sprawl**: the same key is reused across services with no inventory, so "rotate the key" becomes "rotate which key, where?" and containment stalls.
- **Backup compromise**: backups are writable by the same credential the attacker holds, or restoring a backup re-imports the attacker's persistence (a poisoned row, a malicious migration).
- **Tipping off the attacker**: rotating one credential while leaving a parallel access path open, or announcing the breach publicly before containment, lets the attacker dig in deeper.
- **Log tampering / log injection (CWE-117)**: attacker writes forged or CRLF-injected entries to corrupt the audit trail you depend on for scoping.

### Real-World Examples / CVEs

- **Log4Shell (CVE-2021-44228)** — December 2021. A trivial-to-exploit JNDI lookup RCE in Log4j2 (**2.0-beta9 through 2.15.0** per NVD, fully fixed in **2.17.1**). Overnight, every org ran the same IR loop: *identify* (does any service, including transitive deps, use a vulnerable Log4j?), *contain* (WAF rules, disable JNDI lookups), *eradicate* (upgrade to 2.17.1), *recover/verify*. Teams with a dependency inventory (SCA) answered "are we affected?" in hours; teams without it spent days. This is the textbook case for pre-built SBOM + an emergency-patch runbook.
- **Leaked cloud/CI credential pattern** (not a single CVE): the most common real incident for small teams is a credential committed to git or exposed in client-side config. For **investing**, the public envs `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` are *meant* to be public (RLS is the control). The incident scenario is leaking a *server-side* secret — `FULLSCAN_SECRET`, `GEOMONITOR_TOKEN`, or the Supabase `service_role` key — into a commit, a log line, or a client bundle.

### Threat Model (who, what, severity)

| Actor | Goal | Entry point | Severity |
|---|---|---|---|
| Opportunistic scanner/bot | Find any leaked secret or unpatched RCE | git history, exposed endpoints, vulnerable deps | High |
| Credential thief | Use a leaked key before it's rotated | committed `.env`, CI log, client bundle | Critical |
| Targeted attacker | Exfiltrate data, establish persistence | compromised dependency, stolen `service_role` key | Critical |
| Malicious/compromised insider | Abuse legitimate access, cover tracks (CWE-117) | direct DB/API access, log tampering | High |
| Security researcher (friendly) | Responsibly disclose a found flaw | your `security.txt` / disclosure channel | Medium |

The friendly researcher is in the threat model on purpose: if you have no coordinated-disclosure channel, a good-faith report gets ignored or turns into a public 0-day. Handling disclosure well is part of IR.

## Mitigations

### Primary Defenses

- [ ] **Write the IR plan before you need it.** One page: roles (incident commander, comms lead, scribe), severity definitions (SEV1–SEV3), escalation contacts, and pre-authorized destructive actions. Store it where it's reachable when prod is down (not only in the system that's down).
- [ ] **Maintain a secret inventory.** Every credential, where it lives, what it can touch, blast radius, and its rotation procedure. This is the prerequisite for a usable rotation runbook.
- [ ] **Write and rehearse a key/secret rotation runbook** (see the explicit runbook below). Rotation under pressure must be a checklist, not improvisation.
- [ ] **Ensure logging answers IR questions (counter A09/CWE-778/CWE-223).** Log auth failures, access-control denials, and validation rejections with timestamp, request ID, source IP, principal, and target resource — centralized and queryable.
- [ ] **Make backups immutable and tested.** Separate credentials, point-in-time recovery, and a *practiced* restore. An untested backup is a hope, not a control.
- [ ] **Publish a coordinated-disclosure policy** (`/.well-known/security.txt`) so researchers reach you privately.
- [ ] **Run tabletop exercises** at least quarterly; verify the runbooks survive contact with a realistic scenario.
- [ ] **Run blameless post-mortems** with tracked, owned remediation actions and due dates.

### Secure Code Patterns

**Pre-build the kill switch.** You cannot contain what you cannot disable. Give every privileged path a fast, pre-authorized off switch. For investing's bearer-protected endpoints, allow an instant deny via env without a redeploy:

```typescript
// api/src/services/auth.ts
import { timingSafeEqual } from 'node:crypto';

// BAD: only checks the bearer; no break-glass disable, no audit on failure.
// During an incident you must redeploy code just to lock an endpoint.
export function badAuth(req: Request, secret: string): boolean {
  const token = req.headers.get('authorization')?.replace('Bearer ', '');
  return token === secret; // also: non-timing-safe (==) leaks length/prefix
}
```

```typescript
// api/src/services/auth.ts
// GOOD: timing-safe compare, a break-glass KILL flag, and a structured
// audit log on every failure (feeds detection — counters CWE-778).
function safeEqual(a: string, b: string): boolean {
  const ab = Buffer.from(a);
  const bb = Buffer.from(b);
  if (ab.length !== bb.length) return false; // length check is non-secret
  return timingSafeEqual(ab, bb);
}

export function checkBearer(
  req: Request,
  env: { FULLSCAN_SECRET: string; KILL_REGEN?: string },
  route: string,
): boolean {
  // Break-glass: set KILL_REGEN=1 to instantly disable, no redeploy.
  if (env.KILL_REGEN === '1') {
    logSecurityEvent({ event: 'endpoint_killed', route, decision: 'deny' });
    return false;
  }
  const header = req.headers.get('authorization') ?? '';
  const token = header.startsWith('Bearer ') ? header.slice(7) : '';
  const ok = token.length > 0 && safeEqual(token, env.FULLSCAN_SECRET);
  if (!ok) {
    logSecurityEvent({
      event: 'auth_failure',
      route,
      ip: req.headers.get('cf-connecting-ip') ?? 'unknown',
      ts: new Date().toISOString(),
      decision: 'deny',
    });
  }
  return ok;
}
```

**Make rotation a config swap, never a code change.** Read secrets from the environment with no hardcoded fallback, so rotation never requires a deploy and a leaked key has no second life in source.

```python
# core/config.py
# BAD: hardcoded fallback secret. It lives forever in git history; rotating
# the real key does nothing because this default still works. (anti-pattern)
FRED_API_KEY = os.getenv("FRED_API_KEY", "ab12cd34ef56...")  # leaked-forever
```

```python
# core/config.py
# GOOD: required from env, fail fast, no embedded secret to rotate around.
def require_secret(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Missing required secret {name!r}. "
            "Set it in the environment; do not hardcode."
        )
    return value

FRED_API_KEY = require_secret("FRED_API_KEY")
```

### The Key/Secret Rotation Runbook

This is the artifact most teams skip and most need at 3 a.m. Keep it short, ordered, and specific to your secrets. Template, then a worked example.

**Generic rotation procedure (every secret):**

1. **Detect & classify.** Which secret, where leaked (git, log, bundle, third party), blast radius? Open a SEV ticket; assign an incident commander.
2. **Issue a new credential** *before* killing the old one when the platform supports overlap (zero-downtime). Where it doesn't (single-valued tokens), accept brief downtime and proceed.
3. **Deploy the new value** to every consumer (Workers env, Pages env, CI, local daemons). For investing, that's Cloudflare Worker secrets, Pages env, and any `launchd` plist env.
4. **Revoke the old credential** at the source. Rotation is not done until the old value is *dead*, not just unused.
5. **Verify**: confirm services authenticate with the new value and that the old value now fails (test it explicitly).
6. **Hunt for abuse**: review logs for use of the old credential between leak and revocation. Scope the breach from what it touched.
7. **Purge the leak source**: rewrite git history if needed (and assume it was already scraped — rotate regardless), scrub logs, remove from bundles.
8. **Record** time-to-detect and time-to-contain in the post-mortem.

**Worked example — investing secret map:**

| Secret | Consumers | Rotation action | Side effect / blast radius |
|---|---|---|---|
| Supabase `service_role` key | API Worker writes | Reset in Supabase dashboard → update Worker secret → verify | Bypasses RLS; full-DB write access. Highest priority. |
| Supabase JWT secret | All user sessions | Rotate JWT secret in Supabase | **Logs out every user** — containment lever, customer impact |
| `anon` key | Public client | Reset → redeploy Pages env | Public anyway; RLS is the real control |
| `FULLSCAN_SECRET` | `POST /api/regenerate` | New value → Worker secret → revoke old | Endpoint triggers full scans; abuse = cost/DoS |
| `GEOMONITOR_TOKEN` | `POST /api/geomonitor/event` | New value → Worker secret → revoke old | Event injection into pipeline |
| Alpaca API key/secret | Python CLI | Rotate in Alpaca, update `.env` | **Trading/money** — treat as Critical |
| Telegram / X cookies / Finnhub / SimFin / FRED | Python CLI | Per-provider rotation | Data-source access; rate-limit/cost impact |

Because the API uses the `service_role` key, treat *any* suspicion of API or Worker-env compromise as a `service_role` rotation event — there is no partial blast radius to fall back on.

### Defense in Depth

- **Least privilege shrinks the runbook.** If the API used scoped keys instead of `service_role` for everything, a leak would compromise less and rotation would be safer. Drive toward scoped credentials so the *next* incident is smaller.
- **Rate limiting is containment.** investing's POST endpoints have none — add it (Cloudflare WAF / Worker rate limiting). It blunts credential abuse before you've even noticed.
- **Immutable, separately-credentialed backups** so the attacker who holds your prod key cannot also delete or poison your recovery path.
- **Network/edge controls**: CORS allow-list, WAF managed rules — fast levers you can tighten during containment without a redeploy.
- **Pre-authorized destructive actions.** Decide *now* that the incident commander may rotate the JWT secret (logging out all users) without a meeting. Pre-authorization is what makes containment fast.

### Detection & Monitoring

You cannot run IR without detection; this is the direct mitigation for A09.

- **Centralize logs** off the box being attacked (Cloudflare Logpush / external sink). Local-only logs disappear when the host is compromised.
- **Alert on the right signals**: spikes in `auth_failure`, use of a credential you just rotated, first-seen source IPs on privileged endpoints, error-rate spikes, unexpected `service_role` writes.
- **Sanitize log input (CWE-117)**: never interpolate raw user input into a log line; strip/encode CR/LF so an attacker can't forge entries.
- **Never log secrets or PII (CWE-532)**: scrub tokens, keys, cookies, and portfolio data from logs. A breach of your log store should not itself be a secret breach.
- **Tamper-resistance**: append-only/immutable log storage so an attacker (CWE-117) can't rewrite the trail you scope the breach with.

```python
# logging utility
# BAD: logs the bearer token and raw user input. The log store is now a
# secret store (CWE-532) and is log-injectable (CWE-117).
logger.info(f"auth attempt user={user_input} token={bearer}")
```

```python
# logging utility
# GOOD: structured fields, no secret, CRLF-stripped untrusted values.
def safe_field(v: str) -> str:
    return v.replace("\r", "").replace("\n", "")[:256]

logger.info(
    "auth_attempt",
    extra={
        "event": "auth_failure",
        "principal": safe_field(user_input),
        "source_ip": safe_field(source_ip),
        # token deliberately omitted
        "decision": "deny",
    },
)
```

## How to Apply

### Decision Checklist

- **Do we have a one-page IR plan with named roles and a reachable copy?** If no, write it today — it's an afternoon, not a project.
- **Can we list every secret and its blast radius from memory or a doc?** If no, build the secret inventory first; the rotation runbook depends on it.
- **If a key leaked right now, do we know the exact steps to rotate it and what breaks?** If no, write the rotation runbook per-secret.
- **Can our logs answer "what did the attacker touch?"** If no, fix logging (A09) before anything else — undetectable incidents are unbounded incidents.
- **Have we ever restored from backup?** If no, schedule a restore drill; an untested backup is not a recovery plan.
- **Is there a private channel for security researchers (`security.txt`)?** If no, publish one.
- **When did we last run a tabletop?** If "never," run one this quarter.

### Common Mistakes

1. **No runbook, improvising at 3 a.m.** Decisions made under panic are slow and wrong. Pre-write and pre-authorize.
2. **Rotating the value but never revoking the old one.** The leaked key stays live; you've changed nothing for the attacker. Revocation + an explicit "old key now fails" test is mandatory.
3. **Hardcoded secret fallbacks** (investing's `FRED_API_KEY` default). They make rotation a lie and live forever in git history.
4. **Treating a leaked secret as "probably not scraped."** Assume any secret that touched a public surface is already harvested — rotate unconditionally.
5. **Containment that tips off the attacker.** Public status-page disclosure or a "fix the vuln" commit before you've closed all access paths invites them to dig in.
6. **Logging secrets/PII (CWE-532)**, so your incident logs become a second breach.
7. **Blameful post-mortems.** Engineers stop surfacing root causes; the same hole recurs. Blame the system, never the person.
8. **No backup-restore drill.** Discovering your backup is unrestorable *during* recovery is the worst possible time.
9. **Eradicating symptoms, not root cause.** You rotate the key but never find *how* it leaked (the committed `.env`, the verbose log), so it leaks again next week.

### Integration with Other Topics

- **53-sast-dast-tools / 54-secure-code-review**: SCA produces the dependency inventory that answers "are we affected?" in a Log4Shell-class event — the heart of the *identify* phase.
- **39-secrets-management** and **40-dependency-supply-chain**: secret scanning (TruffleHog, Gitleaks, GitHub Secret Protection) is your primary leak-*detection* trigger; this file is what you do after it fires.
- **55-logging-monitoring-detection**: the detection/A09 backbone IR depends on — without it, this runbook has nothing to act on.
- **28-supabase-rls**: explains why a `service_role` leak is full-DB-critical (it bypasses RLS) and why JWT-secret rotation logs everyone out.
- **16-nextjs-middleware-authz** and **11-security-headers-csp**: the auth/edge controls you tighten during containment.
- **52-securing-vibecoded-checklist**: the preventive checklist; this file is the response side of the same coin.
- **57-60 (experts-standards)**: NIST SP 800-61 Rev. 3 and CSF 2.0 mappings live alongside the broader compliance guidance.

## Resources

### Essential Reading

- **NIST SP 800-61 Rev. 3** — *Incident Response Recommendations and Considerations for Cybersecurity Risk Management* (April 2025). The current authority; maps IR to CSF 2.0's Govern/Identify/Protect/Detect/Respond/Recover.
- **NIST SP 800-61 Rev. 2** — the legacy four-phase lifecycle; still a clean mental model.
- **OWASP Top 10:2025 A09 — Security Logging and Alerting Failures** — why detection is the foundation of IR.
- **SANS Incident Handler's Handbook** — the practical PICERL field guide (Preparation, Identification, Containment, Eradication, Recovery, Lessons Learned).
- **Google SRE Book — "Postmortem Culture: Learning from Failure"** — the canonical blameless post-mortem doctrine.

### Online Resources

- https://csrc.nist.gov/pubs/sp/800/61/r3/final — NIST SP 800-61 Rev. 3
- https://owasp.org/Top10/2025/ — OWASP Top 10:2025
- https://owasp.org/Top10/2021/A09_2021-Security_Logging_and_Monitoring_Failures/ — prior A09 edition (renamed in 2025)
- https://cwe.mitre.org/data/definitions/1355.html — CWE category behind OWASP A09
- https://nvd.nist.gov/vuln/detail/CVE-2021-44228 — Log4Shell, the canonical IR drill
- https://securitytxt.org/ — `security.txt` for coordinated disclosure
- https://www.first.org/cvss/ — severity scoring for triage

### Practice Exercises

1. **Write the rotation runbook.** Produce the investing secret map above for your own project: every credential, its consumers, exact rotation steps, and blast radius. Time how long it takes you to do a real rotation of one low-risk key.
2. **Run a Log4Shell tabletop.** Scenario: a critical RCE drops in a transitive dependency at 9 a.m. Walk identify → contain → eradicate → recover. Did anyone know your full dependency tree? How long to confirm impact?
3. **Break-glass drill.** Implement and test the `KILL_REGEN` switch from the secure pattern above. Confirm you can disable a privileged endpoint with no redeploy, and that the action is logged.
4. **Restore drill.** Restore your database from backup into a throwaway environment. Did it work? How long? Did it re-import anything you didn't expect?
5. **Blameless post-mortem.** Take a past real bug or near-miss and write the post-mortem: timeline, root cause (system, not person), what detected it, and tracked remediation actions with owners and due dates.
