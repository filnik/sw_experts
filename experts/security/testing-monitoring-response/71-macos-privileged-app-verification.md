# Verification playbook for a privileged macOS app

> **Category**: testing-monitoring-response · **Stack**: macOS, C, Swift, shell · **OWASP/CWE**: CWE-250, CWE-287, CWE-347, CWE-532 · **Severity**: High · **Fan Monitor relevance**: Use this playbook to review the path from an ordinary user's request to a root hardware change, then verify the app and disk image users receive.

## Profile

A reviewer can establish source properties from a checkout, signer properties from a built bundle, and release properties from the final distributed bytes and authenticated records. Record which revision, uncommitted changes, OS, SDK, architectures, and artifacts each result covers. Read-only inspection of a changing checkout is a point-in-time result.

## Attack Surface & Techniques

Start with the command that changes hardware or power mode. Trace the caller and the daemon that launchd will actually start. Then follow inputs into the privileged parser, effects into hardware and files, and diagnostics into public or shared destinations. A clean signature, clean history scan, or a watchdog declaration answers only one of those questions.

## Mitigations

**Bad ❌** Treating this signature listing as a release decision accepts a self-described identity.

```sh
codesign --display "$APP"
```

**Good ✅** Evaluate a requirement fixed by release policy for the embedded privileged executable. Run the complete bundle and ticket checks below as well.

```sh
codesign --verify --strict --all-architectures -R "=$HELPER_REQ" "$HELPER"
```

## How to Apply

### How to run

1. Start in the repository root. Read its build instructions, protocol, installer, release policy and test boundaries. The source commands below use the Fan Monitor layout. For another project, first map the equivalent files, dispatch functions and expected callers. Use UTF-8 capable ripgrep, Git, Bash and Apple's command line tools. The history check uses Gitleaks 8; the attestation check uses the GitHub CLI.
2. Run the **Source** rows first. Read the functions, branches, tests and packaging files found by the searches. A matching line locates evidence. Record the actual criterion and file/line in the result. A search with no hits requires checking for an equivalent implementation. A missing required control is a failure; unavailable evidence is blocked. Use N/A only when the feature or channel is absent by design.
3. Run **Built** checks on a supplied copy of the signed app, including its embedded helper. Run **Release** checks on the final DMG, the app known to come from those bytes, and the published release record. Document the artifact mapping and hash. An unrelated local app is suitable for trying command syntax only. Gatekeeper, stapler validation and remote attestations can depend on network availability and the assessing Mac.
4. Use read-only inspection. No sudo, writes to SMC, pmset or launchctl, changes to installed daemons, connections to their sockets, hardware tests, process signals, installs, credential prompts, or uploads. Do not execute a project hook, installer, update, build or release script during a source-only audit. Use mock evidence for lifecycle transitions. Run each line in Bash from the chosen root and retain its status; for pipelines set `pipefail`. Verify binaries and configurations of external scanners before using them. Avoid saving raw scan matches, identities or diagnostic data.

### Inputs

| Input | Value to supply |
|---|---|
| `DAEMON_PLIST` | Bundled job's **source** plist. For Fan Monitor use `app/LaunchDaemons/dev.neednerd.fancurve.plist`. Both this file and the legacy standalone plist may exist. |
| `APP`, `APP_MAIN`, `HELPER`, `DMG` | Absolute paths to the release app, its actual Mach-O executable, the embedded daemon executable, and the exact distributed disk image. |
| `APP_REQ`, `HELPER_REQ` | Raw external requirement strings constructed from independently reviewed publisher policy. Use topic 64's example. Pin the Developer ID chain and team and supply the distinct app or helper signing identifier. Set `DMG_REQ` to the independently pinned Developer ID Application chain and team for the disk-image signer. Add a disk-image identifier if release policy specifies one. The commands add the literal-expression prefix. |
| `OWNER_REPO`, `WORKFLOW` | Expected GitHub owner/repository and trusted signer workflow (owner/repository/.github/workflows/file.yml). Set `SOURCE_REF` and `SOURCE_COMMIT` from the independently approved tag ref and full commit ID. For a local-signing pipeline use the signed-manifest alternative in MP-22. |

### Source review

<a id="mp-01"></a>

#### MP-01 · Reconcile the authority model

**High** · **Source** · [Topic 61](../macos-native-security/61-privileged-desktop-threat-model.md)

A documented principal should describe the code path that actually changes machine state.

```bash
rg -n 'getpeereid|admin.group|mbr_check_membership|client_request|client_response' PROTOCOL.md fancurve.c
```

Compare the socket contract with every route into the mutating dispatcher. Pass if the stated callers, exceptions for read operations and identity checks agree. Fail on any contradictory grant or missing required exchange.

<a id="mp-02"></a>

#### MP-02 · Verify the peer that may change state

**Critical** · **Source** · [Topic 62](../macos-native-security/62-privileged-helper-client-authentication.md)

A valid signature alone can identify an unrelated local app.

```bash
rg -n 'PEER_APP|PEER_CLOSED|peer_signed|peer_req|client_run|job_answer' fancurve.c
```

Trace every caller of client_run. Pass if a deliberate root policy or a successful trusted-code decision gates each path, including cache hits, and the shipping requirement pins identifier, signing chain and team. Optional local trust overrides must be root-controlled. Fail on an unconditional, PID-only, null-requirement or certificate-list grant.

<a id="mp-03"></a>

#### MP-03 · Bind the authorization to this request

**High** · **Source** · [Topic 62](../macos-native-security/62-privileged-helper-client-authentication.md)

A process image can change during an AF_UNIX exchange.

```bash
rg -n 'peer_token|response_ok|arc4random_buf|peer_cached|audit_token_to_pidversion|memcmp\(&tok' fancurve.c
```

Read the request, reply and cache branches together. Pass if the non-root socket path requires a fresh per-request challenge, exact response, equal full tokens around the exchange and signature validation or a bounded positive entry for that incarnation. Fail if a stale decision, changed token or invalid reply can authorize the request. This establishes only the implemented continuity policy. For XPC, read the listener creation and accepted-connection handlers. Locate xpc_connection_set_peer_code_signing_requirement or the Foundation requirement setter, verify configuration before activation/resume, then follow mismatch, setup error and cancellation to a denied operation. Fail if that path exports privileged behavior without enforcement.

<a id="mp-04"></a>

#### MP-04 · Match an approved service to its bundled executable

**High** · **Source** · [Topic 63](../macos-native-security/63-launchd-service-management.md)

Approval and execution refer to different parts of the bundle.

```bash
plutil -lint "$DAEMON_PLIST"
plutil -extract BundleProgram raw -o - "$DAEMON_PLIST"
rg -n 'plistName|SMAppService.daemon|requiresApproval|LaunchDaemons|install -m 755' app/Sources/FanMonitor/FanService.swift app/scripts/release.sh
```

Pass if the registration filename matches the packaged plist, BundleProgram resolves within the bundle to the installed helper, arguments are fixed and an approval-pending state cannot be displayed as enabled. Fail if any of these disagree.

<a id="mp-05"></a>

#### MP-05 · Check the bundle daemon’s spawn constraint

**High** · **Source** · [Topic 63](../macos-native-security/63-launchd-service-management.md)

A root job needs launch-time enforcement of the expected executable identity.

```bash
plutil -extract SpawnConstraint xml1 -o - "$DAEMON_PLIST"
```

On a bundle deployment targeting macOS 14+, pass if launchd's constraint requires the expected team, helper signing identifier and Developer ID validation category for the production job. Fail if missing or if another identity can satisfy it. For older deployments document the protected installation alternative and its owner/ancestor permissions. This checks source policy only.

<a id="mp-06"></a>

#### MP-06 · Pin the release identity independently

**High** · **Source** · [Topic 64](../macos-native-security/64-code-signing-and-notarization.md)

Deriving the expected team from the signer or the ambient environment can approve the wrong publisher.

```bash
rg -n 'TEAM_ID|SIGN_IDENTITY|signed_team|--options runtime|--timestamp' app/scripts/release.sh
```

Pass if shipping builds use the authorized team from reviewed policy, a Developer ID Application identity, timestamp and hardened runtime. A caller-selectable identity may only select within that fixed team. Fail if an environment override can change both signer selection and the expected team.

<a id="mp-07"></a>

#### MP-07 · Review the privileged filesystem and socket

**High** · **Source** · [Topic 65](../macos-native-security/65-root-daemon-hygiene.md)

Root writes inherit the trust of every containing directory.

```bash
rg -n 'RUN_DIR|DB_DIR|SETTINGS_DIR|O_NOFOLLOW|O_EXCL|umask\(|bind\(|rename\(|install -d' fancurve.c install.sh
```

Trace the lock, socket, log, settings, rings and replacement files back to their directory and installation policy, including rotation. Pass if ordinary users cannot replace path components, final links cannot redirect writes, new temp files are exclusive, replacement is atomic where required, and the socket has its intended exposure at creation. Fail on a confirmed writable ancestor, unsafe file creation or a post-bind tightening window. Record unproven installed ACLs separately.

<a id="mp-08"></a>

#### MP-08 · Bound helpers and local clients

**High** · **Source** · [Topic 65](../macos-native-security/65-root-daemon-hygiene.md)

A blocked client or child can starve the thermal loop.

```bash
rg -n 'posix_spawn|envp|NCLIENTS|O_NONBLOCK|deadline|peer_worker|on_signal|SIGPIPE|mono\(' fancurve.c
```

Trace the spawned executable, arguments and environment, client pool, timeouts and signal handler. Pass when only fixed programs and allowlisted arguments run, there is a bounded outstanding workload, socket I/O is nonblocking, child waits are bounded and the stop handler only posts a flag or wake-up. Fail on an unbounded wait/work queue on the control loop or caller-chosen program.

<a id="mp-09"></a>

#### MP-09 · Check the process before signaling it

**High** · **Source** · [Topic 65](../macos-native-security/65-root-daemon-hygiene.md)

A sampled PID may now belong to another process.

```bash
rg -n 'canQuit|isStillAt|isStillThere|proc_pidinfo|SIGKILL|kill\(' app/Sources/FanMonitor/{GuardController,ProcessQuit}.swift
```

Trace every user-level termination path. Pass when it rejects other users, reserved/self PIDs and stale identities, and rechecks UID plus start identity immediately before signaling. Follow error recovery too, including a compensating resume. Fail if an identity mismatch still leads to a signal to that PID, if the target is selected by PID alone, or if the action is delegated to the root daemon. Record the residual non-atomic lookup-to-signal interval.

<a id="mp-10"></a>

#### MP-10 · Reject incomplete or out-of-range commands

**High** · **Source** · [Topic 66](../macos-native-security/66-privileged-c-parsers.md)

Parser rejection must precede side effects.

```bash
rg -n 'request_scan|parse_command|parse_uint|command_refusal|test_commands' fancurve.c
```

Trace the declared frame size, terminator and count, numeric grammar, range/overflow handling, and dispatch ordering. Pass if truncated, oversized, extra-command and out-of-range inputs are rejected before a state change, with source tests for each class. Fail on silent overflow, truncation-and-dispatch or unvalidated effects.

<a id="mp-11"></a>

#### MP-11 · Keep parser regression tests isolated

**Medium** · **Source** · [Topic 66](../macos-native-security/66-privileged-c-parsers.md)

A corpus test for privileged input should run as an ordinary user against inert sinks.

```bash
rg -n 'sanitize|corpus|replay|sim/|fuzz/|harness|#define' check.sh fuzz/run.sh fuzz/harness.c
```

Pass if a checked-in, bounded corpus replay runs the production parser under ASan/UBSan, maps hardware and process effects to fakes and propagates failures through the project's test entry point. Fail if replay can reach a live privileged sink or a detected sanitizer error can still pass. This checks wiring, not execution.

<a id="mp-12"></a>

#### MP-12 · Trace hand-back and fallback

**High** · **Source** · [Topic 67](../macos-native-security/67-fail-safe-hardware-control.md)

Cleanup hooks cannot execute after abrupt process death.

```bash
rg -n 'KeepAlive|SuccessfulExit|ExitTimeOut|stop10|restart|sensors|hand.back|SIGTERM|[Ww]atchdog' app/LaunchDaemons sim/run.sh sim/sim.c fancurve.c
```

Read transition code and simulator assertions for stop, sleep/wake, invalid sensors and restart with stale manual state. Pass if every modeled case asserts automatic ownership or a bounded conservative fallback and abnormal exit has an independent recovery route. Fail if recovery relies solely on the dead process or a covered transition permits an unowned unsafe state. A simulator and a restart policy cannot establish a hardware response deadline.

<a id="mp-13"></a>

#### MP-13 · Trace diagnostic consent and exported fields

**High** · **Source** · [Topic 69](../macos-native-security/69-local-data-privacy.md)

Opening a prefilled issue URL discloses its query before the user submits it.

```bash
rg -n 'preview|case \.github|open\(link.url\)|func text|func title|func scrub|crashLines|statusText|selectedCrash' app/Sources/FanMonitor/{DiagnosticReport,ReportDialog,CrashOffers}.swift
```

Trace the title, full and short bodies, crash fields, clipboard fallback and cancel path to their common preview. Pass if export follows an explicit action, every exported user-derived field is previewed and scrubbed, and only approved fields enter reports. Fail if a raw crash, arbitrary log field or unreviewed user-derived value can reach the URL. Inspect source and synthetic tests only.

<a id="mp-14"></a>

#### MP-14 · Minimize local process logs

**Medium** · **Source** · [Topic 69](../macos-native-security/69-local-data-privacy.md)

Even a user-private log can retain command-line credentials.

```bash
rg -n 'func killed|command.joined|O_CREAT|fchmod|guard.log' app/Sources/FanMonitor/GuardController.swift
```

Pass if sensitive logs restrict readers on new and pre-existing files and records omit raw argument vectors. Fail if whole argv is retained or a sensitive log is readable beyond its declared audience. Record mode and content separately.

<a id="mp-15"></a>

#### MP-15 · Review release automation and update inputs

**High** · **Source** · [Topic 68](../macos-native-security/68-macos-distribution-and-updates.md)

External code and mutable references can alter the shipped bytes.

```bash
git ls-files --cached --others --exclude-standard -- '.github/workflows/*' '*Package.swift' '*Package.resolved' '*[Cc]ask*' '*appcast*'
rg -n 'package\(|dependencies:|Sparkle|appcast|notari|GitHub Releases' app/Package.swift README.md app/scripts/release.sh
```

Inspect every discovered release path. Pass if privileged Actions jobs cannot run untrusted PR code and actions use full SHAs, external SwiftPM dependencies have committed resolution, and shipped cask/updater inputs pin the digest or verify a signed update under downgrade policy. Mark individual mechanisms N/A with inventory evidence when absent; if all are absent, this check is N/A. A missing required safeguard on an active path fails.

<a id="mp-16"></a>

#### MP-16 · Inspect the staged-content guard

**High** · **Source** · [Topic 70](../secrets-supply-chain/70-public-repository-leak-prevention.md)

A clean working copy can differ from the bytes about to become public.

```bash
git ls-files --cached --others --exclude-standard -- '.githooks/*' '*pre-commit*' '*check.sh' '.github/workflows/*'
git config --get core.hooksPath
git diff --cached --quiet --no-ext-diff
gitleaks git --staged --redact=100 --exit-code 23 --no-banner --log-level error . 2>&1 | awk 'END {exit (NR > 0)}'
printf 'scanner=%s diagnostics=%s\n' "${PIPESTATUS[@]}"
```

Read the two scanner statuses as in MP-17. Exit 0 from git diff --cached --quiet means the index has no changes to scan, and cannot validate the hook. Follow the configured gate to its consumers. Pass if it checks index blobs and staged filenames (including additions/renames) for signing material and local-only identity patterns, produces no secret values, and propagates errors. A documented equivalent enforced pre-publication gate can pass. Privately triage any actual staged matches before calling the gate clean. Fail when the active gate scans only working files, or performs no sensitive-data check. An unset hooksPath uses Git's default hooks directory; inspect any configured equivalent.

<a id="mp-17"></a>

#### MP-17 · Check public history without printing credentials

**High** · **Source** · [Topic 70](../secrets-supply-chain/70-public-repository-leak-prevention.md)

A clean latest tree does not cover reachable older commits.

```bash
gitleaks git --log-opts="--all --full-history -m --no-ext-diff --no-textconv --no-show-signature" --redact=100 --exit-code 23 --no-banner --log-level error . 2>&1 | awk 'END {exit (NR > 0)}'
printf 'scanner=%s diagnostics=%s\n' "${PIPESTATUS[@]}"
git rev-parse --is-shallow-repository
```

Review scanner exclusions, reachable refs and completeness. Read the two printed statuses before any other command. Pass if a complete local clone reports 0 and 0, with no unexplained exclusions. Diagnostic status 1 or a scanner exit other than 0 or 23 is blocked. Scanner exit 23 means findings to triage privately; fail confirmed exposures and record only the category and location. A shallow clone or a tool error is blocked. This does not cover unadvertised refs, public forks, release assets or personal strings outside the rules.

<a id="mp-18"></a>

#### MP-18 · Check commit email privacy

**Medium** · **Source** · [Topic 70](../secrets-supply-chain/70-public-repository-leak-prevention.md)

Commit objects carry author and committer addresses even after files change.

```bash
git --no-pager log --all --no-show-signature --no-color --no-notes --format='%ae%n%ce' | awk 'NF && tolower($0) !~ /@users[.]noreply[.]github[.]com$/ && tolower($0) !~ /^noreply[@]github[.]com$/ {n++} END {if (NR==0) exit 2; print n+0}'
```

Check the aggregate against the project's publication policy. Under a GitHub noreply-only policy pass at zero or with documented approved public service identities. Fail on a confirmed unapproved address. Treat an empty history or a pipeline error as blocked. Keep raw identities out of reports. An unexplained nonzero count needs owner review.

<a id="mp-23"></a>

#### MP-23 · Trace the approved app through the handshake

**High** · **Source** · [Topic 62](../macos-native-security/62-privileged-helper-client-authentication.md)

An enforcing daemon and an incompatible app can deny legitimate control.

```bash
rg -n 'func command|func exchange|challenge|response|return text|client_request|client_response' app/Sources/FanMonitor/DaemonClient.swift fancurve.c
```

Trace the production client from a mutating call to its final result. Pass if it handles the specified intermediate challenge on its own connection, under a fixed deadline, and accepts only the final success. Fail if it treats the challenge as the final result or requires broader daemon authorization to work. N/A for a transport with no application-layer round trip.

<a id="mp-24"></a>

#### MP-24 · Trace signing and notarization credentials

**High** · **Source** · [Topic 64](../macos-native-security/64-code-signing-and-notarization.md)

A release script can disclose a private key or password even if history scans are clean.

```bash
rg -l 'codesign|notarytool|store-credentials|keychain-profile|set -x' app/scripts/release.sh
```

Open the release job definitions privately. Pass the source check if signing uses a restricted key reference, notarytool uses a Keychain profile or secret-store reference, and no secret-expansion, shell tracing or private-key export reaches logs or artifacts. Fail on any path that exposes a credential. Actual access to the keychain, CI environment or backup requires separate redacted owner evidence.

<a id="mp-25"></a>

#### MP-25 · Enforce operating bounds below the command layer

**High** · **Source** · [Topic 67](../macos-native-security/67-fail-safe-hardware-control.md)

An authorized client can request a state incompatible with safe cooling.

```bash
rg -n 'command_refusal|take_step|MAX.*RPM|YIELD_FOR|manual.*100|quiet.*600|test_sensors|test_restart' fancurve.c sim/sim.c
```

Trace manual and quiet settings through the control loop. Pass when percentage, duration and device-specific output are bounded, missing or hot sensors override manual/quiet settings, and retries of a refused hardware transition have backoff or a deadline. Verify those branches have fake-device assertions. Fail if a valid user command can defeat a mandatory cooling override or retry forever.

<a id="mp-26"></a>

#### MP-26 · Inventory trust boundaries and recovery ownership

**High** · **Source** · [Topic 61](../macos-native-security/61-privileged-desktop-threat-model.md)

A daemon can protect its command socket while still exposing private history or leaving hardware in an unsafe state.

```bash
rg -n 'root|admin|physical|thermal|history|privacy|safety|\.ring|crash|lock' CLAUDE.md README.md PROTOCOL.md
```

Build a short table with UI/CLI, daemon, SMC/power, on-disk state and outbound diagnostics. For each, record the writer/reader or recovery owner and evidence. Consider an unprivileged user, same-user code, another admin before/after elevation and physical access with the Mac locked/unlocked. Pass if the review can account for each boundary and explicitly records its assumptions, including the scope of physical or root compromise. Fail a documented security guarantee contradicted by that inventory; mark a missing deployment assumption blocked.

<a id="mp-27"></a>

#### MP-27 · Verify the production compiler policy

**Medium** · **Source** · [Topic 66](../macos-native-security/66-privileged-c-parsers.md)

A sanitizer-only test target does not establish hardening of the shipped privileged executable.

```bash
rg -n '(^|[[:space:]])(cc|clang)|stack-protector|FORTIFY_SOURCE|format-security|trivial-auto-var-init|bounds-safety' app/scripts/release.sh install.sh fuzz/run.sh
```

Trace the shipping translation unit through the actual build command. Verify a stack protector, fortified libc calls with optimization, and format-security diagnostics by explicit flags or verified defaults for that exact compiler. Record optional zero-init and bounds-safety support separately. Fail a confirmed policy violation. If implicit toolchain flags are the only evidence and their effect on that build is unknown, record blocked. Never infer a release flag from the fuzz target.

<a id="mp-28"></a>

#### MP-28 · Establish cooling ownership during a restart gap

**High** · **Source** · [Topic 67](../macos-native-security/67-fail-safe-hardware-control.md)

A new process can recover a controller only after it has started. The previous process cannot handle its own sudden death or hang.

```bash
rg -n 'KeepAlive|ExitTimeOut|ThrottleInterval|stuck_at_start|stop10|[Ww]atchdog|[Ff]irmware' app/LaunchDaemons PROTOCOL.md sim/run.sh sim/sim.c fancurve.c
```

Inspect existing model-specific firmware evidence or an independent watchdog design and its timing records, without exercising hardware. Pass if independent recovery is documented for each supported manual-control model within its approved deadline, including hangs. Fail a measured unsafe interval or an explicit guarantee supported solely by in-process cleanup. Mark missing model/deadline evidence blocked. Record graceful-stop evidence separately in MP-12.

### Signed bundle

<a id="mp-19"></a>

#### MP-19 · Verify sealed code and the independent release identities

**High** · **Built** · [Topic 64](../macos-native-security/64-code-signing-and-notarization.md)

A valid outer signature does not establish which publisher signed each embedded executable.

```bash
csreq -r "=$APP_REQ" -t
csreq -r "=$HELPER_REQ" -t
codesign --verify --deep --strict --all-architectures "$APP"
codesign --verify --strict --all-architectures -R "=$APP_REQ" "$APP"
codesign --verify --strict --all-architectures -R "=$HELPER_REQ" "$HELPER"
```

Pass only if both expressions parse and all three verifications return 0 for the supplied release and independently constructed requirements. Fail on signature or requirement rejection. A missing release mapping or unreadable artifact is blocked.

<a id="mp-20"></a>

#### MP-20 · Check hardened runtime and exceptions on every slice

**High** · **Built** · [Topic 64](../macos-native-security/64-code-signing-and-notarization.md)

An entitlement can relax defenses on an otherwise correctly signed component.

```bash
for component in "$APP_MAIN" "$HELPER"; do
  architectures=$(lipo -archs "$component") || exit 2
  for arch in $architectures; do
    codesign --display --arch "$arch" --verbose=4 "$component" || exit 2
    codesign --display --arch "$arch" --xml --entitlements - "$component" || exit 2
  done
done
```

Pass when every architecture of the app and helper lists runtime and a secure timestamp and has only the independently approved entitlements. In particular check get-task-allow, disable-library-validation, allow-dyld-environment-variables and JIT/executable-memory exceptions. Fan Monitor expects no entitlements on either executable. Fail on missing flags or an enabled exception. Treat a display error as blocked, including a missing slice.

### Released artifacts

<a id="mp-21"></a>

#### MP-21 · Check Gatekeeper and the distributed tickets

**High** · **Release** · [Topic 64](../macos-native-security/64-code-signing-and-notarization.md)

A local build cannot show that the downloadable artifacts carry usable tickets.

```bash
codesign --verify --strict -R "=$DMG_REQ" "$DMG"
spctl --status
spctl --assess --type execute --verbose=2 "$APP"
spctl --assess --type open --context context:primary-signature --verbose=2 "$DMG"
xcrun stapler validate "$APP"
xcrun stapler validate "$DMG"
```

Pass when the DMG satisfies the independently pinned Developer ID team, assessments are enabled, both assessments accept the identified release and both stapled tickets validate for this distribution policy. Fail explicit rejection or a missing/invalid ticket. Report disabled assessments or network/trust service errors as blocked. Do not mount or launch the app.

<a id="mp-22"></a>

#### MP-22 · Match the final disk image to authenticated release evidence

**High** · **Release** · [Topic 68](../macos-native-security/68-macos-distribution-and-updates.md)

A checksum printed by the same download endpoint alone does not establish build origin.

```bash
shasum -a 256 "$DMG"
gh attestation verify "$DMG" --repo "$OWNER_REPO" --signer-workflow "$WORKFLOW" --source-ref "$SOURCE_REF" --source-digest "$SOURCE_COMMIT"
```

Compare the exact final digest with the authenticated release record. For Actions-built releases require successful verification for the expected repository and workflow and check the reported source revision/ref against the release. A local-signing project may use an independently authenticated manifest binding digest, version and source revision instead. Fail on digest, signer or revision mismatch or a required missing proof. Block if required external evidence is unavailable.

### Report template

Copy the template into the audit report. Start with **Findings**, using a separate block of at most eight lines for each confirmed failure, highest impact first. Redact source snippets where needed. Under **Evidence**, use one heading per failed ID and a compact table for the other checks. Record tool errors separately from security findings.

```markdown
## Findings

**MP-XX · High · relative/path:line**

One-line scenario explaining the observed impact.

## Evidence

### MP-XX
Criterion, observation and reproduction-free source reference. Include the command or recipe, its exit status and the affected scope.

### Run record
Date, repository and revision, working-tree changes, OS/SDK, scope and artifact identifiers.
Counts and IDs for PASS, FAIL, BLOCKED and N/A.

| ID | Status | Evidence, prerequisite or reason |
|---|---|---|
| MP-XX | PASS | Source path and line or redacted artifact result |

### Open questions
Evidence or owner decisions needed to close a blocked check.
```

## Resources

- The [resource index](../resource-index.md) links the platform references, source citations and coverage for topics 61–70. The [general review method](54-secure-code-review.md) covers the evidence to retain for a code-level finding.
- Apple describes how to verify distinct signing requirements and their relationship to a trusted code identity. [TN3127](https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements)
- GitHub documents how artifact verification binds a digest to a repository and signer workflow. [GitHub CLI attestation verify](https://cli.github.com/manual/gh_attestation_verify)
