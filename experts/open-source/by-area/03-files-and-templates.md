# Which repository files does a project need, and where do they go?

> **Category** · By area | **Stack** · GitHub projects | **Lifetime** · Launch, then on demand | **Checked** · 2026-12-07

## Profile

GitHub reads a fixed set of files and puts them where visitors look: the new-issue page (issue forms, `config.yml`, CONTRIBUTING, SUPPORT), the sidebar (license, security policy, code of conduct, citation, Sponsor button) and the pull request page (template, CONTRIBUTING). The checks are [OS-01](../playbook/09-checklist.md#os-01) to [OS-14](../playbook/09-checklist.md#os-14). The README, `docs/` and the FAQ are delegated to readme-expert ([OS-02](../playbook/09-checklist.md#os-02)).

## Rules

- **Locations.** For files that can live in several places GitHub checks `.github/`, then the repository root, then `docs/`. A license must be in each repository: it cannot be a default. [GitHub Docs, default community health files](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/creating-a-default-community-health-file), fetched 2026-12-07.
- **Account-level defaults.** A public `<owner>/.github` repository supplies CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, SUPPORT, ACCESSIBILITY, FUNDING.yml, issue and PR templates and `config.yml` to every repo of the owner that lacks its own. Issue templates are all-or-nothing: one valid template in the repo disables the defaults. Sindre Sorhus does this: Plash has no files of its own but GitHub reports a code of conduct, a contributing guide and funding links for it.
- **Security first.** SECURITY.md and a license are essential for every type. Rectangle's [SECURITY.md](../gallery/rectangle.md) is the model for one maintainer: it says so, names the supported version, lists scope and privileges, and states what the app does not collect.
- **Issue forms beat markdown templates.** A form (`.yml`) needs `name`, `description` and `body`. Use `config.yml` for `blank_issues_enabled`, and contact links to the private advisory page and the FAQ. Stats wires its FAQ into the form with a required checkbox. Keep blank issues on if the app opens `/issues/new` with a prefilled report.
- **Do not trust `community/profile` for templates.** The field was false for all 20 repos read, including ones with working forms. List `.github/ISSUE_TEMPLATE/` instead.
- **Say it is one person.** A sentence in CONTRIBUTING or SECURITY that the project has one maintainer sets the response-time expectation (Rectangle, Stats do it).
- **A file you will not honour is worse than none.** A code of conduct with no one to enforce it, or `good first issue` labels on a project that closes outside PRs, promise things the maintainer will not deliver.

## Patterns

**Bad ❌** CONTRIBUTING says "all contributions welcome" and the maintainer closes every PR.

**Good ✅**

~~~markdown
# Contributing
Fan Monitor has one maintainer. Bug reports and translations are welcome; unsolicited
pull requests may be closed. To build: docs/BUILDING.md. Before a commit: ./check.sh --all.
~~~

## Detection

`ls -a . .github .github/ISSUE_TEMPLATE docs`, then `os-audit.py` section **Files**. For the owner-level defaults: `gh api repos/OWNER/.github`.

## Sources

[S1](../resource-index.md#sources) [S2](../resource-index.md#sources) [S11](../resource-index.md#sources) [S14](../resource-index.md#sources) [S15](../resource-index.md#sources) [S22](../resource-index.md#sources); gallery: [Rectangle](../gallery/rectangle.md), [Stats](../gallery/exelban-stats.md), [Plash](../gallery/plash.md), [cli/cli](../gallery/github-cli.md).
