# Security Expert — Synthesis

## Overview
This panel covers **71 topics across 12 categories**, including **Next.js**, **Python backends**, **Supabase/Postgres**, AI-generated (“vibecoded”) software, privileged macOS apps and their release pipelines. Topic files follow a consistent structure: a metadata header (Category · Stack · OWASP/CWE · Severity · project relevance), then Profile → Attack Surface & Techniques → Mitigations (with Bad ❌ / Good ✅ code) → How to Apply → Resources.

- **Fast lookup**: `experts/security/resource-index.md` (tabular index of all 71 files)
- **Trade-offs & routing**: `synthesis/security-expert-decision-matrix.md`

> Note on OWASP versions: files reference both the **OWASP Top 10 2021** and the newer **2025** numbering, and each citation states its year. When in doubt, treat `03-owasp-top-10.md` and `57-owasp-resources.md` as the canonical mapping.

## Competency Map

### 1. Foundations (01–06)
| # | Topic | File | Key Idea |
|---|-------|------|----------|
| 01 | Threat Modeling | `foundations/01-threat-modeling.md` | STRIDE/DREAD/PASTA, DFDs, trust boundaries |
| 02 | Core Security Principles | `foundations/02-security-principles.md` | CIA, least privilege, defense in depth, secure-by-default |
| 03 | OWASP Top 10 (Web) | `foundations/03-owasp-top-10.md` | The canonical web risk checklist |
| 04 | Secure SDLC | `foundations/04-secure-sdlc.md` | Shift-left, security gates, ASVS/SAMM |
| 05 | Authentication Fundamentals | `foundations/05-authentication-fundamentals.md` | Hashing (argon2id), MFA/passkeys, session vs token |
| 06 | Authorization & Access Control | `foundations/06-authorization-access-control.md` | RBAC/ABAC/ReBAC, IDOR/BOLA, deny-by-default |

### 2. Web Application Security (07–14)
| # | Topic | File | Key Idea |
|---|-------|------|----------|
| 07 | Injection (SQL & NoSQL) | `web-app-security/07-injection-sql-nosql.md` | Parameterize everything |
| 08 | XSS | `web-app-security/08-xss.md` | Context-aware encoding + CSP |
| 09 | CSRF | `web-app-security/09-csrf.md` | SameSite + tokens + Origin checks |
| 10 | SSRF | `web-app-security/10-ssrf.md` | Allowlists, block metadata/internal ranges |
| 11 | Security Headers & CSP | `web-app-security/11-security-headers-csp.md` | Nonce-based CSP, HSTS, frame-ancestors |
| 12 | Session & Cookie Security | `web-app-security/12-session-cookie-security.md` | HttpOnly/Secure/SameSite, fixation, timeouts |
| 13 | Cryptographic Failures | `web-app-security/13-cryptographic-failures.md` | TLS, AEAD, key mgmt, no homemade crypto |
| 14 | File Upload & Path Traversal | `web-app-security/14-file-upload-path-traversal.md` | Validate type/size, block `../`, zip slip |

### 3. Next.js Security (15–20)
| # | Topic | File | Key Idea |
|---|-------|------|----------|
| 15 | Threat Model (App Router & RSC) | `nextjs-security/15-nextjs-threat-model.md` | Client/server boundary, NEXT_PUBLIC, server-only |
| 16 | Middleware & Authz Bypass | `nextjs-security/16-nextjs-middleware-authz.md` | **CVE-2025-29927**; never authz in middleware alone |
| 17 | Server Actions | `nextjs-security/17-nextjs-server-actions.md` | Actions are public endpoints: authz + validate each |
| 18 | Data Exposure & RSC Serialization | `nextjs-security/18-nextjs-data-exposure-rsc.md` | Taint APIs, DAL, don't ship DB rows to client |
| 19 | Route Handlers, SSRF & Open Redirect | `nextjs-security/19-nextjs-route-handlers-ssrf.md` | Image optimizer SSRF, remotePatterns |
| 20 | Caching Risks & CVEs | `nextjs-security/20-nextjs-cache-and-cves.md` | Cache poisoning, **CVE-2024-46982**, upgrade hygiene |

### 4. Python Backend Security (21–27)
| # | Topic | File | Key Idea |
|---|-------|------|----------|
| 21 | SQL Injection & Query Safety | `python-backend-security/21-python-injection-sqli.md` | No f-string SQL; bound params |
| 22 | Insecure Deserialization | `python-backend-security/22-python-deserialization.md` | No pickle/yaml.load on untrusted data |
| 23 | SSTI, eval & Command Injection | `python-backend-security/23-python-ssti-eval-cmdinjection.md` | No shell=True; Jinja2 sandbox limits |
| 24 | Web Framework Security | `python-backend-security/24-python-framework-security.md` | DEBUG off, SECRET_KEY, CORS, defaults |
| 25 | Input Validation & Mass Assignment | `python-backend-security/25-python-input-validation.md` | pydantic, allowlist fields |
| 26 | Dependency Security | `python-backend-security/26-python-dependency-security.md` | Lockfiles+hashes, pip-audit, typosquatting |
| 27 | Secrets & Config Hygiene | `python-backend-security/27-python-secrets-and-config.md` | No hardcoded fallback keys; no secrets in logs |

### 5. Supabase / BaaS / Database (28–33)
| # | Topic | File | Key Idea |
|---|-------|------|----------|
| 28 | Row Level Security | `supabase-baas-database/28-supabase-rls.md` | RLS is the gate; USING vs WITH CHECK; perf |
| 29 | API Keys & Roles | `supabase-baas-database/29-supabase-keys-and-roles.md` | Never ship service_role/secret key to client |
| 30 | Auth Security | `supabase-baas-database/30-supabase-auth.md` | getUser() not getSession(); PKCE; SSR cookies |
| 31 | Storage & Edge Functions | `supabase-baas-database/31-supabase-storage-edge-functions.md` | Bucket RLS, signed URLs, function authz |
| 32 | PostgreSQL (Roles/Grants/PostgREST) | `supabase-baas-database/32-postgres-security.md` | Least privilege, search_path, schema exposure |
| 33 | Data Exposure & Enumeration | `supabase-baas-database/33-baas-data-exposure.md` | Default-public anti-pattern, data minimization |

### 6. API & Authentication (34–38)
| # | Topic | File | Key Idea |
|---|-------|------|----------|
| 34 | OWASP API Top 10 | `api-auth-security/34-owasp-api-top-10.md` | BOLA, BOPLA, BFLA, resource consumption |
| 35 | OAuth 2.x & OIDC | `api-auth-security/35-oauth-oidc.md` | Auth code + PKCE; validate redirect_uri/state |
| 36 | JWT Security | `api-auth-security/36-jwt-security.md` | Pin alg; validate exp/aud/iss; no alg=none |
| 37 | API Keys & Bearer Tokens | `api-auth-security/37-api-keys-and-tokens.md` | Timing-safe compare, hash at rest, rotate |
| 38 | Rate Limiting & DoS | `api-auth-security/38-rate-limiting-and-dos.md` | Token bucket, brute-force + cost protection |

### 7. Secrets & Supply Chain (39–42, 70)
| # | Topic | File | Key Idea |
|---|-------|------|----------|
| 39 | Secrets Management | `secrets-supply-chain/39-secrets-management.md` | Vaults/KMS, no secrets in code/logs/bundles |
| 40 | Dependency & Supply Chain | `secrets-supply-chain/40-dependency-supply-chain.md` | SBOM, pinning, dependency confusion, SLSA |
| 41 | CI/CD Security | `secrets-supply-chain/41-cicd-security.md` | OIDC, pin actions by SHA, least-privilege token |
| 42 | Secrets Detection & Leak Response | `secrets-supply-chain/42-secrets-detection.md` | gitleaks, push protection, rotate-now playbook |
| 70 | Public repository leak prevention | `secrets-supply-chain/70-public-repository-leak-prevention.md` | Check staged content, commit identity, history and signing material |

### 8. Cloud & Edge (43–46)
| # | Topic | File | Key Idea |
|---|-------|------|----------|
| 43 | Cloudflare Workers & Pages | `cloud-edge-security/43-cloudflare-workers-pages-security.md` | Secrets/bindings, env isolation |
| 44 | Serverless & Edge Runtime | `cloud-edge-security/44-serverless-edge-security.md` | Statelessness, egress control, SSRF |
| 45 | WAF, DDoS & Bot | `cloud-edge-security/45-waf-ddos-bot.md` | Managed rules, rate limiting, bot mgmt |
| 46 | CORS & Network | `cloud-edge-security/46-cors-and-network.md` | No reflected Origin, credentials + wildcard |

### 9. AI / Vibecoded Software (47–52)
| # | Topic | File | Key Idea |
|---|-------|------|----------|
| 47 | Vibecoded Risk Overview | `ai-vibecoded-security/47-vibecoded-risk-overview.md` | Why AI code is often insecure; gap categories |
| 48 | AI-Codegen Vulnerabilities | `ai-vibecoded-security/48-ai-codegen-vulnerabilities.md` | Missing authz, hardcoded secrets, concat SQL |
| 49 | Slopsquatting & Hallucinated Deps | `ai-vibecoded-security/49-slopsquatting-hallucinated-deps.md` | Package hallucination supply-chain risk |
| 50 | OWASP LLM Top 10 | `ai-vibecoded-security/50-owasp-llm-top-10.md` | LLM01–LLM10 (2025) |
| 51 | Prompt Injection Defense | `ai-vibecoded-security/51-prompt-injection-defense.md` | Dual-LLM/CaMeL, least-privilege tools |
| 52 | Securing Vibecoded — Playbook | `ai-vibecoded-security/52-securing-vibecoded-checklist.md` | End-to-end pre-prod audit & hardening gate |

### 10. Testing, Monitoring & Response (53–56, 71)
| # | Topic | File | Key Idea |
|---|-------|------|----------|
| 53 | SAST, DAST & SCA Tooling | `testing-monitoring-response/53-sast-dast-tools.md` | Semgrep/CodeQL/ZAP/Snyk/pip-audit in CI |
| 54 | Secure Code Review | `testing-monitoring-response/54-secure-code-review.md` | Threat-led checklist; reviewing AI PRs |
| 55 | Logging, Monitoring & Detection | `testing-monitoring-response/55-logging-monitoring-detection.md` | No secrets/PII in logs; audit trails; alerting |
| 56 | Incident Response | `testing-monitoring-response/56-incident-response.md` | IR lifecycle, secret-rotation runbook |
| 71 | Privileged macOS app verification playbook | `testing-monitoring-response/71-macos-privileged-app-verification.md` | Run read-only checks and record evidence by stable ID |

### 11. Experts & Standards (57–60)
| # | Topic | File | Key Idea |
|---|-------|------|----------|
| 57 | OWASP Resources Map | `experts-standards/57-owasp-resources.md` | Top 10/API/LLM, ASVS, WSTG, SAMM, ZAP |
| 58 | Standards & Frameworks | `experts-standards/58-standards-frameworks.md` | NIST CSF/SSDF, CIS, ISO 27001, ATT&CK, CVSS |
| 59 | Researchers & Resources | `experts-standards/59-security-researchers.md` | Kettle/PortSwigger, Willison, Snyk, Hunt |
| 60 | Tooling Landscape | `experts-standards/60-security-tooling-landscape.md` | SAST/DAST/SCA/secrets/WAF/vaults comparison |

### 12. macOS privileged desktop software (61–69)

| # | Topic | File | Key Idea |
|---|-------|------|----------|
| 61 | Privileged desktop threat model | `macos-native-security/61-privileged-desktop-threat-model.md` | Map local actors, hardware and data across privilege boundaries |
| 62 | Privileged helper client authentication | `macos-native-security/62-privileged-helper-client-authentication.md` | Bind each protected operation to a verified client and policy |
| 63 | launchd and Service Management | `macos-native-security/63-launchd-service-management.md` | Constrain the executable selected for an approved daemon |
| 64 | Code signing and notarization | `macos-native-security/64-code-signing-and-notarization.md` | Verify the expected signer, runtime and ticket on the shipped bytes |
| 65 | Root daemon files, sockets and processes | `macos-native-security/65-root-daemon-hygiene.md` | Create resources in trusted directories and bound work per client |
| 66 | Privileged C parsers | `macos-native-security/66-privileged-c-parsers.md` | Validate complete frames and exercise an isolated parser |
| 67 | Fail-safe hardware control | `macos-native-security/67-fail-safe-hardware-control.md` | Define cooling ownership when control or sensor data is lost |
| 68 | Distribution and updates | `macos-native-security/68-macos-distribution-and-updates.md` | Bind release bytes to trusted build and update policy |
| 69 | Local data and diagnostic privacy | `macos-native-security/69-local-data-privacy.md` | Minimize local records and preview exactly what leaves the Mac |

---

## Learning Paths

### Beginner: "Secure my web app"
1. `foundations/02-security-principles.md` — the mental model
2. `foundations/03-owasp-top-10.md` — the risk checklist
3. `web-app-security/07-injection-sql-nosql.md` + `08-xss.md` — the two most common bugs
4. `foundations/05-authentication-fundamentals.md` + `06-authorization-access-control.md` — who can do what
5. `web-app-security/11-security-headers-csp.md` — cheap defense in depth

### Intermediate: "Secure my specific stack"
- **Next.js**: `15` → `16` (CVE-2025-29927) → `17` → `18` → `19`
- **Python**: `27` → `21` → `25` → `22`/`23` → `24` → `26`
- **Supabase**: `29` → `28` → `32` → `30` → `33`
- **API**: `34` → `36` → `37` → `38`

### Advanced: "Threat-model and harden end-to-end"
1. `foundations/01-threat-modeling.md` — map assets and trust boundaries
2. `foundations/04-secure-sdlc.md` — bake security into the lifecycle
3. `secrets-supply-chain/39-secrets-management.md` + `40` + `41` — protect the build/secret chain
4. `cloud-edge-security/43`–`46` — harden the edge/network
5. `testing-monitoring-response/53`–`56` — test, detect, and respond

### Specialist: "Audit AI-generated / vibecoded code"
1. `ai-vibecoded-security/47-vibecoded-risk-overview.md` — what to expect
2. `48-ai-codegen-vulnerabilities.md` — the concrete bug classes
3. `49-slopsquatting-hallucinated-deps.md` — the dependency trap
4. `52-securing-vibecoded-checklist.md` — run the audit gate
5. If the app has LLM features: `50-owasp-llm-top-10.md` + `51-prompt-injection-defense.md`

### Securing a macOS privileged helper
Start with 61 to identify callers and effects. Follow a privileged request through 62 (peer identity), 65 (resource ownership), 66 (parser) and 67 (safe hardware state). Check daemon registration with 63, verify signed components with 64, then record the evidence with 71.

### Before publishing a repo / a release
Check the index and history with 70, then review what diagnostics could expose with 69. Validate the final app, helper and disk image with 64, bind that image to the release pipeline with 68, and run the release checks in 71.

## File Paths
All expert files are in `experts/security/` organized by the 12 subcategories above. The tabular master index is `experts/security/resource-index.md`; cross-panel and intra-panel trade-offs are in `synthesis/security-expert-decision-matrix.md`.
