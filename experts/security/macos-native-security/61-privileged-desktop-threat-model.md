# Threat Model for macOS Privileged Desktop Software

> **Category**: macos-native-security · **Stack**: macOS, C, Swift · **OWASP/CWE**: CWE-862 (Missing Authorization) · **Severity**: Critical · **Fan Monitor relevance**: The menu bar app and `fans` CLI have distinct privileges and paths to the hardware. The root `fancurve` daemon controls cooling and power mode, publishes local state, and supplies data the app may include in a report.

## Profile

Start with each operation that can change machine state or disclose data. Record whose code runs, which inputs can influence it, who may request it, and which component enforces that policy. Keep the menu bar app at user privilege and give the daemon a narrow set of machine operations. [Apple, Elevating Privileges Safely](https://developer.apple.com/library/archive/documentation/Security/Conceptual/SecureCodingGuide/Articles/AccessControl.html).

The assets are **root execution and daemon integrity**, **cooling and power-mode integrity**, **availability of cooling independently of the UI**, and **privacy of process, device and diagnostic data**. Rank actual consequences. A lost status refresh affects the UI. A missed cooling decision at high thermal pressure can affect system performance or availability. Apple exposes thermal pressure through `ProcessInfo.thermalState` and describes performance impact at `.critical`. [Apple, ProcessInfo.ThermalState](https://developer.apple.com/documentation/foundation/processinfo/thermalstate-swift.enum).

## Attack Surface & Techniques

### Fan Monitor trust boundaries

| Boundary and asset | Who can read or influence it | Who authorizes the operation |
|---|---|---|
| User → menu bar app, process monitoring and termination | The app reads available diagnostics and inspects processes with the logged-in user's rights. User actions or the opted-in guard can request signals for eligible same-user processes. | The app's target policy and the OS signal permission check. Keep these paths under the user account. |
| App or local caller → root daemon, hardware commands and process snapshots | The socket exposes a deliberately local read path. Local processes can reach the listener, including processes that cannot mutate state. | The daemon admits and authorizes callers per operation. The inspected daemon source allows connected root or approved Fan Monitor code for changes and exposes `procs` to local callers. Its protocol documentation still describes an admin-group rule in that source snapshot. |
| Bundled service registration → launchd, root code | On macOS 13 and later, the user app requests registration via `SMAppService.daemon(plistName:)`. The bundle, launch configuration and service executable influence which code runs. | macOS requires administrator approval before starting the LaunchDaemon. Review who can change the executable and its parent paths after approval. [Apple, SMAppService.register()](https://developer.apple.com/documentation/servicemanagement/smappservice/register%28%29?changes=_4). |
| Daemon or elevated `fans` CLI → SMC and power settings | The daemon can write fans and change power mode. The CLI has its own direct SMC path for fan writes when run with effective UID 0. Both can influence fan state. | The daemon enforces safety bounds for the operations it mediates. For direct CLI operation, OS elevation grants the CLI authority and the CLI enforces its own bounds. |
| Daemon and app → local storage | The daemon owns settings, status and history writes. The protocol declares the history rings readable by all local users. The app can persist a user-level guard log that includes command text. | File mode, ownership and directory permissions control readership and writes. Treat persisted settings as inputs to a privileged operation and inventory readers separately for status, rings and logs. |
| App → browser → GitHub or local export, diagnostic and crash data | The app gathers local data for a preview. The user can copy, save or open a prefilled issue. Opening the issue URL transfers its payload to the browser and can send it to GitHub before issue submission. | The app constrains and scrubs what enters the payload. The user authorizes the handoff and separately chooses whether to publish the issue. [GitHub, Creating an issue from a URL query](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-an-issue#creating-an-issue-from-a-url-query). |

Project evidence is in Fan Monitor's `CLAUDE.md`, `README.md`, `PROTOCOL.md`, `fancurve.c`, `fans.c`, and the corresponding app source files. Resolve command-policy disagreements against code from the release being reviewed.

### Local and physical actors

- **Unprivileged local process or another standard user.** Assume it can attempt whatever the local listener exposes and can read data accessible to its account. Review public status and process data, command authorization and whether client work can starve the cooling loop.
- **Malicious code running as the same user.** Assume it can exercise that account's grants and influence user-writable inputs. A UID match establishes a Unix identity. If the operation is reserved for an approved app or requires a human decision, enforce that policy from independent evidence. Inspect any user-writable inputs the approved app could relay to the daemon.
- **Another administrator.** Record what ordinary code in that account can do, what the helper explicitly grants administrators, and what the person can do after successful OS elevation. Once an attacker has root, guarantees that depend on the integrity of app-managed system files or the daemon's execution are outside the app's threat model. [Apple, Mac users and groups](https://support.apple.com/en-gb/guide/mac-help/mchl3e281fc9/26/mac/26), [Apple, the root user](https://support.apple.com/en-us/102367).
- **Physical access.** Record whether the Mac is powered off with the data volume protected by FileVault, running at a locked screen, or open in a usable session. FileVault addresses at-rest exposure. An already-running system still needs its session and service controls. Physical control can also interrupt machine operation independently of the app. [Apple Platform Security, FileVault](https://support.apple.com/guide/security/volume-encryption-with-filevault-sec4c6dc1b6e/1/web/1).
- **Denial of cooling.** Model loss of the control loop and unsafe hardware state even when IPC remains available. A valid command, corrupt settings or loss of the driver can all matter. Record the expected cooling owner and what counts as degraded hardware control. Document chip and state assumptions before claiming any safety guarantee. [Apple, ProcessInfo.ThermalState](https://developer.apple.com/documentation/foundation/processinfo/thermalstate-swift.enum), [67. Fail-safe hardware control](67-fail-safe-hardware-control.md).

### Real-world example

The Stats maintainer published **GHSA-qwhf-px96-7f6v / CVE-2025-21606** on January 17, 2025. It describes a privileged helper that accepted unauthorized clients, exposing fan-mode and speed changes and a path to root execution. The advisory lists releases through `2.11.20` as affected and `2.11.21` as patched. Model a small hardware interface as a root execution boundary as well as a hardware safety boundary. [Stats project advisory](https://github.com/exelban/stats/security/advisories/GHSA-qwhf-px96-7f6v).

## Mitigations

- [ ] Grant read, write, install and export authority independently. Review exactly which data fields any local user may read and what evidence admits each privileged caller.
- [ ] Keep privileged control in the daemon and preserve its safety bounds for authorized operations. Give alternate hardware writers, including an elevated CLI, their own documented authority and bounds.
- [ ] Resolve the authority of each input where it enters the trust boundary. Include bundle contents, settings and app settings or automation inputs that an approved client could forward.
- [ ] Keep the control loop independent of slow clients, reporting and UI lifetime. Define who owns cooling if an input or component becomes unavailable. [67. Fail-safe hardware control](67-fail-safe-hardware-control.md).
- [ ] Review who can read persisted data before considering export. Use a user-approved preview for outbound diagnostics and minimize the payload that reaches the destination. [69. Local data privacy](69-local-data-privacy.md).

### Secure code pattern

This example expresses the policy for a hypothetical daemon with intentionally public, minimized status. The daemon supplies the principal after verifying the relevant evidence. Device limits apply after authorization.

```c
#include <stdbool.h>

enum Principal { LOCAL_PROCESS, APPROVED_APP, ROOT_OPERATOR };
enum Action { READ_PUBLIC_STATUS, SET_FAN_POLICY };

/* Bad ❌. Group membership alone grants a write reserved for root and the approved app. */
bool can_change_bad(bool in_admin_group) {
    return in_admin_group;
}

/* Good ✅. The daemon makes an explicit decision for each action. */
bool allows(enum Principal principal, enum Action action) {
    switch (action) {
    case READ_PUBLIC_STATUS:
        return true;
    case SET_FAN_POLICY:
        return principal == APPROVED_APP || principal == ROOT_OPERATOR;
    }
    return false;
}
```

## How to Apply

1. Inventory mutating entry points, including the bundled service, any standalone installer, the CLI and app-level controls. For each, follow the path to the side effect and name the code or OS policy that grants it.
2. Inventory data emitted by both processes. For each path or outbound destination, record fields, writer, readers, persistence and who approves disclosure. Include status, history, crash summaries, maintenance logs and clipboard exports.
3. Walk the actor list against the inventory. Write down what the app assumes about the other administrator, disk and session state, and the trusted OS. Assign an owner to every safety-sensitive state and record residual risks with their impact.
4. Take client identity and protocol questions to [62. Privileged helper client authentication](62-privileged-helper-client-authentication.md), installation to [63. launchd and Service Management](63-launchd-service-management.md), and device recovery to [67. Fail-safe hardware control](67-fail-safe-hardware-control.md). Use [01. Threat modeling](../foundations/01-threat-modeling.md) for the general method.

## Resources

- Apple on privilege separation and narrowly scoped privileged work. [Code Security](https://developer.apple.com/library/archive/documentation/Security/Conceptual/Security_Overview/SecuritySvcs/SecuritySvcs.html), [Elevating Privileges Safely](https://developer.apple.com/library/archive/documentation/Security/Conceptual/SecureCodingGuide/Articles/AccessControl.html).
- Apple on disk encryption and system thermal state. [Volume encryption with FileVault](https://support.apple.com/guide/security/volume-encryption-with-filevault-sec4c6dc1b6e/1/web/1), [`ProcessInfo.ThermalState`](https://developer.apple.com/documentation/foundation/processinfo/thermalstate-swift.enum).
- MITRE on operation-level authorization and the Stats maintainer's account of a privileged helper failure. [CWE-862](https://cwe.mitre.org/data/definitions/862.html), [GHSA-qwhf-px96-7f6v](https://github.com/exelban/stats/security/advisories/GHSA-qwhf-px96-7f6v).

## Verification checks

- [MP-01 · Reconcile the authority model](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-01)
- [MP-26 · Inventory trust boundaries and recovery ownership](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-26)
