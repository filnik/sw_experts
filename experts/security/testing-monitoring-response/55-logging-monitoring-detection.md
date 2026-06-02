# Security Logging, Monitoring & Detection

> **Category**: testing-monitoring-response · **Stack**: Cross · **OWASP/CWE**: OWASP Top 10:2025 A09 (Security Logging and Alerting Failures), CWE-778, CWE-117, CWE-223, CWE-532, CWE-1355 (MITRE's category for the *2021* A09 edition — closest valid mapping; no 2025-specific category exists yet) · **Severity**: High · **Investing-relevance**: The investing stack (Cloudflare Workers + Supabase) has near-zero security logging today — auth failures, RLS bypasses, and abuse of unrate-limited POST endpoints would currently go undetected.

## Profile

### What It Is

Security logging, monitoring, and detection is the discipline of recording security-relevant events (who did what, when, from where, and whether it succeeded), centralizing those records, and alerting on suspicious patterns so an attack is *seen* while it is still in progress rather than discovered months later by a third party.

It is not "add `console.log` everywhere." It is a deliberate pipeline:

1. **Emit** structured, security-relevant events at trust boundaries (authentication, authorization, input validation, privileged actions).
2. **Ship** them off-host to a tamper-resistant, centralized store (a SIEM or log platform).
3. **Detect** — alert on known-bad signatures and on anomalies (spikes, impossible travel, brute force, privilege escalation).
4. **Retain** for long enough to support investigation and compliance, then expire.

The failure mode this topic defends against is the one that hurts most: a breach that *succeeds silently*. OWASP consistently finds that insufficient logging and alerting is what turns a contained incident into a catastrophic one.

### Why It Matters (impact / blast radius)

Logging is a *meta-control*: it doesn't stop the first attack, but it caps the blast radius of every other failure.

- **Dwell time.** Industry breach reports repeatedly show attackers persist for weeks to months before discovery. Every day undetected is more data exfiltrated, more lateral movement, more persistence established.
- **Forensics & legal.** Without trustworthy audit trails you cannot scope a breach ("which users were affected?"), satisfy regulators (GDPR, SOC 2, PCI-DSS all mandate logging), or defend yourself in litigation.
- **No detection = no response.** Incident response (file 56) is impossible without inputs. Detection is the trigger for the entire NIST CSF 2.0 *Detect → Respond → Recover* chain.
- **Self-inflicted breach via logs.** Logging done wrong becomes the vulnerability: secrets, session tokens, and PII written to logs (CWE-532) turn a low-trust log store into a crown-jewel target. Log injection (CWE-117) lets attackers forge or corrupt the very trail you rely on.

### Where It Appears (affected stacks/components)

- **Edge / serverless** — Cloudflare Workers logs (Workers Logs / Tail / Logpush), where retention is short and you must actively ship logs out.
- **Auth layers** — Supabase Auth events, OAuth callbacks, middleware session refresh, bearer-token endpoints.
- **Databases** — Postgres / Supabase audit logs, RLS-policy denials, `service_role` writes that bypass RLS.
- **App servers / APIs** — Next.js route handlers, Hono routes, FastAPI/Flask backends.
- **CLI & batch jobs** — local Python analysis, launchd daemons whose output nobody is watching.
- **Infrastructure** — WAF, CDN, load balancer, cloud audit trails (CloudTrail-equivalents).

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10:2025 A09 — Security Logging and Alerting Failures** (renamed in 2025 from the 2021 "Security Logging and Monitoring Failures").
- **CWE-778** Insufficient Logging.
- **CWE-117** Improper Output Neutralization for Logs (log injection).
- **CWE-223** Omission of Security-Relevant Information.
- **CWE-532** Insertion of Sensitive Information into Log File.
- **CWE-1355** MITRE's category mapping for OWASP **A09:2021** (Security Logging and Monitoring Failures); applied here as the closest valid category for the 2025 A09 edition, as MITRE has not yet published a 2025-specific category.

## Attack Surface & Techniques

### Attack Vectors

Logging failures are exploited along three axes: **blind spots** (attacker is invisible), **poisoned trails** (attacker corrupts evidence), and **log-as-loot** (logs themselves leak secrets).

- **Low-and-slow brute force / credential stuffing.** Without per-account and per-IP failure counters and alerts, thousands of login attempts pass unnoticed.
- **Authorization bypass exploration.** An attacker probing IDOR/BOLA or RLS gaps generates many `403`/policy-denied events. If denials aren't logged and alerted, the probing is silent until they find the hole.
- **Log injection (CWE-117).** Unsanitized user input containing newlines (`\n`, `\r`) lets an attacker forge fake log lines (e.g., a fake "login success") or break log parsers. In HTML/console log viewers, unescaped input can even achieve stored XSS in the log UI.
- **Log flooding / DoS of detection.** High-volume junk events bury the real signal or blow through retention quotas so older (incriminating) entries roll off.
- **Sensitive data in logs (CWE-532).** Tokens, passwords, API keys, full request bodies, PII, and session cookies written to logs. Anyone with log access — including a low-privilege engineer or a compromised log SaaS — now holds those secrets.
- **Tampering / deletion.** If logs live only on the compromised host, the attacker's first move is to wipe or edit them. No off-host copy = no evidence.
- **Omission of context (CWE-223).** Logging "error occurred" with no actor, source IP, request ID, or outcome makes events useless for detection or correlation.

### Real-World Examples / CVEs

- **CVE-2021-44228 "Log4Shell" (Apache Log4j2).** CVSS 10.0; CWE-502/CWE-917. Affects **2.0-beta9 through 2.14.1**, fully fixed in **2.17.1**. The *logging library itself* evaluated attacker-controlled `${jndi:ldap://…}` strings in logged data, yielding remote code execution. The lesson for this topic is twofold: (1) logging *untrusted input* without neutralization is dangerous (the log pipeline is attack surface), and (2) your SCA tooling (file 54) must keep logging libraries patched.
- **Repeated breach-report pattern (not a single CVE):** organizations learn of intrusions from an *external party* (a customer, researcher, or law enforcement) rather than their own monitoring — the textbook A09 failure of months-long undetected dwell time.
- **Credential-stuffing campaigns** against login endpoints with no failure-rate alerting are a recurring root cause in published incident write-ups.

### Threat Model (who, what, severity)

| Actor | Capability | Goal | Severity |
|---|---|---|---|
| Opportunistic bot / botnet | Mass automated login & endpoint probing | Account takeover, resource abuse | High if undetected |
| Targeted external attacker | Recon, IDOR/RLS probing, lateral movement | Data exfiltration, persistence | Critical (dwell time) |
| Malicious / careless insider | Has app or log access | Exfiltrate via logs, cover tracks | High |
| Compromised log/SaaS vendor | Reads centralized logs | Harvest secrets/PII leaked into logs | High–Critical |
| Log-injection attacker | Controls a logged field | Forge/poison audit trail, log-viewer XSS | Medium–High |

**Net severity: High.** Logging failures rarely cause the *initial* compromise but consistently convert a recoverable incident into an unbounded one.

## Mitigations

### Primary Defenses

- [ ] **Log security events at every trust boundary**: authentication (success *and* failure), authorization denials, server-side input-validation failures, privilege/role changes, secret usage, and high-value actions (regenerate, payout, export).
- [ ] **Log with sufficient context** (CWE-223): timestamp (UTC, ISO-8601), event type, actor/user id, source IP, request id / correlation id, resource, and outcome (allow/deny/error).
- [ ] **Never log secrets or PII** (CWE-532): no passwords, tokens, API keys, full auth headers, session cookies, raw request bodies, or financial PII. Redact at the logging boundary, not "later."
- [ ] **Neutralize log input** (CWE-117): strip/encode CR/LF and control chars from any user-controlled field before it enters a log line; prefer structured logging so fields can't break the format.
- [ ] **Centralize off-host** to a SIEM / log platform immediately; the originating host must not be the only copy.
- [ ] **Alert, don't just store.** Define detections for auth-failure spikes, authz-denial spikes, new-admin, impossible travel, and known signatures — with a real notification channel and an owner.
- [ ] **Make logs tamper-resistant**: append-only, restricted write/delete permissions, integrity controls, separate trust domain from production app credentials.
- [ ] **Set explicit retention** that meets compliance and investigation needs (commonly months to a year+ for security logs), then auto-expire.
- [ ] **Use a consistent format** (structured JSON) and synchronized clocks across services so events can be correlated.

### Secure Code Patterns

**Structured, redacted security event — TypeScript (Hono on Cloudflare Workers).** The investing API's `POST /api/regenerate` and `/api/geomonitor/event` use bearer auth with timing-safe comparison but currently emit no security log.

```typescript
// BAD: leaks the secret, no structure, no actor/outcome, host-only console
export async function regenerate(c: Context) {
  const auth = c.req.header("Authorization");
  console.log(`Regenerate attempt with header: ${auth}`); // CWE-532: logs the bearer token
  if (auth !== `Bearer ${c.env.FULLSCAN_SECRET}`) {
    console.log("bad auth"); // CWE-778/223: no IP, no request id, not shipped
    return c.json({ error: "unauthorized" }, 401);
  }
  // ...
}
```

```typescript
// GOOD: structured, redacted, includes context, emitted as a security event
type SecurityEvent = {
  ts: string;            // ISO-8601 UTC
  evt: string;          // e.g. "authz.bearer.fail"
  outcome: "allow" | "deny" | "error";
  ip?: string;
  reqId: string;
  route: string;
  // NOTE: no token, no Authorization header, no secret values
};

function logSecurityEvent(e: SecurityEvent) {
  // console.* on Workers is captured by Workers Logs / Logpush -> ship to SIEM
  console.log(JSON.stringify({ kind: "security", ...e }));
}

export async function regenerate(c: Context) {
  const reqId = c.req.header("cf-ray") ?? crypto.randomUUID();
  const ip = c.req.header("cf-connecting-ip") ?? undefined;
  const route = "POST /api/regenerate";

  if (!isAuthorized(c)) { // timing-safe compare in src/services/auth.ts
    logSecurityEvent({ ts: new Date().toISOString(), evt: "authz.bearer.fail",
      outcome: "deny", ip, reqId, route });
    return c.json({ error: "unauthorized" }, 401);
  }
  logSecurityEvent({ ts: new Date().toISOString(), evt: "authz.bearer.ok",
    outcome: "allow", ip, reqId, route });
  // ... do the work
}
```

**Redaction + log-injection-safe logging — Python (structlog).** Mirrors the investing CLI, where secrets live in `.env` and naive logging risks dumping them.

```python
# BAD: f-string log of raw user input + the token; newline injection forges lines
import logging
log = logging.getLogger("auth")

def login(username: str, password: str, token: str) -> bool:
    log.info(f"login user={username} token={token}")  # CWE-532: token in logs
    if not verify(username, password):
        log.warning(f"login failed for {username}")     # CWE-117: username can contain \n
        return False
    return True
```

```python
# GOOD: structured key/values, no secrets, control chars neutralized
import re
import structlog

log = structlog.get_logger("auth")
_CTRL = re.compile(r"[\r\n\x00-\x1f\x7f]")

def _clean(s: str) -> str:
    # neutralize CR/LF/control chars before they reach a log line (CWE-117)
    return _CTRL.sub("", s)[:256]

def login(username: str, password: str, *, ip: str, req_id: str) -> bool:
    ok = verify(username, password)
    log.info(
        "auth.login",
        outcome="allow" if ok else "deny",
        user=_clean(username),  # value-only; never password/token
        ip=ip,
        req_id=req_id,
    )
    return ok
```

**Database-side audit trail — Supabase/Postgres.** RLS denials on `scan_runs`/`picks`/`user_profiles` are invisible to the app. An append-only audit table plus a `SECURITY DEFINER` trigger captures privileged changes.

```sql
-- GOOD: append-only audit table; only the privileged trigger can write, nobody can edit/delete via API
create table if not exists security_audit (
  id          bigint generated always as identity primary key,
  occurred_at timestamptz not null default now(),
  actor       uuid,                 -- auth.uid() where available
  action      text not null,        -- 'profile.update', 'pick.delete', ...
  table_name  text not null,
  row_pk      text,
  meta        jsonb                 -- redacted context only; never secrets/PII
);

alter table security_audit enable row level security;
-- No anon/authenticated policy => no client read/write. service_role + triggers only.

create or replace function audit_profile_change()
returns trigger language plpgsql security definer set search_path = '' as $$
begin
  -- On DELETE, NEW is unassigned: referencing new.id would raise and, since this is
  -- an AFTER trigger, abort the DELETE. coalesce(new, old) captures the pk for every op.
  insert into public.security_audit(actor, action, table_name, row_pk, meta)
  values (auth.uid(), tg_op, tg_table_name, coalesce(new.id, old.id)::text,
          jsonb_build_object('op', tg_op)); -- intentionally minimal: no column values
  return coalesce(new, old);
end $$;

create trigger trg_audit_profile
  after insert or update or delete on public.user_profiles
  for each row execute function audit_profile_change();
```

### Defense in Depth

- **Tamper-resistance / WORM.** Ship to append-only / write-once storage; revoke delete on the log store from the production app identity. The credentials your app uses to *write* logs must not be able to *erase* them.
- **Separate trust domain.** Centralize logs in a system the compromised application can't reach (different account/role). A breach of the app should not equal a breach of its audit trail.
- **Clock sync (NTP) + correlation IDs.** Cross-service investigation collapses without synchronized timestamps and a propagated request/trace id.
- **Secret-scanning the logs.** Run a secret-pattern scan (TruffleHog/Gitleaks-style entropy + regex; see file 54) over log streams to catch accidental secret leakage early.
- **Rate-limit and quota the log pipeline** so log flooding can't exhaust retention or bury signal; sample only *non-security* high-volume events, never security events.
- **WAF/CDN + edge logs.** Cloudflare WAF, rate-limiting, and Logpush feed the same SIEM, giving network-layer signal the app can't see.

### Detection & Monitoring

Concrete detections worth wiring up first:

- **Auth-failure spike:** N failures per account or per IP within a window → alert (credential stuffing / brute force).
- **Authorization-denial spike:** many `403` / RLS-denied events from one actor → alert (IDOR/BOLA/RLS probing).
- **Impossible travel / new geo / new device** for a session.
- **Privilege change:** any new admin/role grant, `service_role` use outside expected jobs.
- **High-value action anomalies:** unusual frequency of `POST /api/regenerate`, geomonitor events from unexpected sources (the investing endpoints have *no rate limiting*, so monitoring is the only current guardrail).
- **Log-volume anomalies:** sudden silence (an agent died, or logs are being suppressed) is as suspicious as a spike — alert on *absence*.
- **Known signatures:** `${jndi:` and similar payloads in any field (Log4Shell-style probing).

SIEM basics: **collect** (agents/Logpush) → **normalize** (common schema/ECS-style fields) → **correlate** (across app, DB, edge) → **detect** (rules + anomaly/UEBA) → **alert** (routed to an owner with a runbook). Start with rules; add anomaly detection once you have a clean structured baseline.

## How to Apply

### Decision Checklist

1. **Inventory trust boundaries.** List every authN, authZ, validation, and privileged-action point — those are your mandatory log sites.
2. **Pick a format and a schema** (structured JSON, fixed field names, UTC timestamps) before writing any logging code.
3. **Define the redaction list** (passwords, tokens, keys, cookies, PII, raw bodies) and enforce it at the logging boundary.
4. **Choose a central sink** and ship off-host on day one (Cloudflare Logpush → SIEM/log platform; not host-only `console`).
5. **Write 3–5 detections that page someone**, with an owner and a runbook. Storage without alerting is theater.
6. **Set retention** to meet compliance and investigation needs, then auto-expire.
7. **Verify tamper-resistance:** can the app identity delete logs? It shouldn't.
8. **Test the pipeline:** generate a synthetic failed login / denial and confirm it reaches the SIEM and fires the alert.

### Common Mistakes

1. **Logging secrets/PII** — tokens, `Authorization` headers, passwords, full request bodies, session cookies (CWE-532). The single most common and most damaging logging bug.
2. **Logging only errors, not security outcomes** — no record of *successful* logins, denials, or privilege changes (CWE-223/778), so you can't reconstruct attacker behavior.
3. **Unsanitized user input in log lines** — newline/control-char injection forges or corrupts entries (CWE-117).
4. **Host-only logs** — never shipped off the box; wiped or lost when the host is compromised or recycled (acute on ephemeral serverless/edge).
5. **Storage without alerting** — logs accumulate but nothing watches them; detection time is "whenever someone happens to look."
6. **Unstructured free-text logs** — impossible to parse, correlate, or build reliable detections on.
7. **No retention policy** — either logs roll off in hours (no forensics) or are kept forever (cost + a bigger PII liability).
8. **Inconsistent / local-time clocks** — defeats cross-service correlation.
9. **Alert fatigue** — too many noisy alerts, so the one real alert is ignored. Tune thresholds and route by severity.

### Integration with Other Topics

- **16-nextjs-middleware-authz** — middleware/route-handler authZ is a top log site; emit allow/deny events there.
- **11-security-headers-csp** — CSP `report-uri`/`report-to` violations are a valuable detection feed into the same pipeline.
- **28-supabase-rls** — RLS denials and `service_role` writes are exactly the privileged events the DB-side audit trail must capture.
- **34-38 (api-auth-security)** — bearer/JWT/OAuth flows are the highest-value authN events to log and alert on.
- **39-42 (secrets-supply-chain)** — secret usage events feed monitoring; and keep logging libraries patched (Log4Shell lesson).
- **53/54 (SAST/SCA & dependency scanning)** — CI scanners catch logging-library CVEs and `console.log(secret)` patterns before they ship.
- **52-securing-vibecoded-checklist** — AI-generated code routinely over-logs (secrets in logs) and under-monitors; this is a checklist item.
- **56-incident-response** — detection is the trigger for the IR lifecycle; logs are the primary forensic input (NIST CSF 2.0 *Detect → Respond → Recover*).

## Resources

### Essential Reading

- OWASP Top 10:2025 — **A09 Security Logging and Alerting Failures**.
- OWASP Cheat Sheet Series — **Logging** and **Application Logging Vocabulary**.
- **NIST SP 800-61 Rev. 3** (final, April 2025) — incident response reframed around NIST CSF 2.0 (*Govern, Identify, Protect, Detect, Respond, Recover*); detection feeds Respond/Recover. (Rev.2's 4-phase lifecycle is legacy/historical.)
- CWE entries: **CWE-778, CWE-117, CWE-223, CWE-532, CWE-1355**.

### Online Resources

- https://owasp.org/Top10/2025/
- https://owasp.org/Top10/2021/A09_2021-Security_Logging_and_Monitoring_Failures/
- https://cwe.mitre.org/data/definitions/1355.html
- https://cwe.mitre.org/data/definitions/532.html
- https://cwe.mitre.org/data/definitions/117.html
- https://csrc.nist.gov/pubs/sp/800/61/r3/final
- https://nvd.nist.gov/vuln/detail/CVE-2021-44228
- Cloudflare Logpush / Workers Logs documentation (shipping edge logs to a SIEM).

### Practice Exercises

1. **Add a security-event logger** to the investing API's `POST /api/regenerate` and `/api/geomonitor/event` that emits structured `authz.*` events (allow/deny, IP, request id) — and verify no bearer token or secret appears in any log line.
2. **Build the Supabase audit trail**: add the append-only `security_audit` table and a `SECURITY DEFINER` trigger on `user_profiles`; confirm anon/authenticated clients cannot read or modify it.
3. **Write a log-injection test**: send a username containing `\n[INFO] login success` and confirm your logging neutralizes it (CWE-117).
4. **Write a redaction test**: assert that passwords, tokens, and `Authorization` headers never appear in emitted logs (CWE-532).
5. **Stand up one detection**: alert when ≥10 `authz.bearer.fail` events occur from one IP in 5 minutes, and trigger it with a script to confirm end-to-end delivery.
6. **Test for absence**: stop the log shipper and confirm a "log silence" alert fires.
