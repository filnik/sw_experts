---
name: open-source-project
description: 'Audit a repository against everything a healthy open source project should have, and report what is present, missing or weak with the fix for each. Use for “/open-source-project [repo path or owner/name]”, “audit my open source project”, “what is my repo missing”, “is this repo ready to go public”, “community health files”, “SECURITY.md and private vulnerability reporting”, “Dependabot, CodeQL, secret scanning”, “pin actions”, “Scorecard”, “notarize and release a macOS app”, “Homebrew tap, cask or formula”, “project icon and screenshots”, “sponsor button”, “bus factor”. Rates every item by project type (solo app, library, CLI, large project) so a one-person app is not pushed into bureaucracy. Read-only; applies fixes only when asked. Route the README, docs and FAQ to readme-expert and security depth to security-expert.'
---

# Open Source Project Expert

Resolve the following links from this skill's location. Keep the target repository separate from the knowledge base.

1. For a symptom or task use the [decision matrix](../../../synthesis/open-source-project-decision-matrix.md). For a learning path use the [synthesis](../../../synthesis/open-source-project.md). The [index](../../../experts/open-source/resource-index.md) lists every topic and every source with its date.
2. To audit, follow the [procedure](../../../experts/open-source/playbook/08-procedure.md) and rate with the [checklist](../../../experts/open-source/playbook/09-checklist.md) (OS-01 to OS-51). The argument is a local repository path or `owner/name`; with none, use the current directory.
3. **Keep the main session clean.** Hand the audit to a sub-agent (Explore, or a general agent on Sonnet or Opus, never Haiku) with the target and the paths of the procedure, checklist and collector. The agent runs the collector once, reads the files the script cannot judge, rates the items and returns only the report. The main session shows that report.

   ~~~sh
   GH_CONFIG_DIR=<the gh config that holds the owner's token> python3 -I <sw_experts>/experts/open-source/playbook/os-audit.py <path or owner/name>
   ~~~

   The script is read-only: GET calls and one GraphQL query through `gh`, plus the public Scorecard and Homebrew APIs. Run it with the sandbox off when `gh` cannot reach GitHub from inside it.
4. **Detect the type and size first** (solo app, library, CLI, large project) from the script's hints, the absence factor and the release assets, and say so on the first line. Size is people, not stars. Rate every item with that type's column in the [proportion matrix](../../../experts/open-source/foundations/02-proportion-by-project-type.md): essential, recommended, overkill or not applicable. Never push bureaucracy on a solo project.
5. **Report in five groups**: essential missing; recommended missing; present but weak; present and fine (one line); overkill for this project (skip, four words of reason). One line per item: `OS-NN · item · evidence · fix`. Add an OPEN list for what only the owner can see (admin-only settings, response times with no sample). Lead with evidence from files and API fields; mark anything unverified as unverified.
6. **Delegate.** The README, `docs/` and `docs/FAQ.md` go to `/readme-expert` (OS-02, OS-45 text). Threat models, privileged-helper hardening, signing and release verification, and history leak scans go to `/security-expert`. This audit only records that those artefacts exist.
7. **Offer, do not apply.** After the report list the fixes that change settings (with the exact `gh` command, for example `gh repo edit`, `gh api -X PUT repos/OWNER/REPO/private-vulnerability-reporting`) and the fixes that change files, then ask which to apply. Change nothing, set no setting and commit nothing unless the owner says so; branch protection or other settings may be edited by someone else at the same moment, so read, never write, during the audit. After approved fixes, re-run the collector and show before and after.
8. Write original copy. Quote at most a line from any studied repository and say which standard or surveyed repo supports a recommendation. Record the date you read each setting.
