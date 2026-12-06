# launchd, SMAppService & Background Task Management

> **Category**: macos-native-security · **Stack**: macOS / Swift / launchd · **OWASP/CWE**: CWE-427 (Uncontrolled Search Path Element), CWE-732 (Incorrect Permission Assignment for Critical Resource) · **Severity**: Critical · **Fan Monitor relevance**: The app registers the bundled `dev.neednerd.fancurve.plist` with `SMAppService.daemon(plistName:)`. Its `BundleProgram` points to `Contents/MacOS/fancurve`, which runs with root privileges, and the source installer has a legacy job with the same label.

## Profile

### What It Is

`launchd` manages service jobs. A system `LaunchDaemon` can run before login and normally runs as root unless its configuration specifies an account. A `LaunchAgent` runs in a user's context. On macOS 13 Ventura and later, `SMAppService` lets a signed app register jobs using plists packaged in its bundle. For an app containing a registered launch daemon, Apple's public SDK also requires notarization. [Apple Service Management](https://developer.apple.com/documentation/servicemanagement/), [Apple migration guide](https://developer.apple.com/documentation/servicemanagement/updating-helper-executables-from-earlier-versions-of-macos), SDK `SMAppService.h`.

Three pieces of evidence answer different questions.

| Question | Evidence |
|----------|----------|
| Which file is the job configured to execute? | The plist named by `SMAppService.daemon(plistName:)` resides in `Contents/Library/LaunchDaemons/`. Its `BundleProgram` resolves relative to the registered app bundle. `Label` identifies the job. `ProgramArguments`, if present alongside `BundleProgram`, supplies the argument vector. See `launchd.plist(5)`. |
| Is the service eligible to run? | `SMAppService.status` reports registration and approval. `register()` submits the job. A registered daemon is bootstrapped after administrator approval in System Settings and at subsequent boots if its containing app is accessible before login. |
| Which code is eligible to start from that plist? | On macOS 14 and later, `launchd` evaluates the plist's `SpawnConstraint` against the proposed executable when spawning. Use the job's reported path and process state as local diagnostics, and validate the on-disk executable and constraint separately. |

[Apple migration guide](https://developer.apple.com/documentation/servicemanagement/updating-helper-executables-from-earlier-versions-of-macos), [Apple `register()` reference](https://developer.apple.com/documentation/servicemanagement/smappservice/register%28%29), [Apple constraint application guide](https://developer.apple.com/documentation/security/applying-launch-environment-and-library-constraints), SDK `SMAppService.h`.

| `SMAppService.Status` | Meaning |
|-----------------------|---------|
| `.enabled` | Registered and eligible to run. The job can still be idle, fail to start or exit. |
| `.requiresApproval` | Registered and awaiting user action in System Settings. Revoking consent can also produce this state. |
| `.notRegistered` | The service has no registration or was previously unregistered according to SDK `SMAppService.h`. |
| `.notFound` | The framework could not find the service after an error. Verify packaging and service identity. |

[Apple `SMAppService.Status` reference](https://developer.apple.com/documentation/servicemanagement/smappservice/status-swift.enum), [Apple `.requiresApproval` reference](https://developer.apple.com/documentation/servicemanagement/smappservice/status-swift.enum/requiresapproval).

### Why It Matters (impact / blast radius)

A root daemon turns control of its executable, plist, or code-loading environment into a system integrity issue. Approval and Background Task Management (BTM) establish the user's permission and visibility. At launch, a trusted, signed configuration plus `SpawnConstraint` identifies the expected executable. File permissions and the update path protect the configuration that declares the constraint. See [Apple WWDC23 session 10266](https://developer.apple.com/videos/play/wwdc2023/10266/) and [Apple's signed-bundle sample](https://developer.apple.com/documentation/servicemanagement/updating-your-app-package-installer-to-use-the-new-service-management-api).

### Where It Appears (affected stacks/components)

| macOS | Relevant behavior |
|-------|-------------------|
| Before 13 | Legacy launchd installs use paths such as `/Library/LaunchDaemons`, `/Library/LaunchAgents` and `~/Library/LaunchAgents`. |
| 13.0 Ventura | `SMAppService` and the bundle-relative `BundleProgram` layout are available. Background items have System Settings attribution and controls. |
| 13.3 and later | Embedded self, parent and responsible launch constraints are enforced. Check availability of the facts used. |
| 14.0 Sonoma and later | `SpawnConstraint` in the launchd plist and embedded library constraints are enforced. Managed devices can report background-task status declaratively. |
| 26 and later | Apple documents a prompt for app-started background tasks that stay active after the app quits, with exceptions for specified managed bundle/team rules. |

[Apple migration guide](https://developer.apple.com/documentation/servicemanagement/updating-helper-executables-from-earlier-versions-of-macos), [Apple WWDC23 session 10266](https://developer.apple.com/videos/play/wwdc2023/10266/), [Apple Deployment guide](https://support.apple.com/en-gb/guide/deployment/depdca572563/web).

## Attack Surface & Techniques

### Attack Vectors

- **Executable replacement.** Write access to an installed helper or the directory entries that resolve its path can undermine a path-based job. Inspect the resolved file, the containing directories, the app's installation location and the updater's write authority. A matching Developer ID team and signing identifier constrain the accepted identity. An older executable with the same identity can still satisfy that policy. [Apple WWDC23 session 10266](https://developer.apple.com/videos/play/wwdc2023/10266/), [Apple constraint definition guide](https://developer.apple.com/documentation/security/defining-launch-environment-and-library-constraints).
- **Job definition or launch inputs.** Protect the signed plist, keep the executable selection fixed and audit arguments, environment and working directory for user-controlled code dependencies. For legacy jobs, review the absolute `Program` or the executable selected by `ProgramArguments[0]`, and the permissions on its entire path. The path fields have different semantics when `Program` is absent. See local `launchd.plist(5)` and [Apple's signed-bundle sample](https://developer.apple.com/documentation/servicemanagement/updating-your-app-package-installer-to-use-the-new-service-management-api).
- **Legacy registration survives migration.** An old `/Library/LaunchDaemons` plist can remain an independent boot-time entry point. The SDK says those legacy daemons continue to bootstrap without explicit approval in System Settings because file placement is permission-controlled. Review label collisions and ownership during upgrades and removals. [Apple migration guide](https://developer.apple.com/documentation/servicemanagement/updating-helper-executables-from-earlier-versions-of-macos), SDK `SMAppService.h`.
- **Unexpected library loads.** Keep Hardened Runtime library validation. If a necessary third-party library requires an exception, constrain the loader to the approved library signing identities on macOS 14 and later. Apple's implementation permits Apple-signed code, and the constraint needs to admit the product's own libraries if they are loaded. [Apple WWDC23 session 10266](https://developer.apple.com/videos/play/wwdc2023/10266/), [Apple constraint application guide](https://developer.apple.com/documentation/security/applying-launch-environment-and-library-constraints).

### Real-World Examples / CVEs

- Apple demonstrates a signed launchd plist whose `SpawnConstraint` requires both the developer team and a specific launch agent's signing identifier. The presentation describes executable replacement as a risk to persistent background execution. For a root daemon, the impact also includes executing with the daemon's privileges. [Apple WWDC23 session 10266, spawn constraint example](https://developer.apple.com/videos/play/wwdc2023/10266/?time=892).

## Mitigations

### Primary Defenses

- Package the daemon and plist together and sign the complete bundle. Use a fixed `BundleProgram` inside it. Protect the installed bundle and its replaceable parent paths with appropriate ownership, modes and ACLs. Apple recommends `/Applications` for a daemon needed at boot. Verify the effective installation permissions independently. [Apple migration guide](https://developer.apple.com/documentation/servicemanagement/updating-helper-executables-from-earlier-versions-of-macos), [Apple's signed-bundle sample](https://developer.apple.com/documentation/servicemanagement/updating-your-app-package-installer-to-use-the-new-service-management-api), SDK `SMAppService.h`.
- Require the expected `team-identifier`, `signing-identifier` and `validation-category` in the daemon's `SpawnConstraint`. Apple documents category `6` for Developer ID. Pin the helper's actual signing identifier, which can differ from both the app bundle identifier and the service label. A signing identifier and team support normal updates with the same identity. A `cdhash` policy limits what may spawn to specific code hashes and needs a plan for updates and supported architectures. [Apple constraint definition guide](https://developer.apple.com/documentation/security/defining-launch-environment-and-library-constraints), [Apple SigningIdentifier reference](https://developer.apple.com/documentation/lightweightcoderequirements/signingidentifier).
- Use embedded launch constraints when the binary also needs restrictions on how it can be invoked. A self constraint describes the binary itself. A parent constraint describes the direct launcher. A responsible constraint describes the process macOS attributes the launch to. For a launchd-managed daemon, the app that requested registration is distinct from the direct parent that spawns it. Embedded library constraints apply to dynamic libraries loaded by the process. Export these as `.coderequirement` plists for Xcode signing settings or consult `codesign(1)` for `--launch-constraint-self`, `--launch-constraint-parent`, `--launch-constraint-responsible` and `--library-constraint`. [Apple constraint application guide](https://developer.apple.com/documentation/security/applying-launch-environment-and-library-constraints), [Apple WWDC23 session 10266](https://developer.apple.com/videos/play/wwdc2023/10266/).

### Secure Code Patterns

**Bad ❌** — a bundled job declares a path and has no explicit per-spawn signing policy. This is a plist fragment.

```xml
<key>BundleProgram</key>
<string>Contents/MacOS/ProductHelper</string>
```

**Good ✅** — the signed job pins the intended Developer ID helper. Replace the illustrative team and signing identifiers with the release values. [Apple constraint definition guide](https://developer.apple.com/documentation/security/defining-launch-environment-and-library-constraints).

```xml
<key>BundleProgram</key>
<string>Contents/MacOS/ProductHelper</string>
<key>SpawnConstraint</key>
<dict>
    <key>team-identifier</key>
    <string>&lt;team-id&gt;</string>
    <key>signing-identifier</key>
    <string>com.example.product.helper</string>
    <key>validation-category</key>
    <integer>6</integer>
</dict>
```

### Detection & Monitoring

- In System Settings → General → Login Items (Login Items & Extensions on newer releases), inspect the background item and its Information button. Bundled services are attributed to the containing app automatically. For a legacy plist, `AssociatedBundleIdentifiers` supplies UI attribution and can be a string or array. The executable and associated app must share a signed team, and Launch Services must know the associated app. Attribution leaves executable selection and signing policy to their own controls. [Apple migration guide](https://developer.apple.com/documentation/servicemanagement/updating-helper-executables-from-earlier-versions-of-macos), [Apple Deployment guide](https://support.apple.com/en-gb/guide/deployment/depdca572563/web), local `launchd.plist(5)`.
- `sfltool dumpbtm` reads BTM inventory. Use it to compare attribution and registration with what the app reports, subject to visibility on the audit host. On managed Macs, Service Management rules can approve items by exact bundle ID, bundle ID prefix, team ID, service label or label prefix. Inspect the specific rules granting approval. [Apple Deployment guide](https://support.apple.com/en-gb/guide/deployment/depdca572563/web).
- `launchctl print system/<label>` describes the current job, including origin, execution context, state and last exit status. Inspect this output as a diagnostic snapshot. Its format can change between OS releases. For enforcement failures, Apple documents AMFI `Launch Constraint Violation` messages (`c[5]` for spawn constraints) and `Library Load Constraint Rejection`. Read the enforcement status and correlate by executable and time. An empty log query gives no evidence that a constraint was evaluated. See local `launchctl(1)` and [Apple constraint diagnostics](https://developer.apple.com/documentation/security/applying-launch-environment-and-library-constraints#Diagnose-launch-constraint-failures).

## How to Apply

### Decision Checklist

1. Follow `daemon(plistName:)` through packaging to the installed `Contents/Library/LaunchDaemons` plist and its resolved `BundleProgram`. Confirm the paths, plist `Label` and permissions. Review boot accessibility if the service needs to run before login. [Apple migration guide](https://developer.apple.com/documentation/servicemanagement/updating-helper-executables-from-earlier-versions-of-macos), SDK `SMAppService.h`.
2. Use fresh `.status` reads to drive the UI and offer `openSystemSettingsLoginItems()` for required approval. Show service availability using separate runtime evidence. Apple's SDK directs apps to re-register after plist or executable changes. For an executable change, it recommends unregistering first, then waiting for completion before re-registering. Design the update flow around that lifecycle. [Apple `SMAppService` reference](https://developer.apple.com/documentation/servicemanagement/smappservice), SDK `SMAppService.h`.
3. Check every declared constraint against the exact security facts of the shipped helper. For supported OS versions predating enforcement, document the filesystem, signing and library-validation controls that protect the legacy path. To verify runtime enforcement, review recorded results from a dedicated harmless service fixture that exercised both acceptance of the expected signing identity and rejection on a mismatch. Record the OS build and the launch outcome. [Apple constraint application guide](https://developer.apple.com/documentation/security/applying-launch-environment-and-library-constraints), [Apple WWDC23 session 10266](https://developer.apple.com/videos/play/wwdc2023/10266/).

### Legacy APIs

- **`SMJobBless` (10.6, deprecated in 13.0).** It installs a signed privileged helper using `kSMDomainSystemLaunchd` and `kSMRightBlessPrivilegedHelper`. The app's `SMPrivilegedExecutables` associates a helper label with its code requirement, and the helper's embedded `SMAuthorizedClients` describes clients permitted to manage installation. Review both requirements for the expected signer and identifiers. During migration, inventory the installed helper and job as well as the bundled job. Apple directs new implementations to `SMAppService`. [Apple `SMJobBless` reference](https://developer.apple.com/documentation/servicemanagement/smjobbless%28_%3A_%3A_%3A_%3A%29), SDK `ServiceManagement.h`.
- **`AuthorizationExecuteWithPrivileges` (10.1, deprecated in 10.7).** It executes the supplied path with root privileges given the proper authorization. Apple flags its general-purpose execution capability as a security risk and directs developers to a launchd-managed helper or Service Management. Convert callers that still use it to a fixed packaged service with explicit approval. [Apple `AuthorizationExecuteWithPrivileges` reference](https://developer.apple.com/documentation/security/authorizationexecutewithprivileges), SDK `Authorization.h`.

## Resources

- [Apple migration guide, Updating helper executables from earlier versions of macOS](https://developer.apple.com/documentation/servicemanagement/updating-helper-executables-from-earlier-versions-of-macos) and [Apple app package installer sample](https://developer.apple.com/documentation/servicemanagement/updating-your-app-package-installer-to-use-the-new-service-management-api).
- [Apple, Applying launch environment and library constraints](https://developer.apple.com/documentation/security/applying-launch-environment-and-library-constraints), [Defining launch environment and library constraints](https://developer.apple.com/documentation/security/defining-launch-environment-and-library-constraints) and [WWDC23 session 10266](https://developer.apple.com/videos/play/wwdc2023/10266/).
- [Apple Platform Deployment, Manage login items and background tasks on Mac](https://support.apple.com/en-gb/guide/deployment/depdca572563/web).
- Public macOS SDK `ServiceManagement.framework/Headers/SMAppService.h`, `ServiceManagement.framework/Headers/ServiceManagement.h`, `Security.framework/Headers/Authorization.h`, and the audit host's `launchd.plist(5)`, `launchctl(1)` and `codesign(1)` man pages.

## Verification checks

- [MP-04 · Match an approved service to its bundled executable](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-04)
- [MP-05 · Check the bundle daemon’s spawn constraint](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-05)
