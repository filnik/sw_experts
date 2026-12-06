# Authenticating Clients of a macOS Privileged Helper

> **Category**: macos-native-security · **Stack**: macOS, C, Swift · **OWASP/CWE**: CWE-287 (Improper Authentication), CWE-367 (TOCTOU), CWE-862 (Missing Authorization) · **Severity**: Critical · **Fan Monitor relevance**: The root `fancurve` daemon receives requests from the menu bar app over an AF_UNIX stream. Review the connect-time root exception, the signed-client requirement and the gates on every fan or power mutation in `fancurve.c` and `PROTOCOL.md`.

## Profile

### What It Is

An IPC service needs four answers before it performs a privileged operation. The transport determines which evidence is available and when the system took it. [Apple `getpeereid(3)`](https://github.com/apple-oss-distributions/Libc/blob/main/gen/FreeBSD/getpeereid.3) · [Apple DTS on XPC message checks](https://developer.apple.com/forums/thread/837286)

| Question | Evidence | What it establishes |
|---|---|---|
| Which local account connected? | Kernel-supplied effective UID and GID, plus a trusted membership lookup if the policy uses groups | An account or group policy at the documented credential capture time |
| Which process incarnation is involved? | Kernel audit token carrying a PID and identity version (`pidversion`) | A process identity at the capture point, subject to the transport's attribution rules |
| Is its running code an approved client? | A platform-enforced signing requirement, or dynamic `SecCode` validation from a suitably bound token | The code satisfies the helper's explicit identity policy |
| May it execute this operation? | A server-owned command allowlist, role and state checks, and argument validation | The specific operation is permitted for this caller and these parameters |

### Where It Appears

| API | Credential and capture time |
|---|---|
| macOS AF_UNIX stream `getpeereid` / `getsockopt(SOL_LOCAL, LOCAL_PEERCRED, …)` | `getpeereid` returns effective UID/GID. `LOCAL_PEERCRED` reads the cached `xucred`. For a listener/connector pair the server gets the client's credentials at `connect()` and the client gets the listener's credentials at `listen()`. [Apple `getpeereid(3)`](https://github.com/apple-oss-distributions/Libc/blob/main/gen/FreeBSD/getpeereid.3) · [XNU `uipc_usrreq.c` connect path](https://github.com/apple-oss-distributions/xnu/blob/xnu-12377.121.6/bsd/kern/uipc_usrreq.c#L1429-L1468) |
| macOS `LOCAL_PEERPID` / `LOCAL_PEERTOKEN` | `LOCAL_PEERPID` reads the peer socket's `last_pid`. In the reviewed XNU, `LOCAL_PEERTOKEN` resolves that PID to an existing process at the time of the query and reads its `TASK_AUDIT_TOKEN`. Socket activity may update the last owner. Neither option stamps a stream frame with the identity of its author. [macOS SDK `sys/un.h` counterpart](https://github.com/apple-oss-distributions/xnu/blob/xnu-12377.121.6/bsd/sys/un.h#L86-L95) · [XNU peer option handling](https://github.com/apple-oss-distributions/xnu/blob/xnu-12377.121.6/bsd/kern/uipc_usrreq.c#L841-L941) · [XNU socket owner updates](https://github.com/apple-oss-distributions/xnu/blob/xnu-12377.121.6/bsd/kern/uipc_socket.c#L396-L426) |
| C XPC, macOS 12+ | `xpc_connection_set_peer_code_signing_requirement` checks **incoming messages** against the installed policy. The Mach message brings its own audit token in a kernel trailer. A listener drops mismatched requests and a connection expecting a reply receives `XPC_ERROR_PEER_CODE_SIGNING_REQUIREMENT` on that failure. [Apple XPC API](https://developer.apple.com/documentation/xpc/xpc_connection_set_peer_code_signing_requirement(_:_:)) · [Apple DTS on message binding](https://developer.apple.com/forums/thread/837286) |
| Foundation NSXPC, macOS 13+ | `NSXPCConnection.setCodeSigningRequirement(_:)` applies to incoming messages and invalidates the connection on a mismatch. `NSXPCListener.setConnectionCodeSigningRequirement(_:)` can reject new connections on Mach-service and anonymous listeners before their delegate sees them. The `processIdentifier`, `effectiveUserIdentifier` and `effectiveGroupIdentifier` properties describe the connection peer. [NSXPCConnection](https://developer.apple.com/documentation/foundation/nsxpcconnection) · [Apple server and client examples](https://developer.apple.com/documentation/foundation/nsxpclistener/setconnectioncodesigningrequirement(_:)) |

Follow the message direction when applying an XPC policy. On a client, a reply rejection does not establish that the outgoing request was withheld from the peer. Keep secrets out of requests on the strength of response-side validation alone. [Apple DTS on outgoing messages](https://developer.apple.com/forums/thread/837286)

## Attack Surface & Techniques

- **Account scope is broader than app scope.** An admin membership check grants access to other processes running as an eligible user. A socket's captured credentials can outlive a credential change or descriptor handoff. Document an account-based exception explicitly, and derive its UID from `getpeereid` on the same connection. [Apple `getpeereid(3)`](https://github.com/apple-oss-distributions/Libc/blob/main/gen/FreeBSD/getpeereid.3) · [XNU credential capture](https://github.com/apple-oss-distributions/xnu/blob/xnu-12377.121.6/bsd/kern/uipc_usrreq.c#L1429-L1468)
- **Process lookup has a time boundary.** A PID can be reused after exit, and `exec` can replace the executable while preserving the PID. The reviewed XNU assigns a process identity version at creation and updates it on `exec`. Preserving `pidversion` distinguishes incarnations across a bounded comparison. A single lazy socket token can already describe a different incarnation from the one involved when a request entered the stream. [XNU fork](https://github.com/apple-oss-distributions/xnu/blob/xnu-12377.121.6/bsd/kern/kern_fork.c#L972-L985) · [XNU exec](https://github.com/apple-oss-distributions/xnu/blob/xnu-12377.121.6/bsd/kern/kern_exec.c#L7788-L7801) · [XNU `LOCAL_PEERTOKEN`](https://github.com/apple-oss-distributions/xnu/blob/xnu-12377.121.6/bsd/kern/uipc_usrreq.c#L902-L941)
- **Signing policy can be too broad.** A signing identifier is chosen by the signer. Team-wide acceptance includes every artifact satisfying the team check. Certificate-list equality can accept two empty lists if both values come from ad-hoc code or missing signing information is represented as an empty list. A correctly signed client can still act as a deputy if its own inputs or runtime allow another process to direct its privileged requests. [Apple TN3127](https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements) · [Stats empty-certificate fix](https://github.com/exelban/stats/commit/d31a662624eec1fd59239ecb4142cfbac1a37d72) · [Fitzl and Reguła, client validation](https://theevilbit.github.io/talks_workshops/2021/NullCon2021-Regula-Fitzl-Exploiting-XPC-in-AntiVirus.pdf#page=50)

### Real-World Examples / CVEs

- **Stats, GHSA-qwhf-px96-7f6v / CVE-2025-21606, 2025-01-17.** The helper accepted incoming XPC clients without verification and exposed privileged operations, including one vulnerable to command injection. The advisory lists releases through 2.11.20 as affected and 2.11.21 as patched. The later 2026-10-09 maintainer change rejects an empty certificate list before comparing client certificates. [Stats advisory recommendation](https://github.com/exelban/stats/security/advisories/GHSA-qwhf-px96-7f6v#recommendation) · [CVE record](https://github.com/CVEProject/cvelistV5/blob/main/cves/2025/21xxx/CVE-2025-21606.json) · [Stats maintainer fix](https://github.com/exelban/stats/commit/d31a662624eec1fd59239ecb4142cfbac1a37d72)
- **Native Instruments Native Access, CVE-2026-24070, 2026-02-02.** A signed client permitted unsafe runtime loading, undermining the helper's signing check and exposing privileged file operations. The CNA records versions before 3.24 as affected. [CVE record](https://www.cve.org/CVERecord?id=CVE-2026-24070)

## Mitigations

### Primary Defenses

- [ ] Prefer platform-enforced XPC signing requirements where available. Install the trusted policy before activation or `resume()`. Check a C setter's return value and cancel on failure. Foundation raises an Objective-C exception for malformed input, so validate the fixed requirement in release checks and keep configuration errors from activating an unrestricted listener. Handle connection and proxy errors as failed operations. Apple's client example uses `NSXPCConnectionCodeSigningRequirementFailure` when the client's own requirement rejects a peer reply. [Apple DTS availability guidance](https://developer.apple.com/forums/thread/681053) · [Foundation example and error handling](https://developer.apple.com/documentation/foundation/nsxpcconnection/setcodesigningrequirement(_:))
- [ ] Derive the requirement from a release-signed exemplar, then pin the expected Apple signing anchor, signing class, team and exact code signing identifier. List each permitted GUI or CLI binary separately. Where you also allow ad-hoc test builds, make them a separate explicit policy tied to a known build. Review the accepted client for weakening entitlements and unsafe inputs. [Apple TN3127](https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements) · [Fitzl and Reguła, client validation](https://theevilbit.github.io/talks_workshops/2021/NullCon2021-Regula-Fitzl-Exploiting-XPC-in-AntiVirus.pdf#page=50)
- [ ] Keep privileged verbs behind server-owned authorization and a closed parser. Authenticate first for protected operations, then validate the verb, argument bounds and relevant service state before dispatching. Audit any public read path and its disclosed data independently. See [06 Authorization & Access Control](../foundations/06-authorization-access-control.md).

### Secure Code Patterns

**Bad ❌ — grant privilege from an account or a client-asserted identifier**

```c
bool allow = peer_is_admin || strcmp(request->client_id, APP_SIGNING_ID) == 0;
```

**Good ✅ — set a fixed peer requirement before resuming the NSXPC connection**

```swift
@available(macOS 13.0, *)
func listener(_ listener: NSXPCListener,
              shouldAcceptNewConnection connection: NSXPCConnection) -> Bool {
    connection.setCodeSigningRequirement(clientSigningRequirement)
    connection.exportedInterface = NSXPCInterface(with: HelperProtocol.self)
    connection.exportedObject = AuthorizedHelper()
    connection.resume()
    return true
}
```

`clientSigningRequirement` is server-owned and validated against release fixtures. `AuthorizedHelper` checks authorization and validates inputs before each privileged operation. For C XPC, set `xpc_connection_set_peer_code_signing_requirement` once before activation, treat nonzero as setup failure, and avoid handling messages on that connection. [Apple listener example](https://developer.apple.com/documentation/foundation/nsxpclistener/setconnectioncodesigningrequirement(_:)) · [Apple C XPC API and SDK `xpc/connection.h`](https://developer.apple.com/documentation/xpc/xpc_connection_set_peer_code_signing_requirement(_:_:))

A Developer ID Application requirement for the shipped Fan Monitor identity can start with the following expression. Derive and verify the actual policy with the product's release-signed exemplar, including any client-specific runtime policy. [Apple TN3127 Developer ID requirements](https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements)

```text
anchor apple generic and identifier "dev.neednerd.fanmonitor"
and certificate 1[field.1.2.840.113635.100.6.2.6]
and certificate leaf[field.1.2.840.113635.100.6.1.13]
and certificate leaf[subject.OU] = "V82MZ523W9"
```

**Good ✅ — validate running code from a full, trusted audit token**

```c
#include <stdbool.h>
#include <mach/message.h>
#include <Security/Security.h>

static bool matches_client(const audit_token_t *token, SecRequirementRef requirement) {
    if (!token || !requirement) return false;

    CFDataRef audit = CFDataCreate(NULL, (const UInt8 *)token, sizeof *token);
    if (!audit) return false;
    const void *keys[] = { kSecGuestAttributeAudit };
    const void *values[] = { audit };
    CFDictionaryRef attributes = CFDictionaryCreate(NULL, keys, values, 1,
        &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
    CFRelease(audit);
    if (!attributes) return false;

    SecCodeRef code = NULL;
    OSStatus status = SecCodeCopyGuestWithAttributes(NULL, attributes, kSecCSDefaultFlags, &code);
    CFRelease(attributes);
    bool allowed = status == errSecSuccess && code &&
        SecCodeCheckValidity(code, kSecCSDefaultFlags, requirement) == errSecSuccess;
    if (code) CFRelease(code);
    return allowed;
}
```

Compile the fixed string to a `SecRequirementRef` with `SecRequirementCreateWithString`. Abort or disable the signed-client route if compilation fails. Only pass `matches_client` a token from a trusted source. Dynamic validation checks whether the running code satisfies the requirement. It inherits the limits of how the token was obtained. `SecCodeCreateWithAuditToken` is **private**. The SDK linker stub exports its symbol. Its declaration is in Apple's `SecCodePriv.h` and absent from the SDK public headers. Use the public `SecCodeCopyGuestWithAttributes` and `kSecGuestAttributeAudit` as shown. [Apple TN3127](https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements) · [Apple guest attribute keys](https://developer.apple.com/documentation/security/guest-attribute-dictionary-keys) · [Apple Security `SecCode.h`](https://github.com/apple-oss-distributions/Security/blob/db15acbe6a7f257a859ad9a3bb86097bfe0679d9/OSX/libsecurity_codesigning/lib/SecCode.h) · [Apple Security `SecCodePriv.h`](https://github.com/apple-oss-distributions/Security/blob/db15acbe6a7f257a859ad9a3bb86097bfe0679d9/OSX/libsecurity_codesigning/lib/SecCodePriv.h)

### AF_UNIX continuity with a bounded round trip

If the protocol stays on AF_UNIX, a short, single-request exchange with an unpredictable challenge can check that the same process incarnation was observed before the challenge and after its response. Freeze the parsed request, sample the kernel's full audit token before sending the challenge, require one correct response by a fixed deadline and compare the entire second token, including `pidversion`. Validate that token against the signing requirement before authorizing the frozen request. Reject missing or truncated tokens, framing errors, mismatches and timeouts. Close the exchange on completion. [XNU peer-token source](https://github.com/apple-oss-distributions/xnu/blob/xnu-12377.121.6/bsd/kern/uipc_usrreq.c#L902-L941) · [XNU exec identity update](https://github.com/apple-oss-distributions/xnu/blob/xnu-12377.121.6/bsd/kern/kern_exec.c#L7788-L7801)

This is a continuity check between two socket observations. Its security depends on the trusted client exclusively using descriptors it opened, the client associating the answer with its own request, and the helper processing exactly that request. A change before the first sample, another holder's activity between equivalent samples or a confused deputy is outside what token equality establishes. A trailing-data check rejects observed extra bytes and supplies no attribution for bytes already read. Use XPC's received-message policy if the security requirement is sender attribution for each privileged request. [XNU socket owner tracking](https://github.com/apple-oss-distributions/xnu/blob/xnu-12377.121.6/bsd/kern/uipc_socket.c#L396-L426) · [Apple DTS on XPC message binding](https://developer.apple.com/forums/thread/837286)

## How to Apply

1. List each endpoint, every protected verb and its authorized client identifiers or account exceptions. For Fan Monitor, trace which implementation and protocol revision are being audited. In the signed-client design, the root CLI branch uses `getpeereid` and `procs` has its own read policy.
2. Record the deployment floor. On macOS 13+ Foundation provides `NSXPCConnection.setCodeSigningRequirement`. On macOS 12+, C XPC provides `xpc_connection_set_peer_code_signing_requirement`. On macOS 11, Apple DTS documents `SecCodeCreateWithXPCMessage` for C XPC. Use it synchronously on the received message in its handler before dispatch and follow with `SecCodeCheckValidity`. The SDK describes this API in terms of the sending process. Apple's reviewed implementation obtains the token from the message's associated connection. Avoid deferring identity lookup to another queue or caching it as a grant for later messages. On a supported release without a suitable public path, disable restricted operations or raise the minimum macOS version. [Apple DTS compatibility guidance](https://developer.apple.com/forums/thread/681053) · [Apple Security `SecCode.cpp`](https://github.com/apple-oss-distributions/Security/blob/db15acbe6a7f257a859ad9a3bb86097bfe0679d9/OSX/libsecurity_codesigning/lib/SecCode.cpp#L218-L239)
3. For AF_UNIX, verify the deployed kernel versions and sample ordering. The `last_pid` lookup and the exec identity update are present in the reviewed XNU tags for Darwin 20, 23, 24 and 25. `LOCAL_PEERTOKEN` introduction and behavior on unsampled releases are **unverified**. Test deployment-floor and current versions using innocuous fixtures and observe the authorization decision before enabling any privileged dispatch. [XNU Darwin 20](https://github.com/apple-oss-distributions/xnu/blob/xnu-7195.81.3/bsd/kern/uipc_usrreq.c#L807-L844) · [XNU Darwin 23](https://github.com/apple-oss-distributions/xnu/blob/xnu-10002.81.5/bsd/kern/uipc_usrreq.c#L876-L913) · [XNU Darwin 24](https://github.com/apple-oss-distributions/xnu/blob/xnu-11215.41.3/bsd/kern/uipc_usrreq.c#L875-L912) · [XNU Darwin 25](https://github.com/apple-oss-distributions/xnu/blob/xnu-12377.121.6/bsd/kern/uipc_usrreq.c#L902-L941)
4. Repeat policy checks after a signing-channel or release-identity change. Exercise the signed intended client, a denied identity and mock policy errors against a non-privileged fixture. Use offline `codesign` to verify the artifact requirement and runtime tests to verify the dispatch path, timing and denial behavior. [Apple TN3127](https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements) · [Apple XPC sample](https://developer.apple.com/documentation/xpc/creating-xpc-services)

## Resources

- Apple TN3127 for signing requirements and their validation. Apple's Foundation and XPC examples show where the requirement fits in connection setup. [TN3127](https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements) · [NSXPC client example](https://developer.apple.com/documentation/foundation/nsxpcconnection/setcodesigningrequirement(_:)) · [NSXPC listener example](https://developer.apple.com/documentation/foundation/nsxpclistener/setconnectioncodesigningrequirement(_:)) · [Creating XPC services](https://developer.apple.com/documentation/xpc/creating-xpc-services)
- Wojciech Reguła and Csaba Fitzl discuss validating client signing authority, identifier and process attribution. Patrick Wardle's BlockBlock listener is historical implementation evidence. Its older compatibility path uses private APIs. [Reguła and Fitzl's validation guidance](https://theevilbit.github.io/talks_workshops/2021/NullCon2021-Regula-Fitzl-Exploiting-XPC-in-AntiVirus.pdf#page=50) · [Patrick Wardle, BlockBlock listener](https://github.com/objective-see/BlockBlock/blob/aa83b7326a4823e78cb2f2d214d39bc8af26ed79/Daemon/Daemon/XPCListener.m#L147)

## Verification checks

- [MP-02 · Verify the peer that may change state](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-02)
- [MP-03 · Bind the authorization to this request](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-03)
- [MP-23 · Trace the approved app through the handshake](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-23)
