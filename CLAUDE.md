# Experts Agents — Claude Code Instructions

A curated knowledge base of software engineering expertise, organized as expert panels for Claude Code.

## How to Use

### Skills (slash commands)
Use these from any project that includes this knowledge base:
- `/software-architect` — architectural decisions, design patterns, system design, databases, cloud, security, DevOps
- `/python-expert` — Pythonic code, frameworks, testing, tooling
- `/typescript-expert` — type system, React, Node.js, testing, build tools
- `/ux-ui-expert` — UX strategy, visual design, accessibility, design systems
- `/agent-architect` — AI agent design, multi-agent orchestration, prompt/context engineering, agent frameworks
- `/security-expert` — security of Next.js, Python backends, Supabase, APIs, cloud/edge, secrets & supply chain, and AI-generated ("vibecoded") code, plus macOS privileged software and public repository leak prevention
- `/memory-leak-expert` — static review for memory and resource leaks, retained work and unbounded growth
- `/readme-expert` — writing and reviewing READMEs (macOS apps, CLIs, libraries), from a gallery of well-loved repos
- `/open-source-project [repo path or owner/name]` — read-only audit of a repository against what a healthy open source project has (files, settings, CI and supply chain, releases, community), rated by project type; applies fixes only when asked

### Agent (proactive)
The repo also ships agent definitions at `.claude/agents/agent-architect.md` and `.claude/agents/security-expert.md` so those experts can be invoked proactively (not only via slash command). They point at the same knowledge base.

The [Memory Leak Expert agent](.claude/agents/memory-leak-expert.md) uses the [static leak-audit playbook](experts/memory-leaks/playbook/15-static-audit.md).

The [README Expert agent](.claude/agents/readme-expert.md) uses the [README playbook](experts/readme/playbook/).

The Open Source Project panel has no agent file: run `/open-source-project` and let it delegate the audit to a sub-agent. Its collector is [os-audit.py](experts/open-source/playbook/os-audit.py) and its checklist is [OS-01 to OS-49](experts/open-source/playbook/09-checklist.md).

### Quick Reference
1. Read `synthesis/` files for high-level overviews of each panel
2. Use `synthesis/decision-matrix.md` for cross-panel trade-off comparisons (and `synthesis/agent-architect-decision-matrix.md` / `synthesis/security-expert-decision-matrix.md` for AI-agent- and security-specific ones)
3. Dive into `experts/` files for detailed guidance on specific topics (the security panel also has a tabular `experts/security/resource-index.md` for fast lookup)

## Structure
```
experts/                # 277 topic files (length varies by topic)
  architect/            # 66 files — 11 subcategories
  python/               # 20 files — 4 subcategories
  typescript/           # 20 files — 4 subcategories
  ux-ui/                # 37 files — 12 subcategories
  agent-architect/      # 48 topic files — 6 subcategories (52 numbered resources)
  security/             # 71 files — 12 subcategories
  memory-leaks/         # 15 topics — 4 subcategories
  readme/               # 54 files — foundations, by-kind, cross-cutting, gallery, playbook
  open-source/          # 30 files + 1 script — foundations, by-area, gallery of 18 repos, playbook (OS-01 to OS-49)
synthesis/              # Panel summaries + decision matrices
.claude/skills/         # Claude Code skill definitions
.claude/agents/         # Claude Code agent definitions (agent-architect, security-expert)
```

## Language
All expert content is written in English.
