# Public Repository Leak Prevention

> **Category**: secrets-supply-chain · **Stack**: macOS / Git / GitHub · **OWASP/CWE**: CWE-798 (Hard-coded Credentials), CWE-540 (Sensitive Information in Source Code) · **Severity**: Critical · **Fan Monitor relevance**: The public repository ships source and signed, notarized DMGs. Review staged content and Git identities before publishing, and keep Developer ID exports and notary credentials out of release inputs, logs and assets.

## Profile

### What It Is

Treat each publication surface as a separate review target. Git publishes commit trees and identity metadata. A GitHub release can also publish separately uploaded assets and text. Build output can expose material through Actions logs or artifacts even when the source tree is clean. [GitHub sensitive-data removal](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository), [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use), [GitHub release management](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository).

### What to Protect

| Material | Exposure to review | Action if exposed |
|---|---|---|
| Developer ID signing identity exported as `.p12` / `.pfx` | Export file, its passphrase, Keychain backup, base64 copy in configuration or CI. The signing certificate and Team ID are public identifiers. | Treat a published signing-identity export as a compromise candidate even when password-protected. Stop using the identity, start Apple's Developer ID revocation process if private-key compromise is suspected, and prepare replacement-signed releases. Apple warns that revocation affects installation of apps signed with that certificate. [Xcode signing identity exports](https://developer.apple.com/documentation/Xcode/sharing-your-teams-signing-certificates), [Apple certificate revocation](https://developer.apple.com/help/account/reference/revoking-privileges/). |
| App Store Connect API `.p8` | Private signing key used to mint API JWTs. Key ID and issuer ID identify it. A team key can access all apps subject to its role. Apple documents that individual keys cannot use `notarytool`. | Revoke the exposed key immediately in App Store Connect and provision a replacement where required. [App Store Connect keys](https://developer.apple.com/documentation/AppStoreConnectAPI/creating-api-keys-for-app-store-connect-api). |
| `notarytool` profile / Apple app-specific password | `--keychain-profile` refers to a local Keychain item. The profile label may appear in source. The item contents, Apple Account sign-in identifier and exported keychain warrant review. | Revoke a leaked app-specific password under Apple Account → Sign-In and Security → App-Specific Passwords and replace the item. For a profile backed by an API key, revoke that key in App Store Connect. [Apple TN3147](https://developer.apple.com/documentation/technotes/tn3147-migrating-to-the-latest-notarization-tool), [Apple app-specific passwords](https://support.apple.com/en-us/102654), [Apple Notary API](https://developer.apple.com/documentation/notaryapi/submitting-software-for-notarization-over-the-web). |
| Sparkle EdDSA private key, if adopted | Keychain export and update-signing automation. The public `SUPublicEDKey` belongs in the app. | Secure the update publication path immediately, then follow Sparkle's rotation procedure for the app's update format and settings. Existing builds keep the old embedded trust until updated. [Sparkle signing and key rotation](https://sparkle-project.org/documentation/#rotating-signing-keys). |
| GitHub token | Personal access token, app/automation token, generated command, CI artifact or script trace. | Revoke a leaked PAT or other revocable token with its issuer. Replace it with a scoped credential and review the actions it could authorize during exposure. [GitHub token expiration and revocation](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/token-expiration-and-revocation). |
| Developer and tester data | Author, committer and tagger addresses, co-author and sign-off trailers, `/Users/<user>` paths, hostnames, serials, screenshot pixels and metadata, copied logs and real test fixtures. | Remove exposed copies where possible and coordinate history cleanup for data that remains sensitive. A publishing identity or fresh alias protects future publications. [GitHub commit email](https://docs.github.com/en/account-and-profile/how-tos/email-preferences/setting-your-commit-email-address), [GitHub sensitive-data removal](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository). |

### Key References

- [CWE-798](https://cwe.mitre.org/data/definitions/798.html) covers credentials embedded in code. [CWE-540](https://cwe.mitre.org/data/definitions/540.html) covers sensitive information embedded in source.

## Attack Surface & Techniques

1. **Partial staging.** A file can be clean in the editor while the index still holds the old bytes. Conversely, unstaged changes can contain local-only values that will never go into the commit. Changed lines can exclude an identifier in the unchanged part of a newly published file version. Read each changed post-image blob from the index. [Git diff `--cached`](https://git-scm.com/docs/git-diff), [Git cat-file](https://git-scm.com/docs/git-cat-file).
2. **Identity and history.** A new `user.email` applies to future commits. Earlier commits retain their original identities. Review raw author and committer fields and any identity embedded in commit/tag messages. Inspect the histories being published, including any branch or tag that still reaches a removed file. [GitHub commit email](https://docs.github.com/en/account-and-profile/how-tos/email-preferences/setting-your-commit-email-address), [Git log](https://git-scm.com/docs/git-log).
3. **Build and release inputs.** Local build directories, export archives, screenshots, debug bundles, log captures and automatic artifact uploads can bypass the Git index. Review the release assembly script's copy set and each uploaded file. Read image pixels and metadata locally. Avoid forwarding scanner output or decoded candidate values into CI logs. GitHub notes that automatic redaction may miss transformed secrets. [GitHub release management](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository), [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use).
4. **Coverage and bypass.** A hook can be skipped via `git commit --no-verify` or missed by contributors who have no installed hook. GitHub's user-level push protection defaults to on for public pushes, covers supported patterns and permits bypass without a repository bypass alert when repository protection is off. GitHub documents repo-level push protection as disabled by default. When enabled for a repository, contributors with write access can normally bypass with a reason, which generates audit and alert records. Review delegated bypass and exemptions. Large pushes and older token formats can escape blocking. [Git hooks](https://git-scm.com/docs/githooks), [GitHub push protection](https://docs.github.com/en/code-security/concepts/secret-security/push-protection), [GitHub coverage limits](https://docs.github.com/en/code-security/reference/secret-security/secret-scanning-scope).

## Mitigations

### Primary Defenses

- [ ] Keep key exports outside the checkout and release assembly paths. Use a Keychain profile for local notarization. Keep signers' public identifiers and credential references in configuration. Disable shell tracing around secret handling and inspect the file list used by release uploads. [Apple notarization workflow](https://developer.apple.com/documentation/security/customizing-the-notarization-workflow/), [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use).
- [ ] Use shared `.gitignore` rules for common local exports and build outputs. Use the local exclude file (usually `.git/info/exclude`) for machine-local names. `git rev-parse --git-path info/exclude` resolves its location. Both kinds of ignore rules operate on untracked files. Previously tracked copies must be removed from the index, and earlier commits remain a separate audit. Forced adds can bypass ignore rules. [Git ignore](https://git-scm.com/docs/gitignore), [Git add](https://git-scm.com/docs/git-add), [Git rev-parse](https://git-scm.com/docs/git-rev-parse).
- [ ] For local Git commits, configure the GitHub-generated `noreply` address for the repo and verify both effective identities with `git var`. Enable GitHub's email privacy and command-line push blocking in account settings. The push check examines the most recent commit's **author** email against the account's private addresses. Audit the whole outgoing range, committer metadata and message trailers locally. [Git var](https://git-scm.com/docs/git-var), [GitHub email address formats](https://docs.github.com/en/account-and-profile/reference/email-addresses-reference), [GitHub email push blocking](https://docs.github.com/en/account-and-profile/how-tos/email-preferences/blocking-command-line-pushes-that-expose-your-personal-email-address).
- [ ] Check the actual repository settings and alert access. GitHub runs secret scanning for public repositories automatically and free of charge. Repository push protection and user-visible alerts have their own settings. For organization repositories eligible for custom patterns, dry-run a synthetic pattern, publish it, and enable its push protection separately. Never submit the developer's personal strings as test samples or patterns. [GitHub enabling secret scanning](https://docs.github.com/en/code-security/how-tos/secure-your-secrets/detect-secret-leaks/enable-secret-scanning), [GitHub repository push protection](https://docs.github.com/en/code-security/how-tos/secure-your-secrets/prevent-future-leaks/enable-push-protection), [GitHub custom patterns](https://docs.github.com/en/code-security/how-tos/secure-your-secrets/customize-leak-detection/define-custom-patterns).

### Secure Code Patterns

**Bad ❌ — scan the checkout and expose matched lines.**

```bash
rg -n -F -f "$private_patterns" .
```

**Good ✅ — check changed paths and complete staged blobs using Git and macOS system utilities.**

Store one nonempty literal per LF-terminated line in a private file outside the checkout, readable only by the owner. Include the developer's private email, absolute home path, machine names and other identifiers relevant to the project. Provide the script through a reviewed local Git hook and keep the denylist file and hook diagnostics off the repository and CI. The hook keeps Git's inherited `GIT_INDEX_FILE`, which matters when a commit uses an alternate index, and denies gitlink changes until their contents can be reviewed. [Git hooks](https://git-scm.com/docs/githooks), [Git index and environment variables](https://git-scm.com/docs/git), [Git raw diff format](https://git-scm.com/docs/git-diff#_raw_output_format).

```bash
#!/bin/bash
set +e +x
set -o pipefail
export LC_ALL=C GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1
patterns="$HOME/.config/public-repo-guard/deny.txt"

fail() {
    printf '%s\n' 'Public repository guard blocked the commit. Review staged content and local guard setup privately.' >&2
    exit 1
}

[[ -f "$patterns" && -r "$patterns" && -s "$patterns" ]] || fail
grep -aFx -- '' "$patterns" >/dev/null 2>&1
[[ "$?" -eq 1 ]] || fail
shopt -s nocasematch

scan_changed_blobs() {
    local header path old_mode mode old_oid oid status
    local -a result

    while IFS= read -r -d '' header; do
        IFS= read -r -d '' path || return 1
        IFS=' ' read -r old_mode mode old_oid oid status <<< "$header" || return 1

        case "$status" in
            D) continue ;;
            A|M|T) ;;
            *) return 1 ;;
        esac
        case "$mode" in
            100644|100755|120000) ;;
            *) return 1 ;;
        esac
        case "$path" in
            *.p12|*.pfx|*.p8|*.keychain|*.keychain-db) return 1 ;;
        esac

        printf '%s\n' "$path" | grep -aF -f "$patterns" >/dev/null 2>&1
        [[ "$?" -eq 1 ]] || return 1

        git cat-file blob "$oid" 2>/dev/null | grep -aF -f "$patterns" >/dev/null 2>&1
        result=("${PIPESTATUS[@]}")
        [[ "${result[0]}:${result[1]}" == 0:1 ]] || return 1
    done
}

git diff --cached --raw -z --no-abbrev --no-renames --no-ext-diff \
    --no-relative --ignore-submodules=none --ita-invisible-in-index \
    2>/dev/null | scan_changed_blobs || fail
```

`--no-renames` makes a rename arrive as delete and add, so the destination is checked. `-z` protects path record boundaries, including filenames containing newlines. Git reads raw blobs without applying worktree filters, and `grep` sends all output to `/dev/null`. The guard covers exact single-line literals and the listed file suffixes. Review compressed or encoded payloads, screenshot pixels and metadata, Git LFS objects behind pointer blobs, commit messages, signatures and pre-existing history as separate inputs. [Git raw diff format](https://git-scm.com/docs/git-diff#_raw_output_format), [Git cat-file](https://git-scm.com/docs/git-cat-file), [GitHub Git LFS pointers](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-git-large-file-storage).

### Scanner Selection

| Tool | Appropriate use | Limits to account for |
|---|---|---|
| **Gitleaks** | Local rule-based scanning. `git --staged` uses a staged diff. Use `git --log-opts` to select history or `dir` for a reviewed export directory. | Pin and review rules, exclusions and inline allow markers. Use `--redact=100` and status-only output for automation. Treat binary content and archive traversal as explicit coverage decisions. [Gitleaks docs](https://github.com/gitleaks/gitleaks), [Gitleaks staged implementation](https://github.com/gitleaks/gitleaks/blob/v8.30.1/cmd/git.go). |
| **TruffleHog** | History or filesystem scans with provider detectors. | Use `--no-verification` for local work that must avoid credential validation over the network. Restrict results and raw output to a private review environment. Keep unknown and unverified findings in the review scope. [TruffleHog docs](https://github.com/trufflesecurity/trufflehog). |
| **detect-secrets** | Use an audited baseline with the pre-commit hook to flag new findings in an existing codebase. | Audit baseline additions before accepting them. Disable optional network verification with `--no-verify` when running offline. [detect-secrets docs](https://github.com/Yelp/detect-secrets). |
| **ggshield** | The GitGuardian pre-commit scan checks staged changes via the scanning API documented for that integration. | Confirm deployment and data handling before sending source to any scanning service. Keep the private literal check local. [ggshield pre-commit docs](https://docs.gitguardian.com/ggshield-docs/reference/secret/scan/pre-commit), [GitGuardian API-backed scanning](https://docs.gitguardian.com/internal-repositories-monitoring/ggshield/getting_started). |

## How to Apply

### Before Publishing

1. Verify the staged paths and blobs, the actual outgoing commits' identities and trailers, and the repository's GitHub controls. Review the current [supported pattern matrix](https://docs.github.com/en/code-security/reference/secret-security/supported-secret-scanning-patterns) for each credential type. Account for keys in encrypted or binary containers and for developer PII directly in local review.
2. Before the first public push, inspect all intended branches and tags from a complete clone. Record which refs were present in the scan. Use a local secret scanner for Git history and check known identifiers in paths, blobs, raw identities and messages. GitHub discussions, Releases and Actions artifacts need their own review. [Git log](https://git-scm.com/docs/git-log), [GitHub secret scanning scope](https://docs.github.com/en/code-security/concepts/secret-security/secret-scanning), [GitHub sensitive-data removal](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).
3. Preflight the release's explicit upload list. Review any redacted example logs, fixture images or support bundles locally before packaging. Use [64 for signing and notarization](../macos-native-security/64-code-signing-and-notarization.md), [68 for release integrity](../macos-native-security/68-macos-distribution-and-updates.md) and [69 for diagnostics privacy](../macos-native-security/69-local-data-privacy.md).

### If Something Reaches a Public Surface

1. **Revoke or rotate exposed credentials first.** For a key confined to the local index, correct the index and establish whether the value ever reached logs, remote commits, artifacts or another recipient. For a credential sent outside its trust boundary, use the issuer path above before spending time rewriting Git. [GitHub sensitive-data removal](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).
2. Remove public release assets, logs or other copies at their own publication surfaces. For non-rotatable sensitive content where changing history is justified, coordinate an owner-led rewrite from a fresh clone using `git-filter-repo` v2.47 or newer. `--sensitive-data-removal --invert-paths --path` removes files at every supplied historical path. `--replace-text` covers non-binary blob text, `--replace-message` covers commit/tag messages and `--mailmap` rewrites author, committer and tagger identities. Keep replacement maps outside the checkout. [GitHub sensitive-data removal](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository), [git-filter-repo manual](https://github.com/newren/git-filter-repo/blob/main/Documentation/git-filter-repo.txt).
3. Check rewritten refs before publishing the replacement history. Coordinate affected PR refs and cached views with GitHub Support when the data cannot be rendered non-sensitive, and coordinate cleanup of forks and existing clones with their owners. Commit IDs and signatures can change, and independent copies can survive. For a still-valid credential, issuer revocation remains the access control. [GitHub sensitive-data removal](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).

## Resources

- **Local Git controls:** [gitignore](https://git-scm.com/docs/gitignore), [githooks](https://git-scm.com/docs/githooks), [git-filter-repo manual](https://github.com/newren/git-filter-repo/blob/main/Documentation/git-filter-repo.txt).
- **GitHub controls:** [Secret scanning](https://docs.github.com/en/code-security/concepts/secret-security/secret-scanning), [Push protection](https://docs.github.com/en/code-security/concepts/secret-security/push-protection), [Commit email](https://docs.github.com/en/account-and-profile/how-tos/email-preferences/setting-your-commit-email-address), [Removing sensitive data](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).
- **Related topics:** [39 Secrets Management](39-secrets-management.md), [41 CI/CD Security](41-cicd-security.md), [42 Secrets Detection](42-secrets-detection.md), [56 Incident Response](../testing-monitoring-response/56-incident-response.md).

## Verification checks

- [MP-16 · Inspect the staged-content guard](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-16)
- [MP-17 · Check public history without printing credentials](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-17)
- [MP-18 · Check commit email privacy](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-18)
