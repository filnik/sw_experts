# Distributing & Updating an Indie macOS App

> **Category**: macos-native-security · **Stack**: macOS, GitHub Actions, Homebrew, SwiftPM, Sparkle 2 · **OWASP/CWE**: CWE-494 (Download of Code Without Integrity Check), CWE-347 (Improper Verification of Cryptographic Signature), CWE-829 (Inclusion of Functionality from Untrusted Control Sphere) · **Severity**: High · **Fan Monitor relevance**: `app/scripts/release.sh` prepares a signed and notarized DMG carrying the SwiftUI app and its root helper. The documented update path is manual replacement of the app, with a separate step for the running service.

## Profile

### What It Is

Direct distribution starts with a Developer ID-signed app and helper. A signed, notarized DMG delivers them together. The release record ties the **final stapled DMG** to an explicit version, source commit, and SHA-256 digest. If Homebrew or Sparkle serves the same file, bind each channel to those same bytes. An alternate archive, architecture, or delta has its own digest and evidence. [Apple distribution packaging](https://developer.apple.com/documentation/xcode/packaging-mac-software-for-distribution), [GitHub artifact attestations](https://docs.github.com/en/actions/concepts/security/artifact-attestations).

### Why It Matters (impact / blast radius)

A substituted package can put altered code on users’ Macs. For an app with a registered root helper, the release review must cover both the code that users first open and the helper that the app can register. Keep evidence for each independent check.

| Evidence | What a successful check establishes |
|---|---|
| Developer ID signature and Apple notarization ticket | The signed code or DMG satisfies the expected publisher requirement, and Apple issued a ticket after its automated checks. [Apple notarization](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution) |
| SHA-256 compared with a trusted digest | The downloaded byte sequence matches the one identified by the digest. The digest inherits trust from its source. [GitHub release asset API](https://docs.github.com/en/rest/releases/assets#get-a-release-asset), [Homebrew Cask Cookbook](https://docs.brew.sh/Cask-Cookbook) |
| GitHub immutable-release attestation | GitHub binds published release assets and the tag to a specific commit. [GitHub immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases) |
| GitHub Actions build provenance | A named workflow attested to the artifact digest. Verification can enforce a trusted workflow, source ref, and source commit. The builder’s controls determine how much trust to place in its claims. [GitHub CLI verification](https://cli.github.com/manual/gh_attestation_verify), [SLSA Build provenance](https://slsa.dev/spec/v1.2/build-provenance) |
| Homebrew cask digest or Sparkle EdDSA signature | A cask binds its chosen URL to the recipe’s digest. A configured Sparkle client verifies the update archive with its embedded public key. [Homebrew Cask Cookbook](https://docs.brew.sh/Cask-Cookbook), [Sparkle integration guide](https://sparkle-project.org/documentation/) |

### Where It Appears (affected stacks/components)

- The release script, its input commit and toolchain, Apple signing and notarization, and the final GitHub Release asset.
- The repository and CI that maintain a cask or tap, including any code that runs during loading or installation.
- The app’s update framework and embedded settings, the appcast host, and channels that publish update archives.
- The app’s `Package.swift` and top-level `Package.resolved`, Xcode project or workspace settings, and build jobs with signing or publishing authority.

### Key References (OWASP/CWE/CVE IDs)

- [CWE-494](https://cwe.mitre.org/data/definitions/494.html), [CWE-347](https://cwe.mitre.org/data/definitions/347.html), [CWE-829](https://cwe.mitre.org/data/definitions/829.html).
- The SLSA v1.2 Build track defines L1 as having provenance, L2 as signed provenance from a hosted build platform, and L3 as hardened builds. An attestation’s format and signature are only part of the level requirements. [SLSA Build track basics](https://slsa.dev/spec/v1.2/build-track-basics), [SLSA Build requirements](https://slsa.dev/spec/v1.2/build-requirements).

## Attack Surface & Techniques

### Attack Vectors

- **Mutable release assets.** A stable filename or versioned URL can still return substituted bytes if the host lets someone replace the asset. A digest posted alongside a mutable asset can be updated by someone who controls both. [GitHub immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases).
- **Attestation on an intermediate file.** A digest for the unstapled DMG or for a CI ZIP cannot verify the final DMG. An authorized publisher can also sign an artifact drawn from the wrong workflow or commit unless its policy checks the input. [Apple distribution packaging](https://developer.apple.com/documentation/xcode/packaging-mac-software-for-distribution), [GitHub CLI verification](https://cli.github.com/manual/gh_attestation_verify).
- **Publishing context exposed to untrusted input.** `pull_request_target` and `workflow_run` can have higher privileges. Review every checked-out ref, downloaded artifact, reused cache, action, and script that reaches a job with signing keys, attestation permission, or release write access. [GitHub secure use](https://docs.github.com/en/actions/reference/security/secure-use).
- **Changed tap or package selection.** A tap can evaluate Ruby when Homebrew loads it, including before any download checksum check. A dependency range can resolve to new versions when SwiftPM regenerates the top-level resolution. [Homebrew tap trust](https://docs.brew.sh/Tap-Trust), [SwiftPM dependency resolution](https://github.com/swiftlang/swift-package-manager/blob/main/Sources/PackageManagerDocs/Documentation.docc/ResolvingPackageVersions.md).
- **Update feed compromise.** A compromised appcast can withhold fixes or change what versions and release notes are advertised. An old release can remain correctly signed, so release authenticity and version freshness both need checks. [Sparkle integration guide](https://sparkle-project.org/documentation/), [Sparkle installer design](https://github.com/sparkle-project/Sparkle/blob/2.x/Documentation/Installation.md).

### Real-World Examples / CVEs

- **CVE-2025-30066 / GHSA-mrrh-fwg8-r2c3, March 2025.** The compromised `tj-actions/changed-files` action exposed runner secrets in Actions logs. Review the full action commit and what secrets the job can reach. [GitHub advisory](https://github.com/advisories/GHSA-mrrh-fwg8-r2c3).
- **GHSA-3x7w-j75x-ppq5, August 2026.** A Sparkle installer path-handling flaw could lead to local privilege escalation when the installer ran in the system domain. The advisory lists Sparkle through 2.9.5 as affected and 2.9.6 as patched for this issue. Check the full advisory list for the version you ship. [Sparkle advisory](https://github.com/sparkle-project/Sparkle/security/advisories/GHSA-3x7w-j75x-ppq5), [Sparkle advisories](https://github.com/sparkle-project/Sparkle/security/advisories).

### Threat Model (who, what, severity)

| Who | Where they can act | Property at risk | Severity |
|---|---|---|---|
| Compromised hosting or publishing account | Release asset, checksum, appcast | Integrity and freshness of distributed bytes | High |
| Untrusted contributor or compromised action | Build inputs, workflow execution, runner access | Signing and publishing authority | Critical |
| Compromised tap maintainer | Cask URL, digest, installation steps, Ruby | Integrity of download and local installation | High |
| Compromised dependency publisher | SwiftPM inputs to the signed build | Integrity of app or helper code | High |

## Mitigations

### Primary Defenses

- [ ] **Finalize the DMG before measuring it.** Apple’s direct distribution workflow signs nested code and signable containers from the inside out, notarizes the outermost container, and staples the ticket to the file users download. Fan Monitor additionally notarizes and staples the app before packaging, providing an app ticket that travels with the copied app. Compute SHA-256 and attest after all signing, packaging, and stapling. Retain the final exact file. [Apple packaging](https://developer.apple.com/documentation/xcode/packaging-mac-software-for-distribution), [Apple custom notarization workflow](https://developer.apple.com/documentation/security/customizing-the-notarization-workflow/).
- [ ] **Publish a specific, immutable release.** Protect release tags and their target commits. Attach the exact DMG and checksum to a draft before publishing an immutable GitHub Release. Use a new version/tag for corrected bytes. For an independently verifiable build claim, generate build provenance in the trusted workflow that produces the final DMG. For a manually signed release, record the reviewed commit and final digest, and identify any separate upstream build attestation by its own subject digest. [GitHub immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases), [GitHub build attestations](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations).
- [ ] **Verify the provenance policy.** Check the artifact subject digest, signing workflow, source ref and commit against release expectations. With SLSA, inspect the build type, builder, external parameters, and resolved dependencies when present. The attestation action’s `subject-path` should point to the final artifact. A workflow can make claims about files it merely received, so walk the generation path through any separate packaging or signing stage. [SLSA Build provenance](https://slsa.dev/spec/v1.2/build-provenance), [GitHub CLI verification](https://cli.github.com/manual/gh_attestation_verify), [`actions/attest` inputs](https://github.com/actions/attest).
- [ ] **Isolate release authority.** Use secret-free PR validation with a read-only token and a separate release path from a reviewed commit on a protected ref. For CI publishing, scope signing and notarization secrets to the protected release job, attestation write and OIDC permissions to the attestor, and `contents: write` to the publisher. Use an isolated runner and a release environment restricted to allowed refs with approval where available. Pin actions and remote reusable workflows to reviewed full commit SHAs. An enforced Actions dependency lockfile can cover actions, including transitive actions. Keep explicit SHA pins for reusable workflow calls. [GitHub secure use](https://docs.github.com/en/actions/reference/security/secure-use), [GitHub environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments), [GitHub Actions dependency lockfiles](https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles).
- [ ] **Treat the cask as part of the release.** Use a version-specific HTTPS URL and the SHA-256 for each served asset, including per-architecture variants. Review the tap owner, relevant repository branch protections, and the entire cask as code. Prefer a simple `app` stanza for a drag-install bundle. Review `pkg`, `installer`, flight-step or legacy hook definitions, and the uninstall path for changes to privileges or files outside the app. Scope trust to the required cask where supported. Homebrew 6.0.0 made explicit trust for non-official taps the default. [Homebrew Cask Cookbook](https://docs.brew.sh/Cask-Cookbook), [Homebrew tap trust](https://docs.brew.sh/Tap-Trust).
- [ ] **Make SwiftPM resolution repeatable.** For an app with external dependencies, review and track the top-level `Package.resolved`. Use `--force-resolved-versions` for SwiftPM CLI release builds or `-disableAutomaticPackageResolution` for Xcode CI. Review dependency location, version and revision changes alongside `Package.swift`, including new plugins or binary targets. The consumer’s app controls resolution, so a dependency’s own lockfile has no effect on that consumer. Record Swift/Xcode and SDK versions separately when they matter to build reproducibility. [SwiftPM dependency resolution](https://github.com/swiftlang/swift-package-manager/blob/main/Sources/PackageManagerDocs/Documentation.docc/ResolvingPackageVersions.md), [SwiftPM CLI options](https://github.com/swiftlang/swift-package-manager/blob/main/Sources/CoreCommands/Options.swift), [Apple SwiftPM CI guidance](https://developer.apple.com/documentation/xcode/building-swift-packages-or-apps-that-use-them-in-continuous-integration-workflows).

### Sparkle 2 for a future updater

- Confirm actual updater wiring and a shipped framework before applying Sparkle checks. Review the shipped `SUFeedURL` or the code that selects it, require HTTPS for the appcast and enclosures, and embed the trusted Ed25519 public key in `SUPublicEDKey`. Sign the final archive or delta and publish its `sparkle:edSignature` in the matching enclosure. Keep the private key off the feed host. [Sparkle integration guide](https://sparkle-project.org/documentation/), [Sparkle publishing](https://sparkle-project.org/documentation/publishing/).
- Use a monotonically increasing `CFBundleVersion` and matching `sparkle:version`. Sparkle’s regular app installer checks for a downgrade. A replayed feed can still hide a newer release or steer a client that starts on an even older build. Review channel selection, serve distinct products from their intended feeds, and ship a fixed rollback build with a new higher build number when necessary. Prefer regular app archives for this bundle. If using installer packages, review their documented downgrade protections explicitly. [Sparkle installer design](https://github.com/sparkle-project/Sparkle/blob/2.x/Documentation/Installation.md), [Sparkle publishing](https://sparkle-project.org/documentation/publishing/), [Sparkle package updates](https://sparkle-project.org/documentation/package-updates/).
- Sparkle 2.7.3 added `SUVerifyUpdateBeforeExtraction`. Sparkle 2.9 added `SURequireSignedFeed`, which requires the former and validates appcast and release-note signatures. The documented default signed-feed failure expiration is 20 days. Set `SUSignedFeedFailureExpirationInterval` to `0` if policy calls for persistent rejection of invalid feed signatures and the release process can recover a lost key. Review the Developer ID-signed DMG requirements for EdDSA key rotation before changing keys. [Sparkle customization](https://sparkle-project.org/documentation/customization/), [Sparkle key rotation](https://sparkle-project.org/documentation/#rotating-signing-keys).

### Secure Code Patterns

**Compare the file against an expected digest obtained from the release policy.**

**Bad ❌** — accepting a successfully computed digest leaves the downloaded bytes unchecked.

```sh
shasum -a 256 "$asset"
```

**Good ✅** — gate on the exit status of the comparison. Populate `expected_sha256` from trusted metadata for the exact release and asset.

```sh
actual=$(shasum -a 256 < "$asset") &&
  test "${actual%% *}" = "$expected_sha256"
```

### Defense in Depth

- Keep the inventory of tag, full source SHA, asset filename, final digest, and any cask or feed entries. Consumers should know which publisher and workflow they expect before reading the downloaded evidence. [GitHub CLI verification](https://cli.github.com/manual/gh_attestation_verify), [SLSA Build provenance](https://slsa.dev/spec/v1.2/build-provenance).
- Verify the exact remote release asset after publication and monitor for a cask or appcast moving to a different digest or version. After an incident, identify the affected digest, issue corrected bytes under a new version, and assess credentials using [42](../secrets-supply-chain/42-secrets-detection.md) and [70](../secrets-supply-chain/70-public-repository-leak-prevention.md). [GitHub immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases).

## How to Apply

### Decision Checklist

1. **Which bytes reach users?** Record the artifact name, digest, tag, and full commit. Verify the signed container and inspect the app and root helper using [64](64-code-signing-and-notarization.md). Record the immutable-release and build-provenance results independently.
2. **Can untrusted code reach credentials?** Start with every job or local entry point that can sign, attest or publish. Walk each input back to its trigger and resolved commit, including downloaded build outputs and scripts called indirectly.
3. **Is an updater actually shipped?** Follow the manual update instructions to the service handoff if none ships. If one ships, inspect the released bundle and same-channel appcast. Confirm archive signatures, version advancement, helper compatibility, and the planned service restart or re-registration in [63](63-launchd-service-management.md).

### Common Mistakes

- Reading the signer or digest from the very artifact under review and using it as the expected value.
- Attesting CI output and then stapling or repackaging it before upload.
- Taking a PR job’s artifact name, a version-shaped tag, or an approval as evidence of which code actually produced the package.
- Treating a Homebrew `auto_updates` setting as proof that the app has a working, authenticated updater.

### Integration with Other Topics

- [40 Dependency and supply-chain security](../secrets-supply-chain/40-dependency-supply-chain.md) and [41 CI/CD security](../secrets-supply-chain/41-cicd-security.md) cover dependency review and workflow isolation.
- [63 Service management](63-launchd-service-management.md) and [64 Code signing and notarization](64-code-signing-and-notarization.md) cover registration, nested-code identity, and signing checks.

## Resources

- Apple’s guides for signing, packaging and notarization. [Distribution signing](https://developer.apple.com/documentation/xcode/creating-distribution-signed-code-for-the-mac/), [Distribution packaging](https://developer.apple.com/documentation/xcode/packaging-mac-software-for-distribution), [Notarizing macOS software](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution).
- GitHub release and provenance verification. [Verify release integrity](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/verify-release-integrity), [GitHub CLI artifact verification](https://cli.github.com/manual/gh_attestation_verify), [SLSA Build provenance](https://slsa.dev/spec/v1.2/build-provenance).
- Package and updater references. [Homebrew Cask Cookbook](https://docs.brew.sh/Cask-Cookbook), [SwiftPM dependency resolution](https://github.com/swiftlang/swift-package-manager/blob/main/Sources/PackageManagerDocs/Documentation.docc/ResolvingPackageVersions.md), [Sparkle publishing](https://sparkle-project.org/documentation/publishing/).

## Verification checks

- [MP-15 · Review release automation and update inputs](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-15)
- [MP-22 · Match the final disk image to authenticated release evidence](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-22)
