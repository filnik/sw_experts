# Privacy of Local Data in macOS Desktop Apps

> **Category**: macos-native-security · **Stack**: macOS / Swift / C · **OWASP/CWE**: CWE-532 (Insertion of Sensitive Information into Log File), CWE-598 (Use of HTTP Request With Sensitive Query String) · **Severity**: High · **Fan Monitor relevance**: The app offers a diagnostic report and a crash review before handing off to GitHub. Its daemon status, process socket and history rings can contain process details, and the app’s memory guard can write a command line and its parent chain to a local log.

## Profile

### What It Is

Review each value from its source to every reader and destination. For a diagnostic report, the path can be `daemon status → typed summary → preview → URL → browser → GitHub → public issue`. File export, clipboard, crash upload and telemetry each add a separate destination. Start with **which values leave the app, where, and when?** Then compare the preview with the final serialized bytes and identify metadata added by the transport. [RFC 9110 §§17.7–17.9](https://www.rfc-editor.org/rfc/rfc9110.html#section-17.7)

### Why It Matters (impact / blast radius)

Process names can reveal tools or projects. Arguments may carry filenames, URLs and credentials. Hostnames, Wi-Fi network names (SSIDs), serials, persistent UUIDs and precise timestamps can identify or correlate users and machines. Home directory components reveal account names. Local exposure matters on multi-user Macs even when every network path is disabled. [GDPR Art. 4, Art. 5 and Recital 30](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng)

### Where It Appears (affected stacks/components)

- Root daemon logs, rotation archives, shared state, per-user history and socket replies served to another account on the same Mac.
- `.ips` crash reports, both the first-line metadata and the report object, including application-specific messages and nested binary image data. [Apple, Interpreting the JSON format of a crash report](https://developer.apple.com/documentation/xcode/interpreting-the-json-format-of-a-crash-report)
- A browser URL, issue title and body, report filename, attachment, clipboard, exported file, crash SDK or automatic uploader. [GitHub, Creating an issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-an-issue#using-query-parameters-to-create-an-issue)

### Key References (OWASP/CWE/versions)

- CWE-532 covers sensitive values in logs. CWE-598 covers sensitive values in URL query strings. [CWE-532](https://cwe.mitre.org/data/definitions/532.html), [CWE-598](https://cwe.mitre.org/data/definitions/598.html)
- macOS 12 introduced the JSON `.ips` crash format documented here. Apple documents user-consent controls for protected file locations from macOS 10.15 and places Privacy & Security settings in System Settings from macOS 13. [Apple crash report format](https://developer.apple.com/documentation/xcode/interpreting-the-json-format-of-a-crash-report), [Apple Platform Security](https://support.apple.com/cs-cz/guide/security/secddd1d86a6/web)

## Attack Surface & Techniques

### Attack Vectors

1. **Browser handoff.** GitHub’s issue form accepts `title` and `body` in the URL query. When the browser requests that URL, the query is sent to GitHub even if the user later abandons the issue form. The URL can also be retained by the browser or recorded by components that handle it. HTTPS protects the query in transit to the TLS endpoint. Percent encoding carries characters safely through URL syntax. [GitHub issue query parameters](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-an-issue#using-query-parameters-to-create-an-issue), [RFC 9110 §17.9](https://www.rfc-editor.org/rfc/rfc9110.html#section-17.9)
2. **Public posting.** The text and attachments actually submitted to a public repository become accessible to the public. The user can edit the GitHub form after handoff. The local preview covers what the app supplies and should explain both boundaries. GitHub may also receive browser- and connection-level information, such as IP and session details. [GitHub Terms of Service, User-Generated Content](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service#d-user-generated-content), [GitHub General Privacy Statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement#personal-data-we-collect)
3. **Raw crash export.** Deleting one top-level field misses the first-line `incident_id`, body `incident`, `crashReporterKey`, nested image data and `asi` diagnostic messages. An incident ID identifies one report, a crash reporter key can correlate reports from one device, and an image UUID identifies a binary build for symbolication. Apple documents path-component redaction in `procPath` and image `path`. Apply the app’s own output policy to every field and to custom messages. [Apple crash report fields](https://developer.apple.com/documentation/xcode/examining-the-fields-in-a-crash-report), [Apple crash report JSON](https://developer.apple.com/documentation/xcode/interpreting-the-json-format-of-a-crash-report)
4. **Preview drift.** The UI shows a shortened or redacted body while the URL includes a raw title, extra fields or fresh data collected after review. Another variant sends a fallback attachment or copies a longer body the dialog omitted. Inspect all branches and all outputs.
5. **Overbroad local access.** A user-readable root log, rotated copy, status file, ring or socket reply exposes whatever the daemon put there. Creating a file with a restrictive mode applies at creation. Reopening an existing file requires checking its permissions separately. [Apple `open(2)`](https://developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man2/open.2.html)

### Real-World Example

Fan Monitor’s checked-in `PROTOCOL.md` describes a readable-by-everyone history ring that can contain process names, a local `procs` reply carrying names and paths, and status that can name the process responsible for keeping fans elevated. Its `README.md` also describes full commands in the memory guard’s local log. The repository’s `CLAUDE.md` calls for process names to stay on the Mac and for the complete report to be shown before handoff.

### Threat Model (who, what, severity)

| Who can receive the data | Example | Severity |
| --- | --- | --- |
| Another local account | Readable ring, log archive or diagnostic socket exposes process details | High when sensitive user data is available across accounts |
| Browser, GitHub or another report processor | A prefilled query or automatic upload sends machine or account identifiers | High |
| Public issue readers | A submitted issue or attachment publishes personal data or credentials | High |

## Mitigations

### Primary Defenses

- [ ] **Minimize at each producer.** Construct logs and report models from typed, purpose-specific fields such as an event code, app build, coarse OS version and aggregate readings. Drop account names, full paths (including `/Users/<user>`), hostnames, SSIDs, addresses, serials, device/session IDs, exact timestamps, process names, argv, environment values and raw error text by default. Omit labels of unknown provenance. Use a constant abbreviation or a known product name where an executable label is needed. [GDPR Art. 5](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng#art_5)
- [ ] **Project `.ips` data into a new summary.** Bound the read, select reports for the expected app or daemon, parse first-line metadata and the remaining report separately, and check `bug_type == "309"` for the documented crash format. Make unknown types, malformed or oversized reports yield no export. Keep approved exception categories and, if needed, app-owned frame offsets and their known build ID for entitled support. Drop unknown fields, file paths, user/device/incident IDs, names of unrelated binaries, arbitrary symbols, registers and free-form diagnostic messages. Prefer a separate reviewed private-support flow when the public summary is insufficient. [Apple crash report JSON](https://developer.apple.com/documentation/xcode/interpreting-the-json-format-of-a-crash-report)
- [ ] **Make the preview authoritative.** Show the full outgoing title and body, optional sections, filenames and attachments, and identify the recipient and visibility before handoff. Show an equivalent inspectable representation for structured fields and render locally without fetching remote images or link previews. Freeze that reviewed payload, generate the URL or request from it, and obtain a fresh review after edits, destination changes or length fallback. Cancel discards the draft with zero network, browser, clipboard or export effects. [RFC 9110 §§17.7–17.9](https://www.rfc-editor.org/rfc/rfc9110.html#section-17.7), [GDPR Arts. 5 and 13](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng)
- [ ] **Give the action an accurate label.** For a prefilled form, use wording such as “Open GitHub with this draft” and explain that GitHub receives the text when the page loads and publication follows issue submission. Prefer a fixed template link or a separate explicit copy action when the report should be transferred only after the user pastes it. Keep raw crashes out of public drafts and URL queries. [GitHub issue query parameters](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-an-issue#using-query-parameters-to-create-an-issue), [CWE-598](https://cwe.mitre.org/data/definitions/598.html)
- [ ] **Limit who can read persisted data.** Create private directories at `0700` and files at `0600`, or use a specifically authorized group where shared access is required. Review owner, ACLs, parent directories, existing files, rotation and retention. Use safe creation and reopening rules from topic 65. Give broad local readers a minimized status view. Use `Logger` interpolations with `privacy: .private` as a second layer and keep sensitive values out of the log call whenever possible. [Apple `open(2)`](https://developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man2/open.2.html), [Apple unified logging privacy](https://developer.apple.com/documentation/os/generating-log-messages-from-your-code)
- [ ] **Handle TCC denial in the app.** macOS Transparency, Consent, and Control governs protected resources, including Documents, Downloads, Desktop, iCloud Drive and network volumes. Use app-owned data or an explicitly selected input, degrade to a smaller report when access is denied, and keep the root daemon out of the report collection path. Review the GUI and helper separately. TCC access grants access to the resource, and the report still needs its own review before disclosure. [Apple Platform Security](https://support.apple.com/cs-cz/guide/security/secddd1d86a6/web), [Apple Privacy Preferences Policy Control](https://support.apple.com/guide/deployment/privacy-preferences-policy-control-payload-dep38df53c2a/web)

### Secure Code Patterns

**Bad ❌** A one-line preview hides both the raw `.ips` and a machine-specific issue title. The return value is used by a browser handoff.

```swift
import Foundation

func issueURL(hostName: String, rawCrash: String) -> URL? {
    var url = URLComponents(string: "https://github.com/example-owner/example-app/issues/new")!
    url.queryItems = [
        URLQueryItem(name: "title", value: "Crash on \(hostName)"),
        URLQueryItem(name: "body", value: rawCrash),
    ]
    return url.url
}
```

**Good ✅** A bounded, separately parsed `.ips` becomes an allowlisted exception category. The UI displays `title`, `body` and `recipient` from the same immutable draft and calls `issueURL()` only from its explicit handoff action. The example uses fixed text and enum values for the public form. A private flow can have a separately approved schema.

```swift
import Foundation

enum CrashKind: String, Decodable {
    case badAccess = "EXC_BAD_ACCESS"
    case processCrash = "EXC_CRASH"
}

struct CrashMetadata: Decodable {
    let bug_type: String
    let bundleID: String
}

struct CrashBody: Decodable {
    struct Exception: Decodable {
        let type: CrashKind
    }
    let exception: Exception
}

// The caller reads at most limit + 1 bytes from an approved report source.
func summarizeCrash(_ bytes: Data, expectedBundleID: String) -> CrashKind? {
    guard bytes.count <= 4 * 1024 * 1024,
          let newline = bytes.firstIndex(of: 0x0A) else { return nil }
    let decoder = JSONDecoder()
    guard let metadata = try? decoder.decode(CrashMetadata.self, from: bytes.prefix(upTo: newline)),
          metadata.bug_type == "309",
          metadata.bundleID == expectedBundleID else { return nil }
    let body = bytes.suffix(from: bytes.index(after: newline))
    return (try? decoder.decode(CrashBody.self, from: body))?.exception.type
}

struct PublicIssueDraft {
    let recipient = "GitHub · example-owner/example-app · public issue"
    let title = "App crash"
    let body: String

    init(crash: CrashKind) {
        body = "Exception: \(crash.rawValue)"
    }

    func issueURL() -> URL? {
        var target = URLComponents()
        target.scheme = "https"
        target.host = "github.com"
        target.path = "/example-owner/example-app/issues/new"
        target.queryItems = [
            URLQueryItem(name: "title", value: title),
            URLQueryItem(name: "body", value: body),
        ]
        return target.url
    }
}
```

### Defense in Depth

- Prefer allowlisted structure to pattern matching. If a necessary text field needs scrubbing, apply defense-in-depth checks for paths, IDs and encoding variants to the complete serialized output, including title and filenames. Hashing a username, host or stable ID can leave a correlatable value. A build UUID retained for symbolication should match the project’s own build data. [GDPR Art. 4(5) and Recital 26](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng), [Apple crash report JSON](https://developer.apple.com/documentation/xcode/interpreting-the-json-format-of-a-crash-report)
- Review automatic crash SDKs and first-party queues independently of manual report controls. Keep optional automatic collection behind its own default-off opt-in and verify no startup flush or upload before that choice. macOS Analytics & Improvements is a separate OS-controlled route to Apple that may share relevant diagnostics with developers. [Apple, Share analytics information from your Mac](https://support.apple.com/en-me/guide/mac-help/mh27990/mac)

### Detection & Monitoring

- Use synthetic markers in new fields and nested properties, then assert their absence at the serialization and sink boundaries. Capture a decoded URL, MIME body or upload bytes with a test double that never connects. Record source locations and pass/fail in the audit evidence without including a real report.

## How to Apply

### Decision Checklist

1. List app, daemon and SDK sinks. For each, record the source field, purpose, transformation, recipient, time of transfer, visibility and retention. Include clipboard, save/export and support fallbacks.
2. Check local access separately. Follow each log, socket reply and persistent artifact through initial creation, reopening and rotation. Confirm the permitted audience matches the actual fields exposed.
3. Verify review and delivery with synthetic sources and a fake browser or transport. Test preview, cancel, confirm, edits and the overlength path. Make denied access produce a smaller report without asking for broader access for the reporting feature.
4. Where GDPR applies, document the purpose, minimization, retention, integrity and accountability under Art. 5. Choose a lawful basis under Art. 6 for each applicable purpose. For collection from the data subject, provide Art. 13 information at collection, including controller identity, purpose, basis, recipients, retention and rights, plus transfer details where applicable. Implement safeguards appropriate to the risk under Art. 32, such as access restrictions and periodic tests of the controls. If relying on consent as the lawful basis, meet Art. 7 conditions, including proving consent and making withdrawal as easy as giving it. The data flow needs the applicable lawful basis and notice in addition to the app’s confirmation button. [EUR-Lex, GDPR Arts. 5, 6, 7, 13 and 32](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng)

### Common Mistakes

1. Checking only the report body while a title, filename, telemetry context or fallback still carries raw input.
2. Removing `/Users/<user>` or `crashReporterKey` while leaving nested `asi`, image paths, parent process fields or persistent IDs.
3. Setting a private creation mode and overlooking ACLs, pre-existing files, root-owned shared state and copies made by rotation.
4. Reading a TCC grant or an OS analytics setting as approval for the app’s own transmission.

### Integration with Other Topics

- **61**, macOS privileged software threat model, and **65**, root daemon files and sockets, cover the local trust boundaries and file creation mechanics.
- **70** covers public repository history, and **55** covers generic security monitoring. **71** collects the checks that can be run on an app.

## Resources

### Essential Reading

- Apple’s field descriptions and `.ips` schema. [Examining the fields in a crash report](https://developer.apple.com/documentation/xcode/examining-the-fields-in-a-crash-report), [Interpreting the JSON format of a crash report](https://developer.apple.com/documentation/xcode/interpreting-the-json-format-of-a-crash-report)
- macOS protected files and managed privacy controls. [Apple Platform Security](https://support.apple.com/cs-cz/guide/security/secddd1d86a6/web), [Apple Platform Deployment](https://support.apple.com/guide/deployment/privacy-preferences-policy-control-payload-dep38df53c2a/web)
- GitHub issue form parameters and published content visibility. [Creating an issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-an-issue#using-query-parameters-to-create-an-issue), [GitHub Terms of Service](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service#d-user-generated-content)
- EU General Data Protection Regulation. [Regulation (EU) 2016/679](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng)

### Online Resources

- Browser and server exposure of URI contents. [RFC 9110 §17.9](https://www.rfc-editor.org/rfc/rfc9110.html#section-17.9)
- Native URL query construction and log interpolation privacy. [Foundation `URLComponents.queryItems`](https://developer.apple.com/documentation/foundation/urlcomponents/queryitems), [Apple unified logging privacy](https://developer.apple.com/documentation/os/generating-log-messages-from-your-code)

### Practice Exercise

Use a synthetic `.ips` whose metadata carries an incident ID and whose body embeds paths, a device ID and an `asi` message. Confirm that the exception category survives and the markers are absent from every approved export. Change the type to a stackshot and then corrupt the report body. Both inputs should yield no crash summary.

## Verification checks

- [MP-13 · Trace diagnostic consent and exported fields](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-13)
- [MP-14 · Minimize local process logs](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-14)
