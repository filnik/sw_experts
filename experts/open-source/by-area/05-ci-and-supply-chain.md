# How much CI and supply-chain hardening is enough?

> **Category** · By area | **Stack** · GitHub Actions projects | **Lifetime** · Launch, then at each release | **Checked** · 2026-12-07

## Profile

Checks [OS-26](../playbook/09-checklist.md#os-26) to [OS-37](../playbook/09-checklist.md#os-37) and [OS-53](../playbook/09-checklist.md#os-53). The cheap, high-value part is the same for every type: tests on pull requests, a read-only token, pinned actions kept fresh by Dependabot, static analysis. The costly part (SBOM, reproducible builds, detached signatures, Scorecard and Best Practices badges) pays only for libraries with downstream users and for large projects. In the survey none of the 10 macOS apps pins an action, publishes a checksum or attests a build; Brew, cli/cli, VS Code and Flask pin almost all.

## Rules

- **Tests on every PR.** Five of 10 macOS apps have no workflow at all. A workflow on `pull_request` and `push` with a timeout and a concurrency group is the baseline ([OS-26](../playbook/09-checklist.md#os-26)).
- **Least-privilege token.** `permissions: contents: read` at the top of each workflow, write scopes only on the job that needs them (`security-events: write` for CodeQL, `attestations: write` and `id-token: write` for attestations). Scorecard rates Token-Permissions High risk and warns on sensitive run-level permissions. Setting the repository default token to read-only does not show up in Scorecard's check.
- **Pin actions to SHAs, and keep them fresh.** A tag can move; a SHA cannot. Scorecard counts a tag as pinned only if it is backed by an immutable release. Pin with a comment (`@<sha> # v4.2.2`) and add the `github-actions` ecosystem to Dependabot so the pins update ([OS-28](../playbook/09-checklist.md#os-28)).
- **Static analysis.** CodeQL is free for public repositories and covers C/C++ and Swift; both are in mac-fans' workflow. A Best Practices passing criterion requires static analysis before releases ([OS-23](../playbook/09-checklist.md#os-23)).
- **Attestations, not just signatures.** GitHub artifact attestations (`actions/attest`, `gh attestation verify FILE -R OWNER/REPO`) record where and how an artifact was built. They need a CI-built release. Scorecard's Signed-Releases check does not read them: it looks for `.sig`, `.asc`, `.minisig`, `.sigstore`, `.intoto.jsonl` files (ripgrep attests and scores 0).
- **Scorecard and the badge are read-only checklists for small projects.** Read the public result once; do not chase the number. Scorecard's public result for VS Code dates from 2022, and curl, which runs the action, scores highest at 7.9.
- **Local builds are legitimate.** Many macOS apps sign and notarize on the maintainer's Mac because the Developer ID key and notary credentials live there. Then provenance attestation is unreachable; compensate with notarization, an EdDSA-signed update feed, checksums in the release notes and a documented runbook.
- **Dangerous workflows.** A `pull_request_target` workflow that checks out PR code with secrets is the Critical Scorecard finding. The audit script warns when the trigger appears.
- **Rerun jobs that found no runner.** On hosted macOS runners GitHub sometimes cancels a job before it starts ("not acquired by Runner"), which shows as a failure on main although nothing ran. The arm64 pool is shared, so `macos-26` is no fix. A Linux workflow on `workflow_run` reruns those jobs up to 3 times and raises an issue only on a real failure; mac-fans' `retry.yml` is the model, with `actions: write` and `issues: write` only and no checkout ([OS-53](../playbook/09-checklist.md#os-53)).
- **Immutable releases.** Once published, the tag and assets cannot be changed (title and notes still can). Upload all assets to a draft first. Brew, cli/cli and curl have it; ripgrep does not ([OS-37](../playbook/09-checklist.md#os-37)).

## Patterns

**Bad ❌**

~~~yaml
on: pull_request_target
jobs:
  build:
    steps:
      - uses: actions/checkout@v4
        with: { ref: ${{ github.event.pull_request.head.sha }} }
~~~

**Good ✅**

~~~yaml
permissions:
  contents: read
jobs:
  check:
    runs-on: macos-26
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@<40-char sha> # v4
        with: { persist-credentials: false }
~~~

## Detection

`os-audit.py` section **CI and supply chain** prints, per workflow, the top-level permissions block, external actions, pinned count and trigger flags. For the Scorecard result: `curl -s https://api.securityscorecards.dev/projects/github.com/OWNER/REPO`. Depth on secrets, pipelines and signing: [security-expert](../../../synthesis/security-expert.md).

## Sources

[S5](../resource-index.md#sources) [S6](../resource-index.md#sources) [S13](../resource-index.md#sources) [S17](../resource-index.md#sources); gallery: [Homebrew/brew](../gallery/homebrew-brew.md), [curl](../gallery/curl.md), [ripgrep](../gallery/ripgrep.md), [cli/cli](../gallery/github-cli.md), [bat](../gallery/bat.md).
