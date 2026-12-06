# Hardening C Parsers in Privileged Code

> **Category**: macos-native-security · **Stack**: macOS / C / Apple Clang · **OWASP/CWE**: CWE-125 (Out-of-bounds Read), CWE-787 (Out-of-bounds Write), CWE-190 (Integer Overflow or Wraparound), CWE-134 (Externally Controlled Format String) · **Severity**: High · **Fan Monitor relevance**: `fancurve.c` turns the ASCII requests documented in `PROTOCOL.md` into fan, power-mode and settings operations. Review the byte framing and typed command before following any path into control state. Use an isolated parser and mocked sinks for tests.

## Profile

### What It Is

A privileged C parser should take a byte span and return either a fully validated command or an error. The caller collects a complete bounded frame, checks syntax and values, applies authorization and current-state policy, then performs any effect. Review each boundary independently. A syntactically valid command can still be dangerous in the current hardware state. [CERT C string rules](https://cmu-sei.github.io/secure-coding-standards/sei-cert-c-coding-standard/rules/characters-and-strings-str/) · [Hardware fail-safe policy](67-fail-safe-hardware-control.md)

### Why It Matters

The parser can inspect bytes before peer authorization completes. An unchecked length can cause an out-of-bounds access in a root process. A perfectly memory-safe conversion can still admit an invalid duration, fan target or power mode. The review question is whether any incomplete, oversized, nonfinite or out-of-range value can affect control state, persist settings, or call an actuator. [CWE-125](https://cwe.mitre.org/data/definitions/125.html) · [CWE-787](https://cwe.mitre.org/data/definitions/787.html) · [CWE-190](https://cwe.mitre.org/data/definitions/190.html)

## Attack Surface & Techniques

| Boundary | What to trace in source | Impact |
|---|---|---|
| Framing | Length comes from bytes received. Completion requires the delimiter within the cap. A partial read, an empty frame, EOF before completion or bytes trailing a delimiter in the collected frame cannot become a command. | Unexpected dispatch or out-of-bounds access |
| Tokenization | The parser checks ASCII and embedded NUL over the byte span, then enforces the exact verb, word count and separator grammar. C-string helpers run only on a terminated copy. | Silent truncation or acceptance of a different command |
| Arithmetic and conversion | Check destination range before casts and before calculating derived lengths, durations or indices. Check sign, overflow, complete consumption and field limits. | Wraparound, truncation or an invalid control value |
| Floating-point fields | If a field permits decimal fractions, verify grammar, conversion status, finiteness and range before calculation or narrowing. Audit compiler assumptions about NaN and infinity. | Invalid reading or setting reaches control logic |
| Diagnostic formatting | Trace externally derived strings through `printf`, `syslog`, `snprintf` and variadic log wrappers to the format argument. | Invalid memory access or corrupted output |

[CERT C integer rules](https://cmu-sei.github.io/secure-coding-standards/sei-cert-c-coding-standard/rules/integers-int/) · [CERT C ERR34-C](https://cmu-sei.github.io/secure-coding-standards/sei-cert-c-coding-standard/rules/error-handling-err/err34-c/) · [CWE-134](https://cwe.mitre.org/data/definitions/134.html) · [Clang floating-point options](https://clang.llvm.org/docs/UsersManual.html#controlling-floating-point-behavior)

### Fan Monitor Review Anchors

The documented request cap is 256 wire bytes including the newline. Follow `request_scan` to `parse_command`, which receives the payload length, then follow `client_request` and `client_run` to the state-changing dispatch. Review `parse_uint` against the individual percentage, duration and mode limits in `PROTOCOL.md`. The socket command grammar uses integers. Apply the floating-point checks wherever a separate parser or conversion admits fractional readings or settings. Inspect the existing `test_commands` assertions before designing additional coverage.

## Mitigations

### Primary Defenses

- **Frame by length.** Check the result of a signed read before casting to `size_t`. Track used and remaining capacity and scan only received bytes. Reserve space for any C terminator separately from the wire cap. Define how the protocol handles extra bytes in the same frame and prevent dispatch of a second request if the protocol permits one. Reject partial input at EOF or when it reaches the cap without a delimiter. [CERT C string rules](https://cmu-sei.github.io/secure-coding-standards/sei-cert-c-coding-standard/rules/characters-and-strings-str/)
- **Validate before narrowing.** Enforce the token grammar first. For `strtol`, set `errno = 0`, use base 10, require at least one digit and complete consumption, check `ERANGE`, then check the protocol and destination limits before casting. Check the arithmetic for allocation, indexing and time conversion too. For a `size_t` product with `count != 0`, require `element_size <= SIZE_MAX / count` before multiplying. [CERT C ERR34-C](https://cmu-sei.github.io/secure-coding-standards/sei-cert-c-coding-standard/rules/error-handling-err/err34-c/) · [CERT C integer rules](https://cmu-sei.github.io/secure-coding-standards/sei-cert-c-coding-standard/rules/integers-int/)
- **Use the protocol locale.** For a decimal floating-point field, allow only its defined syntax, make a bounded NUL-terminated copy and use `strtod_l` with an initialized `C` numeric locale on Darwin, or `strtod` with a guaranteed `C` numeric locale. Clear `errno` before conversion. Require complete consumption, check `ERANGE` and `isfinite`, and verify both the field and destination ranges before casting or computing with the value. Review the effective compiler arguments for `-ffast-math` and `-ffinite-math-only`, which can let the compiler assume nonfinite values never occur. The `strtod_l` declaration was checked in macOS 26.5 SDK `usr/include/xlocale/_stdlib.h`. [WG14 N3220, §7.24.1.5](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf) · [Clang floating-point options](https://clang.llvm.org/docs/UsersManual.html)
- **Publish only validated output.** Fill a local candidate with its command kind, enums and typed values, then assign to the output on success. Gate effect dispatch on that success and the required authorization and hardware policy. Ensure error paths leave hardware, cached settings, persisted settings and scheduled work unchanged.
- **Keep formats fixed.** Pass external text as a data argument with an explicit length or a validated terminator. Use fixed reason codes in rejection logs. Give custom variadic wrappers a Clang `format(printf, format_index, first_argument_index)` annotation so the call site gets format checking. [CERT C formatted I/O rules](https://cmu-sei.github.io/secure-coding-standards/sei-cert-c-coding-standard/rules/input-output-fio/) · [Clang format attribute](https://clang.llvm.org/docs/AttributeReference.html#format)

### Secure Code Patterns

**Bad ❌** `atoi` assumes a C string and gives the caller no successful-conversion indicator. The cast can lose information before any check. [CERT C ERR34-C](https://cmu-sei.github.io/secure-coding-standards/sei-cert-c-coding-standard/rules/error-handling-err/err34-c/)

```c
#include <stdint.h>
#include <stdlib.h>

uint16_t parse_value(const char *token) {
    return (uint16_t)atoi(token);
}
```

**Good ✅** This bounded decimal-token helper receives a validated span. It handles a grammar with no signs and no leading zeros, checks the requested maximum before every multiply/add and assigns the output only on success. The caller also checks any field minimum and applies the complete command only after its remaining fields pass.

```c
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

bool parse_decimal(const unsigned char *token, size_t length,
                   uint32_t max_value, uint32_t *value_out) {
    if (length == 0 || (length > 1 && token[0] == '0')) {
        return false;
    }

    uint32_t value = 0;
    for (size_t i = 0; i < length; ++i) {
        if (token[i] < '0' || token[i] > '9') {
            return false;
        }
        uint32_t digit = (uint32_t)(token[i] - '0');
        if (digit > max_value || value > (max_value - digit) / 10u) {
            return false;
        }
        value = value * 10u + digit;
    }

    *value_out = value;
    return true;
}
```

### Defense in Depth

Inspect the effective compiler invocation for the release daemon's C translation units across build entry points. Check the selected Clang, SDK and architecture. The observations below are from **Xcode 26.6 (17F113), Apple Clang 21.0.0 (clang-2100.1.1.101), macOS 26.5 SDK, arm64, 2026-12-05**. [Xcode 26.6 release notes](https://developer.apple.com/documentation/xcode-release-notes/xcode-26_6-release-notes)

| Setting | Coverage and local evidence |
|---|---|
| `-fstack-protector-strong` | Selects functions using a stronger stack-canary heuristic. A synthetic function with a local array passed to an external function emitted `___stack_chk_guard` and `___stack_chk_fail` on arm64. [Clang argument reference](https://clang.llvm.org/docs/ClangCommandLineReference.html#cmdoption-clang-fstack-protector-strong) |
| `-ftrivial-auto-var-init=zero` | Initializes eligible automatic variables. The same probe emitted a zero initialization in LLVM IR. Keep explicit initialization as part of the parser's success/error contract. [Clang user's manual](https://clang.llvm.org/docs/UsersManual.html) |
| `_FORTIFY_SOURCE=2` | Builds checked variants of selected libc calls where the compiler can determine useful object bounds. With `-O2`, a variable-length copy into a known 64-byte buffer emitted `__memcpy_chk`. Defining level `0` produced the unchecked LLVM copy in the same probe. The unmodified selected SDK also exposed level 2 via `<string.h>` during preprocessing. Check the actual SDK and generated code for each supported build. [Apple libc level definitions](https://github.com/apple-oss-distributions/Libc/blob/main/include/secure/_common.h) · [Apple libc string wrappers](https://github.com/apple-oss-distributions/Libc/blob/main/include/secure/_string.h) |
| `-Wformat -Wformat-security -Werror=format-security` | Promotes format-security diagnostics to build errors. `fprintf(stderr, msg)` failed the syntax-only probe and `fprintf(stderr, "%s", msg)` compiled. Trace custom wrappers in review. [Clang diagnostics](https://clang.llvm.org/docs/DiagnosticsReference.html#wformat-security) |
| `-fbounds-safety` | C extension. Use `<ptrcheck.h>` and annotations such as `__counted_by(n)` for element counts and `__sized_by(n)` for byte counts. An annotated array access compiled and a bare pointer indexed at `1` was rejected. Xcode exposes `ENABLE_C_BOUNDS_SAFETY`. Test adoption across all relevant code and toolchains, including boundary declarations. [Apple Enhanced Security](https://developer.apple.com/documentation/xcode/enabling-enhanced-security-for-your-app) · [LLVM Bounds Safety](https://clang.llvm.org/docs/BoundsSafety/BoundsSafety.html) |

### Sanitizers and Isolated Tests

- **Build and link a parser-only test target** with `-g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer`, using the matching Clang driver for the link. Run it unprivileged with an in-memory sink for every control and persistence effect. ASan checks executed memory accesses and lifetime errors. UBSan checks configured undefined behavior, including signed overflow. To check unsigned wrap and suspicious implicit integer conversions, add `-fsanitize=unsigned-integer-overflow,implicit-integer-conversion` when supported. Keep explicit assertions for protocol ranges, successful dispatch count and unchanged state on rejection. [Apple Xcode sanitizer guide](https://developer.apple.com/documentation/xcode/diagnosing-memory-thread-and-crash-issues-early) · [Clang ASan](https://clang.llvm.org/docs/AddressSanitizer.html) · [Clang UBSan](https://clang.llvm.org/docs/UndefinedBehaviorSanitizer.html)
- **Probe the libFuzzer link separately.** LLVM documents `LLVMFuzzerTestOneInput(const uint8_t *, size_t)`, compile-only `-fsanitize=fuzzer-no-link` and `-fsanitize=fuzzer`, which supplies the executable's `main`. The selected Apple Clang compiled with `fuzzer-no-link`, but linking a no-op entry point with `fuzzer` failed because `libclang_rt.fuzzer_osx.a` was absent. Homebrew LLVM is an alternative compiler distribution. Verify the selected binary, architecture and runtime with the same no-op link before choosing it. Homebrew LLVM linkage is **unverified** here. A fixed synthetic regression corpus can be checked with the standalone ASan/UBSan test executable. [LLVM libFuzzer](https://llvm.org/docs/LibFuzzer.html) · [Homebrew LLVM](https://formulae.brew.sh/formula/llvm)
- A checked-in coverage-guided driver targets only the isolated in-memory parser with synthetic inputs, and deterministic CI replay checks each committed fixture against its expected verdict and sink-call count. [LLVM libFuzzer corpus guide](https://llvm.org/docs/LibFuzzer.html#corpus)

## How to Apply

1. **Map the input contract.** Record the byte cap and delimiter, character set, grammar, allowed verbs, numeric domains and output invariants. Find every entry point that consumes each representation, including persisted settings or subprocess output when relevant.
2. **Trace the state gate.** Follow the successful parse through authorization and state checks to all mutations. Verify that every parse error returns before control changes, persistence or deferred work. See the [client authentication chapter](62-privileged-helper-client-authentication.md) and [daemon hygiene chapter](65-root-daemon-hygiene.md).
3. **Maintain a synthetic regression corpus.** Keep small intentional fixtures for every verb and boundary, with the expected accept/reject result and sink-call count beside each. Cover a frame split at each byte boundary, EOF before the delimiter, cap minus one, cap, cap plus one, embedded NUL, extra words and trailing bytes in the collected frame. For values cover minimum, maximum, just outside each bound and nonfinite values where a float field exists. Label units and count the newline consistently. Keep named assertions even if a coverage tool would treat some fixtures as redundant. [LLVM corpus terminology](https://llvm.org/docs/LibFuzzer.html#corpus)
4. **Gate parser changes.** Run the small deterministic set in pre-commit when fast enough. In CI, compile and run the same cases under ASan/UBSan with a supported pinned toolchain and a timeout. Record toolchain version, case name and sanitizer status. Keep regression fixtures and logs synthetic. The test target links the production parser and mocks the sinks in memory.

## Resources

- Apple guidance on [Xcode sanitizers](https://developer.apple.com/documentation/xcode/diagnosing-memory-thread-and-crash-issues-early) and [C Bounds Safety in Enhanced Security](https://developer.apple.com/documentation/xcode/enabling-enhanced-security-for-your-app).
- LLVM references for the [Clang flags](https://clang.llvm.org/docs/ClangCommandLineReference.html), [Bounds Safety availability](https://clang.llvm.org/docs/BoundsSafety/index.html), [UBSan groups](https://clang.llvm.org/docs/UndefinedBehaviorSanitizer.html#available-checks), and [libFuzzer runtime and corpus](https://llvm.org/docs/LibFuzzer.html).
- CERT C guidance for [numeric conversion](https://cmu-sei.github.io/secure-coding-standards/sei-cert-c-coding-standard/rules/error-handling-err/err34-c/), [integer arithmetic](https://cmu-sei.github.io/secure-coding-standards/sei-cert-c-coding-standard/rules/integers-int/), and [C strings](https://cmu-sei.github.io/secure-coding-standards/sei-cert-c-coding-standard/rules/characters-and-strings-str/).

## Verification checks

- [MP-10 · Reject incomplete or out-of-range commands](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-10)
- [MP-11 · Keep parser regression tests isolated](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-11)
- [MP-27 · Verify the production compiler policy](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-27)
