# Security Expert — Resource Index

Master index of all 71 expert files across 12 categories. Each file follows the same structure (Profile → Attack Surface & Techniques → Mitigations → How to Apply → Resources) and carries a machine-parseable metadata header: `> Category · Stack · OWASP/CWE · Severity · project relevance`.

- **Synthesis** (competency map + learning paths): `synthesis/security-expert.md`
- **Decision matrix** (attack→mitigation routing, trade-offs): `synthesis/security-expert-decision-matrix.md`
- File paths below are relative to `experts/security/`.

Severity legend: 🔴 Critical · 🟠 High · 🟡 Medium

## 01 Foundations
| # | Topic | Stack | Sev | Primary OWASP/CWE | File |
|---|-------|-------|-----|-------------------|------|
| 01 | Threat Modeling | Cross | 🟠 | A04 Insecure Design · CWE-657 | `foundations/01-threat-modeling.md` |
| 02 | Core Security Principles | Cross | 🟠 | A01/A04/A05 · CWE-272/862 | `foundations/02-security-principles.md` |
| 03 | OWASP Top 10 (Web) | Web | 🔴 | OWASP Top 10 A01–A10 · CWE-639/89/918 | `foundations/03-owasp-top-10.md` |
| 04 | Secure SDLC & Shift-Left | Cross | 🟠 | A04 Insecure Design · ASVS · SAMM | `foundations/04-secure-sdlc.md` |
| 05 | Authentication Fundamentals | Cross | 🔴 | A07 AuthN Failures · CWE-287/307/916 | `foundations/05-authentication-fundamentals.md` |
| 06 | Authorization & Access Control | Cross | 🔴 | A01 Broken Access Control · CWE-862/863/639 | `foundations/06-authorization-access-control.md` |

## 02 Web Application Security
| # | Topic | Stack | Sev | Primary OWASP/CWE | File |
|---|-------|-------|-----|-------------------|------|
| 07 | Injection (SQL & NoSQL) | Web | 🔴 | Injection · CWE-89/943 | `web-app-security/07-injection-sql-nosql.md` |
| 08 | Cross-Site Scripting (XSS) | Web | 🟠 | Injection · CWE-79 | `web-app-security/08-xss.md` |
| 09 | Cross-Site Request Forgery (CSRF) | Web | 🟠 | CWE-352/1275 | `web-app-security/09-csrf.md` |
| 10 | Server-Side Request Forgery (SSRF) | Web | 🟠 | A10 SSRF · CWE-918/441 | `web-app-security/10-ssrf.md` |
| 11 | Security Headers & CSP | Web | 🟠 | A05 Misconfig · CWE-79/1021/693 | `web-app-security/11-security-headers-csp.md` |
| 12 | Session & Cookie Security | Web | 🟠 | A07 · CWE-384/613/1004/1275 | `web-app-security/12-session-cookie-security.md` |
| 13 | Cryptographic Failures | Cross | 🟠 | A02/A04 Crypto · CWE-327/330/916/347 | `web-app-security/13-cryptographic-failures.md` |
| 14 | File Upload & Path Traversal | Web | 🔴 | CWE-22/23/434 | `web-app-security/14-file-upload-path-traversal.md` |

## 03 Next.js Security
| # | Topic | Stack | Sev | Primary OWASP/CWE | File |
|---|-------|-------|-----|-------------------|------|
| 15 | Next.js Threat Model (App Router & RSC) | Next.js | 🟠 | A01/A05 · CWE-200/668/285 | `nextjs-security/15-nextjs-threat-model.md` |
| 16 | Middleware & Authorization Bypass | Next.js | 🔴 | A01 · CWE-285 · **CVE-2025-29927** | `nextjs-security/16-nextjs-middleware-authz.md` |
| 17 | Server Actions Security | Next.js | 🟠 | A01/A03 · CWE-862/918 | `nextjs-security/17-nextjs-server-actions.md` |
| 18 | Data Exposure & RSC Serialization | Next.js | 🟠 | A01 · CWE-200/359 | `nextjs-security/18-nextjs-data-exposure-rsc.md` |
| 19 | Route Handlers, SSRF & Open Redirect | Next.js | 🟠 | A10 SSRF · CWE-918/601 | `nextjs-security/19-nextjs-route-handlers-ssrf.md` |
| 20 | Caching Risks & CVE History | Next.js | 🟠 | A05 · CWE-525/639 · **CVE-2024-46982** | `nextjs-security/20-nextjs-cache-and-cves.md` |

## 04 Python Backend Security
| # | Topic | Stack | Sev | Primary OWASP/CWE | File |
|---|-------|-------|-----|-------------------|------|
| 21 | SQL Injection & Query Safety | Python | 🔴 | Injection · CWE-89/943 | `python-backend-security/21-python-injection-sqli.md` |
| 22 | Insecure Deserialization | Python | 🔴 | A08 · CWE-502/94 | `python-backend-security/22-python-deserialization.md` |
| 23 | SSTI, eval & Command Injection | Python | 🔴 | Injection · CWE-1336/94/78 | `python-backend-security/23-python-ssti-eval-cmdinjection.md` |
| 24 | Web Framework Security (FastAPI/Flask/Django) | Python | 🟠 | Misconfig · CWE-489/798/942 | `python-backend-security/24-python-framework-security.md` |
| 25 | Input Validation & Mass Assignment | Python | 🟠 | CWE-20/915/1284 | `python-backend-security/25-python-input-validation.md` |
| 26 | Dependency & Supply-Chain Security | Python | 🟠 | Supply Chain · CWE-1104/1395/829 | `python-backend-security/26-python-dependency-security.md` |
| 27 | Secrets & Configuration Hygiene | Python | 🟠 | CWE-798/532/209 | `python-backend-security/27-python-secrets-and-config.md` |

## 05 Supabase / BaaS / Database
| # | Topic | Stack | Sev | Primary OWASP/CWE | File |
|---|-------|-------|-----|-------------------|------|
| 28 | Row Level Security (RLS) | Supabase | 🔴 | A01 BAC · CWE-862/863/285 | `supabase-baas-database/28-supabase-rls.md` |
| 29 | API Keys & Roles | Supabase | 🔴 | A01/A02 · CWE-321/200/863 | `supabase-baas-database/29-supabase-keys-and-roles.md` |
| 30 | Auth Security | Supabase | 🟠 | A07 · CWE-287/384/613 | `supabase-baas-database/30-supabase-auth.md` |
| 31 | Storage & Edge Functions | Supabase | 🔴 | A01 · CWE-863/434 | `supabase-baas-database/31-supabase-storage-edge-functions.md` |
| 32 | PostgreSQL (Roles, Grants, PostgREST) | Supabase | 🔴 | A01/A02 · CWE-863/89 | `supabase-baas-database/32-postgres-security.md` |
| 33 | BaaS Data Exposure & API Enumeration | Supabase | 🔴 | A01/A02 · CWE-862/863 | `supabase-baas-database/33-baas-data-exposure.md` |

## 06 API & Authentication
| # | Topic | Stack | Sev | Primary OWASP/CWE | File |
|---|-------|-------|-----|-------------------|------|
| 34 | OWASP API Security Top 10 | API | 🔴 | API Top 10 (2023) · CWE-639/287/770 | `api-auth-security/34-owasp-api-top-10.md` |
| 35 | OAuth 2.x & OpenID Connect | API | 🔴 | API2 · CWE-287/601/352 | `api-auth-security/35-oauth-oidc.md` |
| 36 | JWT Security | API | 🔴 | API2 · CWE-287/347/345 | `api-auth-security/36-jwt-security.md` |
| 37 | API Keys & Bearer Tokens | API | 🟠 | API2 · CWE-287/208/307 | `api-auth-security/37-api-keys-and-tokens.md` |
| 38 | Rate Limiting & DoS Protection | API | 🟠 | API4 · CWE-770/307/799 | `api-auth-security/38-rate-limiting-and-dos.md` |

## 07 Secrets & Supply Chain
| # | Topic | Stack | Sev | Primary OWASP/CWE | File |
|---|-------|-------|-----|-------------------|------|
| 39 | Secrets Management | Cross | 🟠 | CWE-798/522/312/532 | `secrets-supply-chain/39-secrets-management.md` |
| 40 | Dependency & Supply-Chain Security | Cross | 🔴 | Supply Chain · CWE-1104/1395/829 | `secrets-supply-chain/40-dependency-supply-chain.md` |
| 41 | CI/CD Security | Cross | 🔴 | CI/CD Top 10 · CWE-798/1104 | `secrets-supply-chain/41-cicd-security.md` |
| 42 | Secrets Detection & Leak Response | Cross | 🔴 | CWE-798/540/312 | `secrets-supply-chain/42-secrets-detection.md` |
| 70 | Public repository leak prevention | Git / macOS | 🔴 | CWE-798 / CWE-540 | `secrets-supply-chain/70-public-repository-leak-prevention.md` |

## 08 Cloud & Edge
| # | Topic | Stack | Sev | Primary OWASP/CWE | File |
|---|-------|-------|-----|-------------------|------|
| 43 | Cloudflare Workers & Pages Security | Cloud | 🟠 | A05 Misconfig · CWE-200/312/526 | `cloud-edge-security/43-cloudflare-workers-pages-security.md` |
| 44 | Serverless & Edge Runtime Security | Cloud | 🟠 | SSRF/Misconfig · CWE-918/269/668 | `cloud-edge-security/44-serverless-edge-security.md` |
| 45 | WAF, DDoS & Bot Protection | Cloud | 🟠 | CWE-693/770/799 | `cloud-edge-security/45-waf-ddos-bot.md` |
| 46 | CORS & Network Security | Cloud | 🟠 | CWE-346/942/352 | `cloud-edge-security/46-cors-and-network.md` |

## 09 AI / Vibecoded Software
| # | Topic | Stack | Sev | Primary OWASP/CWE | File |
|---|-------|-------|-----|-------------------|------|
| 47 | Vibecoded Software Risk Overview | AI/LLM | 🟠 | LLM Top 10 2025 · CWE-1426/77/79/89 | `ai-vibecoded-security/47-vibecoded-risk-overview.md` |
| 48 | Common Vulnerabilities in AI-Generated Code | AI/LLM | 🟠 | LLM05 · CWE-862/798/89/502 | `ai-vibecoded-security/48-ai-codegen-vulnerabilities.md` |
| 49 | Slopsquatting & Hallucinated Dependencies | AI/LLM | 🟠 | LLM03/09 · CWE-829/1395 | `ai-vibecoded-security/49-slopsquatting-hallucinated-deps.md` |
| 50 | OWASP Top 10 for LLM Applications | AI/LLM | 🔴 | OWASP LLM Top 10 2025 (LLM01–LLM10) | `ai-vibecoded-security/50-owasp-llm-top-10.md` |
| 51 | Prompt Injection Defense | AI/LLM | 🔴 | LLM01/05/06 · CWE-77/829 | `ai-vibecoded-security/51-prompt-injection-defense.md` |
| 52 | Securing Vibecoded Apps — Audit & Hardening Playbook | AI/LLM | 🟠 | LLM03/05 · CWE-798/862/79/89 | `ai-vibecoded-security/52-securing-vibecoded-checklist.md` |

## 10 Testing, Monitoring & Response
| # | Topic | Stack | Sev | Primary OWASP/CWE | File |
|---|-------|-------|-----|-------------------|------|
| 53 | SAST, DAST & SCA Tooling | Cross | 🟠 | Supply Chain/Injection · CWE-1395/798 | `testing-monitoring-response/53-sast-dast-tools.md` |
| 54 | Secure Code Review | Cross | 🟠 | A01/A05 · CWE-285/89/79/798 | `testing-monitoring-response/54-secure-code-review.md` |
| 55 | Security Logging, Monitoring & Detection | Cross | 🟠 | A09 Logging Failures · CWE-778/117/532 | `testing-monitoring-response/55-logging-monitoring-detection.md` |
| 56 | Incident Response & Recovery | Cross | 🔴 | A09 · CWE-778/223/532 | `testing-monitoring-response/56-incident-response.md` |
| 71 | Privileged macOS app verification playbook | macOS | 🟠 | CWE-250 / CWE-287 / CWE-347 | `testing-monitoring-response/71-macos-privileged-app-verification.md` |

## 11 Experts & Standards
| # | Topic | Stack | Sev | Primary OWASP/CWE | File |
|---|-------|-------|-----|-------------------|------|
| 57 | OWASP Resources Map | Cross | 🟡 | OWASP Top 10/API/LLM · ASVS 5.0 | `experts-standards/57-owasp-resources.md` |
| 58 | Security Standards & Frameworks | Cross | 🟡 | NIST CSF/SSDF · CIS · ISO 27001 · ATT&CK | `experts-standards/58-standards-frameworks.md` |
| 59 | Key Security Researchers & Resources | Cross | 🟡 | A06 Components · CWE-1395 | `experts-standards/59-security-researchers.md` |
| 60 | Security Tooling Landscape | Cross | 🟠 | A06/A05/A09 · CWE-1395/798 | `experts-standards/60-security-tooling-landscape.md` |

## 12 macOS privileged desktop software

| # | Topic | Stack | Sev | Primary OWASP/CWE | File |
|---|-------|-------|-----|-------------------|------|
| 61 | Privileged desktop threat model | macOS | 🔴 | CWE-862 | `macos-native-security/61-privileged-desktop-threat-model.md` |
| 62 | Privileged helper client authentication | macOS | 🔴 | CWE-287 / CWE-367 / CWE-862 | `macos-native-security/62-privileged-helper-client-authentication.md` |
| 63 | launchd and Service Management | macOS | 🔴 | CWE-427 / CWE-732 | `macos-native-security/63-launchd-service-management.md` |
| 64 | Code signing and notarization | macOS | 🔴 | CWE-347 / CWE-426 / CWE-798 | `macos-native-security/64-code-signing-and-notarization.md` |
| 65 | Root daemon files, sockets and processes | macOS | 🔴 | CWE-59 / CWE-367 / CWE-78 | `macos-native-security/65-root-daemon-hygiene.md` |
| 66 | Privileged C parsers | macOS | 🟠 | CWE-125 / CWE-787 / CWE-190 | `macos-native-security/66-privileged-c-parsers.md` |
| 67 | Fail-safe hardware control | macOS | 🟠 | CWE-754 / CWE-799 | `macos-native-security/67-fail-safe-hardware-control.md` |
| 68 | Distribution and updates | macOS | 🟠 | CWE-494 / CWE-347 / CWE-829 | `macos-native-security/68-macos-distribution-and-updates.md` |
| 69 | Local data and diagnostic privacy | macOS | 🟠 | CWE-532 / CWE-598 | `macos-native-security/69-local-data-privacy.md` |

---

## Where to Start (by stack)

**Securing a Next.js app** → 15 (threat model) → 16 (middleware/CVE-2025-29927) → 17 (server actions) → 18 (RSC data exposure) → 19 (route handlers/SSRF) → 11 (headers/CSP) → 12 (sessions)

**Securing a Python backend** → 27 (secrets/config) → 21 (SQLi) → 25 (input validation) → 22/23 (deserialization, SSTI/cmd injection) → 24 (framework config) → 26 (dependencies)

**Securing Supabase / database** → 29 (keys & roles) → 28 (RLS) → 32 (Postgres grants/PostgREST) → 30 (auth) → 33 (data exposure) → 31 (storage/edge functions)

**Securing an API** → 34 (API Top 10) → 06 (authorization) → 37 (keys/tokens) → 36 (JWT) → 35 (OAuth) → 38 (rate limiting)

**Auditing AI-generated / vibecoded code** → 47 (risk overview) → 48 (AI-codegen vulns) → 49 (hallucinated deps) → 52 (hardening playbook); add 50 (LLM Top 10) + 51 (prompt injection) if the app has LLM features

**Secrets & supply chain** → 39 (management) → 42 (detection/leak response) → 40 (dependencies) → 41 (CI/CD) → 27 (Python secrets)

**Operating securely** → 53 (SAST/DAST/SCA) → 54 (code review) → 55 (logging/monitoring) → 56 (incident response)

**Audit a privileged macOS app** → 71 (run and report checks), 61–67 (daemon and hardware), 68–70 (distribution and privacy).

## Cross-cutting clusters
- **Authorization defense in depth**: 06 ↔ 16 ↔ 17 ↔ 18 ↔ 28 ↔ 32
- **BaaS data security**: 28 ↔ 29 ↔ 30 ↔ 31 ↔ 32 ↔ 33
- **Secret lifecycle**: 39 ↔ 42 ↔ 27 ↔ 41 ↔ 43
- **Injection family**: 03 ↔ 07 ↔ 08 ↔ 10 ↔ 21 ↔ 23
- **AI/LLM security**: 47 ↔ 48 ↔ 49 ↔ 50 ↔ 51 ↔ 52
- **Abuse prevention**: 38 ↔ 45
