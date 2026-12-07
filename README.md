# Experts Agents

A comprehensive knowledge base of software engineering principles organized into expert panels, designed as agent skills for Claude Code.

## What is this?

This repository contains **277 topic files** distilled from authoritative sources on software engineering, AI agent design, and application security. Each file covers a specific topic (length varies by topic) with principles, patterns, code examples, trade-offs, and common mistakes.

The knowledge is structured as **seven expert panels** that Claude Code can consult via slash commands, providing grounded, opinionated guidance on architectural decisions, language best practices, design choices, AI agent engineering, and security.

## Expert Panels

| Panel | Files | Subcategories |
|-------|-------|---------------|
| **Software Architect** | 66 | architecture & design patterns, system design, database, cloud & infrastructure, security, code quality, DevOps, engineering management, data engineering, frontend & mobile, AI & emerging |
| **Python Expert** | 20 | language fundamentals, patterns & architecture, testing & quality, ecosystem & tools |
| **TypeScript Expert** | 20 | language fundamentals, patterns & architecture, testing & quality, ecosystem & tools |
| **UX/UI Expert** | 37 | foundational principles, UX laws, visual design, design systems, accessibility, information architecture, usability research, responsive & mobile, modern web patterns, content strategy, emotional design & ethics, UX strategy |
| **Agent Architect** | 48 | experts & thought leaders, official AI company guides, open-source frameworks, architecture & design patterns, GitHub pattern repos, academic surveys |
| **Security** | 71 | foundations, web app security, Next.js, Python backend, Supabase/database, API & auth, secrets & supply chain, cloud & edge, AI/vibecoded, testing & response, experts & standards, macOS privileged desktop software |
| **Memory Leak Expert** | 15 | leak signals, ownership, seven language stacks, resource lifetimes and a static audit playbook |
| **Open Source Project** | 30 | what healthy means, proportion by project type, files, settings and security, CI and supply chain, releases, community, a gallery of 18 surveyed repos, an audit playbook (OS-01 to OS-49) with a read-only collector |

## Usage with Claude Code

### As skills (slash commands)

From any project, invoke the expert panels directly:

```
/software-architect    # Architecture, patterns, system design, databases, cloud, security, DevOps
/python-expert         # Python best practices, frameworks, testing, tooling
/typescript-expert     # TypeScript type system, React, Node.js, testing, build tools
/ux-ui-expert          # UX strategy, visual design, accessibility, design systems
/agent-architect       # AI agent design, multi-agent orchestration, prompt/context engineering
/security-expert       # Security of Next.js, Python, Supabase, APIs, cloud/edge, secrets, AI/vibecoded code, macOS helpers and releases
/memory-leak-expert    # Static audits for memory growth, resource leaks and retained work
/readme-expert         # Write and review READMEs: structure, visuals, install, FAQ, from a gallery of loved repos
/open-source-project   # Audit a repo for open source health, rated by project type; read-only, fixes only when asked
```

### As an agent (proactive)

The repo also ships Claude Code agent definitions at `.claude/agents/agent-architect.md` and `.claude/agents/security-expert.md` so the AI-agent and security experts can be invoked proactively (without an explicit slash command) when designing or reviewing agent architectures or the security of a system.

The [Memory Leak Expert agent](.claude/agents/memory-leak-expert.md) uses the [static leak-audit playbook](experts/memory-leaks/playbook/15-static-audit.md).

The [README Expert agent](.claude/agents/readme-expert.md) uses the [README playbook](experts/readme/playbook/).

### Agent Architect: skills and agent creation

The [updated synthesis](synthesis/agent-architect.md) routes to portable Agent Skills, authoring and evaluation, Claude Code subagents, Codex skills and custom agents, and an agent engineering playbook. Operational guidance was reviewed against primary sources on **2026-10-05**; historical papers remain explicitly scoped to their original experiments. See the [review record](experts/agent-architect/review-2026-10-05.md).

### Quick reference

- **Synthesis files** (`synthesis/`) — High-level overviews of each panel's topics
- **Decision matrix** (`synthesis/decision-matrix.md`) — Cross-panel comparison tables for common trade-offs (monolith vs microservices, database selection, API styles, etc.)
- **Expert files** (`experts/`) — Deep dives on individual topics with patterns, code, and anti-patterns

## Repository Structure

```
experts/                    # Individual expert files
  architect/                # 66 files across 11 subcategories
    architecture-and-design-patterns/
    system-design/
    database/
    cloud-and-infrastructure/
    security/
    code-quality/
    devops/
    engineering-management/
    data-engineering/
    frontend-and-mobile/
    ai-and-emerging/
  python/                   # 20 files across 4 subcategories
    language-fundamentals/
    patterns-and-architecture/
    testing-and-quality/
    ecosystem-and-tools/
  typescript/               # 20 files across 4 subcategories
    language-fundamentals/
    patterns-and-architecture/
    testing-and-quality/
    ecosystem-and-tools/
  ux-ui/                    # 37 files across 12 subcategories
    foundational-principles/
    ux-laws/
    visual-design/
    design-systems/
    accessibility/
    information-architecture/
    usability-research/
    responsive-mobile/
    modern-web-patterns/
    content-strategy/
    emotional-design-ethics/
    ux-strategy/
  agent-architect/          # 48 topic files across 6 subcategories (52 numbered resources)
    experts/
    guides/
    frameworks/
    patterns/
    repos/
    surveys/
  security/                 # 71 files across 12 subcategories
    foundations/
    web-app-security/
    nextjs-security/
    python-backend-security/
    supabase-baas-database/
    api-auth-security/
    secrets-supply-chain/
    cloud-edge-security/
    ai-vibecoded-security/
    testing-monitoring-response/
    experts-standards/
    macos-native-security/
  memory-leaks/             # 15 topics across foundations, languages, cross-cutting and playbook
  readme/                   # 54 files: foundations, by-kind, cross-cutting, gallery of 39 repos, playbook
  open-source/              # 30 files + 1 script: foundations, by-area, gallery of 18 repos, playbook (OS-01 to OS-49)
synthesis/                  # Panel summaries + decision matrices
.claude/skills/             # Claude Code skill definitions
.claude/agents/             # Claude Code agent definitions (agent-architect)
```

## License

Personal knowledge base.
