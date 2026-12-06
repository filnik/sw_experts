# Fail-safe Hardware Control

> **Category**: macos-native-security · **Stack**: macOS, C, IOKit, Foundation · **OWASP/CWE**: CWE-754, CWE-799 · **Severity**: High · **Fan Monitor relevance**: The root `fancurve` daemon can take control of fans from macOS. Its safety depends on who controls each fan when a request expires, sensors fail, or the daemon stops making progress.

## Profile

Treat custom fan control as a temporary transfer of ownership. Record the owner and evidence for each fan before accepting the transfer. Discover supported model capabilities and ordered, finite per-fan bounds before applying a target. Leave fanless systems passive. The Fan Monitor contract describes per-fan bounds, sensor failure handling and model-dependent ownership. Apple documents `ProcessInfo.thermalState` (macOS 10.10.3+) as a system thermal health signal for reducing app workload. Confirm fan ownership and target application through model-specific evidence. [Fan Monitor contract](https://github.com/filnik/mac-fans/blob/7cdfae303aec4d41bd4beccd4d7041b3fcc2b7e6/PROTOCOL.md#fans-on-other-macs) · [Apple thermalState](https://developer.apple.com/documentation/foundation/processinfo/thermalstate-swift.property)

## Attack Surface & Techniques

- An authorized client can request sustained low cooling or rapid changes. Bound the effect of valid requests by the hardware envelope and the current thermal policy. Make sensor failure and thermal escalation take precedence even when a manual override is active. Fan Monitor documents when maximum cooling takes precedence and paces command-triggered cycles. [Fan Monitor contract](https://github.com/filnik/mac-fans/blob/7cdfae303aec4d41bd4beccd4d7041b3fcc2b7e6/PROTOCOL.md)
- A write that succeeds at the API boundary can still leave ownership or the applied target uncertain. Check fresh mode and target read-back for each fan and treat refused or partial transitions as failures. Mark a failed fallback explicitly. A mode and target read-back proves the observed control state. Actual rotation and cooling require separate evidence. [Fan Monitor contract](https://github.com/filnik/mac-fans/blob/7cdfae303aec4d41bd4beccd4d7041b3fcc2b7e6/PROTOCOL.md#fans-on-other-macs)

## Mitigations

| Transition | Required ownership decision |
|---|---|
| Start or return from sleep | Read current capabilities, ownership and fresh telemetry before taking control. Keep macOS in charge until the takeover is safe. Recheck any remaining override lease against a clock that includes sleep. Fan Monitor's DarkWake handling is project policy. [Fan Monitor profiles](https://github.com/filnik/mac-fans/blob/7cdfae303aec4d41bd4beccd4d7041b3fcc2b7e6/PROTOCOL.md#profiles) |
| Sensor loss or unsafe telemetry | Use the model's validated safe fallback. Prefer stronger cooling while the daemon still owns the hardware, and confirm the applied state. If ownership cannot be transferred and maximum cooling cannot be confirmed, surface a cooling failure. [Fan Monitor contract](https://github.com/filnik/mac-fans/blob/7cdfae303aec4d41bd4beccd4d7041b3fcc2b7e6/PROTOCOL.md) |
| Announced sleep or graceful stop | Serialize hand-back with regular control, relinquish ownership and confirm it before acknowledging sleep or starting slower cleanup. For an incomplete hand-back, use bounded retries and report any fan with unconfirmed control. `IORegisterForSystemPower` provides notifications. `kIOMessageCanSystemSleep` is for idle sleep, and forced sleep can only be delayed. [Apple IOKit QA1340](https://developer.apple.com/library/archive/qa/qa1340/_index.html) · [Fan Monitor control behavior](https://github.com/filnik/mac-fans/blob/7cdfae303aec4d41bd4beccd4d7041b3fcc2b7e6/README.md#how-it-works) |
| Crash, hang or restart gap | Establish who controls cooling during the whole gap. Require evidence of firmware recovery or an independent watchdog with an expiry and authority to restore a verified safe state. Tie the watchdog heartbeat to completed control cycles. In-process cleanup and launchd relaunch leave the gap uncovered by themselves. Reconcile observed hardware state before the replacement daemon resumes control. [Apple launchd job lifecycle](https://developer.apple.com/library/archive/documentation/MacOSX/Conceptual/BPSystemStartup/Chapters/CreatingLaunchdJobs.html) |

**Bad ❌** Accept an override on every call.

```c
#include <stdbool.h>

bool accept_cooling_override(void) {
    return true;
}
```

**Good ✅** Gate the policy decision using validated state. The caller must enforce the selected fallback and confirm ownership.

```c
#include <stdbool.h>

enum cooling_decision { ACCEPT_OVERRIDE, KEEP_SYSTEM_CONTROL, SAFE_FALLBACK };

enum cooling_decision choose_cooling(bool sample_fresh, bool thermal_limit_reached,
                                    bool request_in_bounds, bool independent_recovery_verified) {
    if (!sample_fresh || thermal_limit_reached)
        return SAFE_FALLBACK;
    if (!request_in_bounds || !independent_recovery_verified)
        return KEEP_SYSTEM_CONTROL;
    return ACCEPT_OVERRIDE;
}
```

## How to Apply

1. Trace every control path through the same bounds and safety policy. Coalesce ordinary requests and cap the cadence of state changes. Use bounded retry and backoff when macOS refuses or reclaims control. Keep thermal escalation independent of ordinary command limits and takeover backoff. [Fan Monitor contract](https://github.com/filnik/mac-fans/blob/7cdfae303aec4d41bd4beccd4d7041b3fcc2b7e6/PROTOCOL.md) · [Topic 38](../api-auth-security/38-rate-limiting-and-dos.md)
2. Audit startup, sleep, wake, stop and the restart gap. Record the expected owner, observed mode, target, fallback and time budget for each transition. Treat an unreadable owner as unknown. Compare the shutdown allowance with the worst-case in-flight cycle, hand-back and slower cleanup. [Apple IOKit QA1340](https://developer.apple.com/library/archive/qa/qa1340/_index.html) · [Apple launchd job lifecycle](https://developer.apple.com/library/archive/documentation/MacOSX/Conceptual/BPSystemStartup/Chapters/CreatingLaunchdJobs.html)
3. Use fake hardware and clocks to validate state transitions, refusal, sensor loss and deadlines. Fan Monitor's published simulator substitutes the SMC, clock and power operations. Its published README reports physical testing on a single Mac model. Actual fan response, ownership after abrupt death, and sleep or DarkWake behavior across models and firmware remain **unverified** by simulator evidence. A bounded independent failover for Fan Monitor is also **unverified**. [Published simulator](https://github.com/filnik/mac-fans/blob/7cdfae303aec4d41bd4beccd4d7041b3fcc2b7e6/sim/run.sh) · [Fan Monitor compatibility](https://github.com/filnik/mac-fans/blob/7cdfae303aec4d41bd4beccd4d7041b3fcc2b7e6/README.md#compatibility)

## Resources

- Apple Foundation [thermalState](https://developer.apple.com/documentation/foundation/processinfo/thermalstate-swift.property) and [thermalStateDidChangeNotification](https://developer.apple.com/documentation/foundation/processinfo/thermalstatedidchangenotification). Read the property before subscribing.
- Apple IOKit [QA1340](https://developer.apple.com/library/archive/qa/qa1340/_index.html) covers user-space power events. Apple's [launchd job guide](https://developer.apple.com/library/archive/documentation/MacOSX/Conceptual/BPSystemStartup/Chapters/CreatingLaunchdJobs.html) covers restart policy.
- Fan Monitor [contract](https://github.com/filnik/mac-fans/blob/7cdfae303aec4d41bd4beccd4d7041b3fcc2b7e6/PROTOCOL.md), [simulator runner](https://github.com/filnik/mac-fans/blob/7cdfae303aec4d41bd4beccd4d7041b3fcc2b7e6/sim/run.sh) and [fake backend](https://github.com/filnik/mac-fans/blob/7cdfae303aec4d41bd4beccd4d7041b3fcc2b7e6/sim/sim.c).
- MITRE [CWE-754](https://cwe.mitre.org/data/definitions/754.html) and [CWE-799](https://cwe.mitre.org/data/definitions/799.html).

## Verification checks

- [MP-12 · Trace hand-back and fallback](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-12)
- [MP-25 · Enforce operating bounds below the command layer](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-25)
- [MP-28 · Establish cooling ownership during a restart gap](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-28)
