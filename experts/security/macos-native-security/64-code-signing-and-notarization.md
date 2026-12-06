# macOS Code Signing, Hardened Runtime & Notarization

> **Category**: macos-native-security · **Stack**: macOS, Security.framework, shell · **OWASP/CWE**: CWE-347 (Improper Verification of Cryptographic Signature), CWE-426 (Untrusted Search Path), CWE-798 (Hardcoded Credentials) · **Severity**: Critical · **Fan Monitor relevance**: The app bundle contains `Contents/MacOS/fancurve`, which runs as root when registered through `SMAppService`. Verify the app and daemon against their own expected Developer ID identities, then check the tickets on the app and signed disk image. [Fan Monitor distribution notes](https://github.com/filnik/mac-fans#from-the-disk-image)

## Profile

### What It Is

- **Code signature and signing identity.** A code signature seals executable content and, for an app, bundle resources and nested-code references. A Developer ID Application identity consists of an Apple-issued certificate and its private key. Ad-hoc signing (`codesign --sign -`) supplies a code seal without an identity and is suitable for local builds. `codesign --verify` can pass for either kind of signature. [TN3126](https://developer.apple.com/documentation/technotes/tn3126-inside-code-signing-hashes) · [TN3161](https://developer.apple.com/documentation/technotes/tn3161-inside-code-signing-certificates) · Local `codesign(1)`
- **Designated requirement (DR).** The DR is the code's own identity rule that macOS can use to recognize later versions. Developer ID rules typically identify the signer and the signer-chosen code identifier. A bundle identifier normally supplies the code identifier for an app. Give a standalone daemon its own explicit identifier with `--identifier`. Distribution checks can apply an independent requirement that pins the Apple anchor, Developer ID Application certificate type, expected Team ID, and identifier for each item. [TN3127](https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements) · [Distribution signing](https://developer.apple.com/documentation/xcode/creating-distribution-signed-code-for-the-mac)
- **CDHash.** The CodeDirectory records hashes that seal the code and other signature inputs. Its hash identifies a particular signed code representation and is useful for matching notary logs to the item checked. A universal binary has separate signatures by architecture, and legacy targets may have multiple hash algorithms. Use the DR or an external Team ID and identifier requirement across releases. Use CDHash to identify the relevant signed slice. [TN3126](https://developer.apple.com/documentation/technotes/tn3126-inside-code-signing-hashes) · [Apple DTS on Gatekeeper diagnostics](https://developer.apple.com/forums/thread/706379)
- **Hardened Runtime and entitlements.** Set `--options runtime` on each main executable, including the root helper. macOS 10.14 and later honor the flag. Enabled runtime exceptions can relax individual protections. Library validation normally allows Apple-signed libraries or libraries signed by the executable's team. `com.apple.security.cs.allow-dyld-environment-variables` lets `dyld` read `DYLD_` variables, and `com.apple.security.cs.disable-library-validation` removes the expected library-signer restriction. Keep both off for a helper that needs neither. [Hardened Runtime](https://developer.apple.com/documentation/security/hardened-runtime) · [DYLD entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.security.cs.allow-dyld-environment-variables) · [Library validation entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.security.cs.disable-library-validation) · Local `codesign(1)`
- **Notarization and Gatekeeper.** Apple scans the Developer ID-signed submission for known malicious content and signing issues. Acceptance yields a ticket available online. Stapling attaches a ticket so Gatekeeper can find it offline. Gatekeeper also applies system policy and can reject code with a valid signature or ticket. Apple can revoke tickets after issuance. [Notarizing macOS software](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution) · [Apple Platform Security](https://support.apple.com/en-lamr/guide/security/-sec469d47bd8/web)

### Why It Matters (impact / blast radius)

Require the exact helper identity and signer at release time because the daemon runs as root. Enforce installation and launch constraints as described in topic 63. Review the root helper's runtime exceptions as changes to the root process's trust boundary. [TN3127](https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements) · [Hardened Runtime](https://developer.apple.com/documentation/security/hardened-runtime)

### Where It Appears (affected stacks/components)

- The `.app`, the daemon's standalone Mach-O, and any embedded executables, frameworks, and plug-ins.
- The signed DMG and the app users copy out of it. Each can carry a ticket. The standalone Mach-O is covered by notarization without being stapled directly. [Customizing the notarization workflow](https://developer.apple.com/documentation/security/customizing-the-notarization-workflow) · [Packaging Mac software](https://developer.apple.com/documentation/xcode/packaging-mac-software-for-distribution)
- The signing host or trusted release job, the Developer ID private key or `.p12` backup, and the notary credentials. [Apple signing identities](https://developer.apple.com/documentation/xcode/sharing-your-teams-signing-certificates) · [GitHub runner keychain example](https://docs.github.com/en/actions/how-tos/deploy/deploy-to-third-party-platforms/sign-xcode-applications)

## Attack Surface & Techniques

### Attack Vectors

1. **The artifact defines the acceptance policy.** Checking an artifact against its own DR can accept internally consistent code from an unexpected signer. A name from `Info.plist`, `TeamIdentifier=` in display output, or an `accepted` policy verdict alone leaves parts of the expected identity unchecked. Pin the full policy using the requirement evaluator. [TN3127](https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements) · Local `codesign(1)` and `spctl(8)`
2. **The app and the root helper are checked as one identity.** Recursive verification checks recognized nested signatures and the outer seal. Verify the signed daemon directly against its distinct expected identifier and Team ID. Inventory Mach-O code in other paths and verify each item as code. [Distribution signing](https://developer.apple.com/documentation/xcode/creating-distribution-signed-code-for-the-mac) · [TN3126](https://developer.apple.com/documentation/technotes/tn3126-inside-code-signing-hashes) · Local `codesign(1)`
3. **Runtime exceptions weaken library and debugger controls.** A broad loading exception expands which code may enter the root process. Debug or JIT exceptions can also remove specific runtime protections. Review the entitlements embedded in every shipped executable and architecture slice. [Hardened Runtime](https://developer.apple.com/documentation/security/hardened-runtime) · [Resolving common notarization issues](https://developer.apple.com/documentation/security/resolving-common-notarization-issues)
4. **Signing and notarization credentials are exposed.** A `.p12` can contain the Developer ID private key. With access to that identity, another party can sign software attributed to the team. Notary credentials separately authorize submissions to Apple. A protected release environment needs both secrets handled as credentials and access limited to the people and jobs that use them. [Apple signing identities](https://developer.apple.com/documentation/xcode/sharing-your-teams-signing-certificates) · [Customizing the notarization workflow](https://developer.apple.com/documentation/security/customizing-the-notarization-workflow)

### Real-World Examples

- A local Fan Monitor ad-hoc app and its `fancurve` both had the expected identifiers and runtime flags and passed internal signature verification. Both failed the independent Developer ID requirement. The ad-hoc DMG failed Gatekeeper assessment and had no stapled ticket. [Fan Monitor release instructions](https://github.com/filnik/mac-fans#release) · Local observation, macOS 26.5.1
- Apple documents cases where a ticket exists for the app but a referenced library is missing a ticket. When diagnosing a failure, compare the affected CDHash and architecture to the notary submission record, especially when the app or its libraries were rebuilt afterward. [Apple DTS on Gatekeeper diagnostics](https://developer.apple.com/forums/thread/706379)

### Threat Model (who, what, severity)

| Who | Action or failure | Property affected | Severity |
|---|---|---|---|
| Artifact supplier | Substitutes an app or helper signed by an unexpected team | Authenticity, integrity | Critical |
| Local process with influence over library loading | Supplies code to a root helper with weak loading policy | Privilege boundary | Critical |
| Party with signing credentials | Signs software under the release team's identity | Authenticity | Critical |
| Release operator | Publishes a package whose required ticket is missing or invalid | Availability on a fresh offline Mac | High |

## Mitigations

### Primary Defenses

- [ ] Keep expected identifiers and Team ID in reviewed release policy. Require `anchor apple generic`, Developer ID issuer marker `1.2.840.113635.100.6.2.6`, Developer ID Application leaf marker `1.2.840.113635.100.6.1.13`, leaf `subject.OU` for Team ID, and the exact code identifier. The Apple anchor gives the OID predicates meaning. The Developer ID Installer leaf marker is separate (`1.2.840.113635.100.6.1.14`). [TN3127](https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements)
- [ ] Sign code inside out with the Developer ID Application identity. Use a secure timestamp (`--timestamp`) and `--options runtime` for the app and the standalone daemon. Finish modifying and assembling the bundle before signing its outer envelope. Use `--deep` during verification and sign each item explicitly with its own flags and entitlements. [Distribution signing](https://developer.apple.com/documentation/xcode/creating-distribution-signed-code-for-the-mac) · [Resolving common notarization issues](https://developer.apple.com/documentation/security/resolving-common-notarization-issues)
- [ ] Keep library validation enabled and use the minimum entitlements per executable. Look explicitly for `com.apple.security.get-task-allow`, `com.apple.security.cs.allow-dyld-environment-variables`, `com.apple.security.cs.disable-library-validation`, `com.apple.security.cs.allow-jit`, `com.apple.security.cs.allow-unsigned-executable-memory`, and `com.apple.security.cs.disable-executable-page-protection`. Fan Monitor's release policy calls for no entitlements on either executable. [Hardened Runtime](https://developer.apple.com/documentation/security/hardened-runtime) · [Notarizing macOS software](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution) · [Fan Monitor release instructions](https://github.com/filnik/mac-fans#release)
- [ ] Submit the signed container with `xcrun notarytool submit` using `--wait` and require `status: Accepted`. Review the log for the submission with `notarytool log`. Apple stopped accepting `altool` and Xcode 13 or earlier uploads on 2023-11-01. Staple the exact accepted deliverable with `xcrun stapler staple`, then verify its signature, ticket and platform assessment. Re-signing invalidates an existing staple. [Customizing the notarization workflow](https://developer.apple.com/documentation/security/customizing-the-notarization-workflow) · [Notarizing macOS software](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution) · Local Xcode `stapler(1)` and `notarytool` help
- [ ] Keep the signing private key on the trusted signing host in a protected Keychain, or use a signing identity backed by a supported hardware token. If CI needs a `.p12`, store the encrypted export and password as restricted release secrets, import it into a temporary keychain, and remove temporary material on job completion. Keep App Store Connect `.p8` credentials or an Apple Account app-specific password in a protected secret store. On a signing host, provision a Keychain profile with `notarytool store-credentials` and pass its profile name to `--keychain-profile`. Keep credential values and exports out of repos, job output, artifacts and shell traces. Confirm custody from workflow configuration or redacted owner evidence without opening the actual credentials or keychain. [TN3161](https://developer.apple.com/documentation/technotes/tn3161-inside-code-signing-certificates) · [Apple signing identities](https://developer.apple.com/documentation/xcode/sharing-your-teams-signing-certificates) · [GitHub runner keychain example](https://docs.github.com/en/actions/how-tos/deploy/deploy-to-third-party-platforms/sign-xcode-applications) · [Customizing the notarization workflow](https://developer.apple.com/documentation/security/customizing-the-notarization-workflow)

### Secure Code Patterns

**Bad ❌** Accept structural integrity as proof of the publisher.

```sh
codesign --verify --deep --strict "$app"
```

**Good ✅** Check every sealed item and evaluate separate expected identities. The public Team ID and code identifiers below are the Fan Monitor release policy. Set `app` to the inspected `.app` path.

```sh
helper="$app/Contents/MacOS/fancurve"
team='V82MZ523W9'

verify_identity() {
    local requirement="anchor apple generic
        and certificate 1[field.1.2.840.113635.100.6.2.6] exists
        and certificate leaf[field.1.2.840.113635.100.6.1.13] exists
        and certificate leaf[subject.OU] = \"$team\"
        and identifier \"$2\""

    csreq -r "=$requirement" -t >/dev/null &&
        codesign --verify --strict --all-architectures --verbose=1 -R "=$requirement" "$1"
}

codesign --verify --deep --strict --all-architectures --verbose=2 "$app" &&
    verify_identity "$app" 'dev.neednerd.fanmonitor' &&
    verify_identity "$helper" 'dev.neednerd.fancurve'
```

`csreq` compiles the expression and prints its canonical form with `-t`. `codesign -R` evaluates it against the artifact. `codesign --display -r -` shows the artifact's own DR for diagnosis. Run the gate on the actual distribution bundle. [TN3127](https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements) · Local `csreq(1)` and `codesign(1)`

## How to Apply

### Decision Checklist

1. **Which items ship?** Record the app, root helper, and any other executable items with their locations, expected publisher, identifiers, supported architectures, and entitlement allowlist. Inspect the bundle from the exact release candidate.
2. **What needs a ticket?** Apple documents submitting and stapling the outermost container for ordinary nested distributions. For Fan Monitor's policy the copied app must also carry its own ticket. Submit a ZIP of the signed app, staple the app, assemble and sign the DMG containing that version, then submit and staple the DMG. ZIP archives and standalone Mach-O files cannot themselves be stapled. [Packaging Mac software](https://developer.apple.com/documentation/xcode/packaging-mac-software-for-distribution) · [Customizing the notarization workflow](https://developer.apple.com/documentation/security/customizing-the-notarization-workflow) · [Fan Monitor release instructions](https://github.com/filnik/mac-fans#release)
3. **Did the release bytes change?** If the code was re-signed or rebuilt after submission, recheck which CDHash Apple accepted and repeat signing, notarization, and stapling on the affected deliverables in the correct order. [Apple DTS on Gatekeeper diagnostics](https://developer.apple.com/forums/thread/706379) · Local Xcode `stapler(1)`
4. **Did a credential escape?** Treat it as compromised. For a Developer ID signing key, contact Apple about certificate revocation and investigate which submissions and tickets require revocation. Rotate the exposed notary credential separately. Follow [42 Secrets Detection](../secrets-supply-chain/42-secrets-detection.md) for leak response. [Apple certificate guidance](https://developer.apple.com/help/account/certificates/certificates-overview) · [Notarizing macOS software](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution)

### What Each Check Establishes Offline

| Check | Evidence it provides |
|---|---|
| `csreq -r "=$requirement" -t` | Parses and canonicalizes the requirement locally. Evaluating a signer requires a separate artifact verification. |
| `codesign --display` | Reads embedded metadata locally, including DR, CDHash, runtime flags, timestamp, and entitlements. Use the verification mode for proof of integrity or an identity match. |
| `codesign --verify --deep --strict` and `codesign --verify -R` | Check the local seal and the supplied policy using available trust material. Gatekeeper acceptance and current revocation status require separate evidence. `--check-notarization` explicitly forces an online check. |
| `stapler validate` | Checks the attached ticket against the ticketing service. An online success supplies evidence of a valid staple. Connectivity failure leaves the ticket check inconclusive. |
| `spctl --assess` or `syspolicy_check distribution` | Report a policy or pre-distribution verdict on the test Mac. Results depend on the input and host state. An offline first-open test on a fresh Mac or VM with a quarantined benign release verifies whether the stapled delivery works for that host. Check each supported macOS version for its verdict and use online evidence for current revocation status. |

[TN3127](https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements) · [Apple DTS on testing notarized products](https://developer.apple.com/forums/thread/130560) · [Apple Platform Security](https://support.apple.com/en-lamr/guide/security/-sec469d47bd8/web) · Local `codesign(1)`, `csreq(1)`, `spctl(8)`, and Xcode `stapler(1)`

### Integration with Other Topics

- **62** covers authentication and authorization of a process connecting to the helper. **63** covers `SMAppService` placement and launch constraints. **68** covers artifact provenance and delivery. **70** covers repository and log leaks.

## Resources

### Essential Reading

- Apple [TN3127, Inside Code Signing: Requirements](https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements), [TN3126, Hashes](https://developer.apple.com/documentation/technotes/tn3126-inside-code-signing-hashes), and [TN3161, Certificates](https://developer.apple.com/documentation/technotes/tn3161-inside-code-signing-certificates).
- Apple [Creating distribution-signed code for macOS](https://developer.apple.com/documentation/xcode/creating-distribution-signed-code-for-the-mac), [Hardened Runtime](https://developer.apple.com/documentation/security/hardened-runtime), and [Notarizing macOS software before distribution](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution).
- Apple [Resolving common notarization issues](https://developer.apple.com/documentation/security/resolving-common-notarization-issues) and [Testing a Notarised Product](https://developer.apple.com/forums/thread/130560).
- MITRE [CWE-347](https://cwe.mitre.org/data/definitions/347.html), [CWE-426](https://cwe.mitre.org/data/definitions/426.html), and [CWE-798](https://cwe.mitre.org/data/definitions/798.html).
- Local help and man pages `codesign --help`, `spctl --help`, `csreq -h`, `xcrun stapler help`, `man codesign`, `man spctl`, `man csreq`, and `xcrun man stapler`.

### Practice Exercise

Run the seal and signer checks against a harmless Apple system app and a Developer ID app. For the latter, repeat with an intentionally mismatched identifier and confirm that the policy check rejects it while its seal remains valid.

## Verification checks

- [MP-06 · Pin the release identity independently](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-06)
- [MP-19 · Verify sealed code and the independent release identities](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-19)
- [MP-20 · Check hardened runtime and exceptions on every slice](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-20)
- [MP-21 · Check Gatekeeper and the distributed tickets](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-21)
- [MP-24 · Trace signing and notarization credentials](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-24)
