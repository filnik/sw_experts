# Leak detection tools and CI gates

> **Category** · Foundations | **Stack** · C/C++, Swift/Objective-C, Android, Kotlin/Native, JVM, Python, Node and React | **Lifetime** · Build configuration and the tested ownership boundary

## Profile

Choose a tool by the evidence needed. A source analyzer can identify a path that loses ownership of a modeled resource. An allocation stack identifies where bytes came from. A heap graph shows a retaining edge or a path to a root at capture time. A process or resource counter shows whether usage grows. The owner’s lifetime contract determines whether any observed retention is a defect. [Clang checker reference](https://clang.llvm.org/docs/analyzer/checkers.html) · [Apple heap memory analysis](https://developer.apple.com/videos/play/wwdc2024/10173/) · [LeakCanary leak traces](https://square.github.io/leakcanary/fundamentals-fixing-a-memory-leak/)

## Leak patterns

### A byte budget cannot establish that an object was released

The contract in this example is that `open_session()` registers a weak-referenceable session and `session.close()` synchronously unregisters it. A small retained session can pass a test that gates only on aggregate traced bytes. [Python `tracemalloc`](https://docs.python.org/3/library/tracemalloc.html#tracemalloc.get_traced_memory) · [Python `weakref`](https://docs.python.org/3/library/weakref.html)

**Bad ❌**

```python
import tracemalloc

def test_closed_session(open_session):
    tracemalloc.start()
    try:
        before, _ = tracemalloc.get_traced_memory()
        session = open_session()
        session.close()
        del session
        after, _ = tracemalloc.get_traced_memory()
        assert after - before < 1024 * 1024
    finally:
        tracemalloc.stop()
```

**Good ✅**

```python
import gc
import weakref

def test_closed_session(open_session):
    session = open_session()
    reference = weakref.ref(session)
    session.close()
    del session
    gc.collect()
    assert reference() is None, "closed session is still retained"
```

This assertion answers the contract in a controlled Python test. If the test fails, trace incoming references to the session. Use `tracemalloc` separately to locate the growth in traced allocations. Make sure the test fixture has released its own strong references. [Python `gc.get_referrers`](https://docs.python.org/3/library/gc.html#gc.get_referrers) · [Python `tracemalloc`](https://docs.python.org/3/library/tracemalloc.html)

## Detection

### Static

Read the [ownership review method](02-static-method.md) first. Match each analyzer to the target, build variant, source sets, compiler defines and enabled rules. Read the actual caller and teardown when a diagnostic points to a wrapper or crosses a language boundary.

| Stack | Analyzer and question it answers | Source review that remains |
|---|---|---|
| C/C++ | Clang Static Analyzer through `scan-build`, CodeChecker or Xcode Analyze. `unix.Malloc`, `unix.Stream` and `cplusplus.NewDeleteLeaks` track modeled allocation and stream operations on analyzed paths. | Custom allocator and handle contracts, inter-module ownership transfer, C++ shared-ownership cycles and logical growth. [Clang checkers](https://clang.llvm.org/docs/analyzer/checkers.html) · [Build integration](https://clang.llvm.org/docs/analyzer/user-docs/CommandLineUsage.html) |
| Swift/Objective-C | Xcode Analyze runs Clang checkers on the C-family code. `osx.cocoa.RetainCount` models reference-count ownership for supported Cocoa/Core Foundation calls. In Swift, use compiler diagnostics where applicable and trace ARC ownership in source. | Escaping closure, task and observer owners across Swift and Objective-C, plus the exact lifetime of imported handles. [Xcode analyzer](https://clang.llvm.org/docs/analyzer/user-docs/UsingWithXCode.html) · [Clang checkers](https://clang.llvm.org/docs/analyzer/checkers.html) · [Swift ARC](https://docs.swift.org/swift-book/documentation/the-swift-programming-language/automaticreferencecounting/) |
| Android | Android lint `StaticFieldLeak` flags selected patterns retaining a `Context`, `View` or similar object. detekt `GlobalCoroutineUsage` flags a coroutine launched in an unstructured scope when the rule and required analysis are active. | Whether the view/Activity ends before a callback, whether a Flow producer stays active and whether cleanup matches the registration. [Android lint](https://developer.android.com/studio/write/lint) · [Detector source](https://android.googlesource.com/platform/tools/base/+/570e0644661734c97c646e96119b3181b25c8bc9/lint/libs/lint-checks/src/main/java/com/android/tools/lint/checks/LeakDetector.kt) · [detekt coroutines](https://detekt.dev/docs/rules/coroutines/) |
| Kotlin/Native | Apply available detekt rules to the common and Native source sets included in the configured task. Inspect Kotlin and Swift callers, generated interop signatures and C declarations together for mixed ownership. | Kotlin GC roots, ARC owners, stable-reference disposal and C resource lifetimes need end-to-end tracing. [detekt Gradle integration](https://detekt.dev/docs/gettingstarted/gradle/) · [Kotlin ARC integration](https://kotlinlang.org/docs/native-arc-integration.html) · [C interop](https://kotlinlang.org/docs/native-c-interop.html) |
| JVM/Spring | Error Prone `MustBeClosedChecker` enforces known and annotated close obligations at Java call sites. SpotBugs checks compiled classes for patterns such as `OS_OPEN_STREAM_EXCEPTION_PATH`. | Container scope, pooled thread state, plugin classloaders and framework callback lifetimes. [Error Prone](https://errorprone.info/bugpattern/MustBeClosedChecker) · [SpotBugs](https://spotbugs.readthedocs.io/en/stable/bugDescriptions.html) · [Spring bean scopes](https://docs.spring.io/spring-framework/reference/core/beans/factory-scopes.html) |
| Python | Ruff `SIM115` flags recognized file opens outside a context manager. | Ownership hidden by wrappers or native extensions, long-lived Python references and asynchronous teardown. [Ruff rule](https://docs.astral.sh/ruff/rules/open-file-with-context-handler/) · [Python GC](https://docs.python.org/3/library/gc.html) |
| Node/React | React Hooks `exhaustive-deps` finds missing effect dependencies that can leave stale closures. For Node or React, an explicit lint rule can gate a project-specific resource API when the rule models that API. | Whether cleanup releases the matching handle, including on an error path, and whether caches and queues remain bounded. [React Hooks lint](https://react.dev/reference/eslint-plugin-react-hooks/lints/exhaustive-deps) · [React effect lifecycle](https://react.dev/learn/lifecycle-of-reactive-effects) · [ESLint custom rules](https://eslint.org/docs/latest/extend/custom-rules) |

### Dynamic

Capture from a controlled run of the affected target. Match the instrument to the hypothesis and compare observations after the stated lifetime ends. Use a retaining path, a missed cleanup or an exceeded bound to explain the measurement.

| Stack | Runtime measure | Coverage and limits |
|---|---|---|
| C/C++ | LeakSanitizer on a supported compiler/runtime detects unreachable allocations in an exercised process, typically at exit. Use `-fsanitize=leak` for standalone LSan or `-fsanitize=address` with leak detection available and enabled. For Apple builds, use Instruments Leaks or Allocations when the sanitizer runtime lacks support. | Reachable retained allocations, native resource counts and paths the run never executes need independent evidence. On the checked Apple Clang 21.0.0 arm64 toolchain, standalone `-fsanitize=leak` was rejected and `ASAN_OPTIONS=detect_leaks=1` aborted as unsupported. Probe the actual CI runner with a deliberate leak and a clean control. [LSan](https://clang.llvm.org/docs/LeakSanitizer.html) · [ASan leak detection](https://clang.llvm.org/docs/AddressSanitizer.html#memory-leak-detection) · [Apple heap analysis](https://developer.apple.com/videos/play/wwdc2024/10173/) |
| Swift/Objective-C | Xcode Debug Memory Graph for references and cycles, Instruments Allocations generations for surviving allocations across a feature, and Instruments Leaks for detected unreachable allocations. Enable Malloc Stack logging when allocation call sites matter. | A reachable cache can grow while Leaks is quiet. A generation records time of allocation, so inspect its stacks and owners to attribute growth to the feature. [Xcode memory tools](https://developer.apple.com/documentation/xcode/gathering-information-about-memory-use) · [Apple heap analysis](https://developer.apple.com/videos/play/wwdc2024/10173/) |
| Android | LeakCanary watches objects expected to die and analyzes a heap dump for strong reference paths to retained instances. Use Android Studio heap dumps for other managed-heap growth. | A clean watch covers the exercised, watched lifetimes. Use native allocation and OS-resource measurements when the symptom sits outside the Java heap. [LeakCanary](https://square.github.io/leakcanary/fundamentals-how-leakcanary-works/) · [Android heap dumps](https://developer.android.com/studio/profile/capture-heap-dump) |
| Kotlin/Native | Use `-Xruntime-logs=gc=info` and the installed runtime’s `kotlin.native.runtime.GC.lastGCInfo` with `memoryUsageAfter` and `totalObjectsSizeBytes` for Kotlin object bytes after collection. On iOS, use Apple Memory Graph to inspect exposed ARC references and Instruments VM Tracker for tagged Kotlin allocator regions where supported. | Post-GC bytes describe the Kotlin heap, and a VM region describes allocator memory. Diagnose cross-runtime ownership with evidence from both sides. Check opt-ins and allocator tagging requirements for the pinned Kotlin version. [Kotlin memory manager](https://kotlinlang.org/docs/native-memory-manager.html) · [GC API](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.native.runtime/-g-c/) · [MemoryUsage API](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.native.runtime/-memory-usage/) · [ARC integration](https://kotlinlang.org/docs/native-arc-integration.html) |
| JVM/Spring | JFR `jdk.OldObjectSample` for surviving object samples, allocation context and optional GC-root paths. For an active recording named `leak` on JDK 21, use `jcmd "$PID" JFR.dump name=leak filename=leak.jfr path-to-gc-roots=true`. Compare class histograms for growth by type and take an HPROF heap dump for dominators and root paths when the owner remains unclear. | JFR sampling can miss a retaining object. Histogram totals have no ownership paths. For native growth, JVM Native Memory Tracking accounts for JVM-managed categories. Use OS/native instrumentation for third-party allocations. [JDK leak troubleshooting](https://docs.oracle.com/en/java/javase/21/troubleshoot/troubleshooting-memory-leaks.html) · [JDK diagnostic tools](https://docs.oracle.com/en/java/javase/21/troubleshoot/diagnostic-tools.html) · [MAT dominators](https://help.eclipse.org/latest/topic/org.eclipse.mat.ui.help/concepts/dominatortree.html) |
| Python | Start `tracemalloc` before the relevant allocations and compare `take_snapshot()` results with `Snapshot.compare_to()` by traceback. Inspect referrers separately when you need the owner. | Snapshots omit allocations before tracing and raw native allocations outside tracked domains. `gc.get_referrers()` only finds GC-aware containers. Pair with process or native measurements if traced bytes stay flat while memory grows. [Python `tracemalloc`](https://docs.python.org/3/library/tracemalloc.html) · [Python `gc`](https://docs.python.org/3/library/gc.html#gc.get_referrers) |
| Node/React | Node `process.memoryUsage()` gives `rss`, `heapUsed`, `external` and `arrayBuffers`. Use `node:v8` `writeHeapSnapshot()` to inspect JavaScript retainers. In a browser, compare Chrome DevTools heap snapshots and trace retainers for detached DOM nodes. | Node snapshots are isolate-specific and can pause the thread and require about twice the heap in memory. `arrayBuffers` is included in `external`. RSS growth with flat JS heap calls for process and native investigation before blaming the JS object graph. [Node process memory](https://nodejs.org/api/process.html#processmemoryusage) · [V8 snapshots](https://nodejs.org/api/v8.html#v8writeheapsnapshotfilenameoptions) · [Chrome heap snapshots](https://developer.chrome.com/docs/devtools/memory-problems/heap-snapshots) |

For descriptor, socket, child-process, thread and database-lease hypotheses, measure the specific resource. The [resource handles guide](../cross-cutting/11-resource-handles.md) gives OS and pool counters and explains their visibility.

## How to apply

1. **For a static pull-request gate**, pin the tool and rule configuration, check the exact files and target variants the job reaches, and require actionable diagnostics to fail the job. Inspect baselines, suppressions and CI status forwarding. A build command or uploaded report alone gives no enforcement evidence. [Clang analyzer integration](https://clang.llvm.org/docs/analyzer/user-docs/CommandLineUsage.html) · [Android lint baselines](https://developer.android.com/studio/write/lint#baseline)
2. **For a runtime pull-request gate**, assert a named lifecycle outcome in a reproducible test. Examples include an enabled sanitizer reporting an exercised leak, a LeakCanary assertion after the relevant destruction event, or an exact count of resources left open after teardown. Verify the gate rejects a deliberately broken, isolated fixture and accepts the clean version on that runner. [Clang LSan example](https://clang.llvm.org/docs/LeakSanitizer.html#usage) · [LeakCanary test ordering](https://square.github.io/leakcanary/ui-tests/#test-rule-chains) · [Leak testing and CI budgets](../cross-cutting/14-testing.md)
3. **For growth or unknown retention**, keep profiles and heap captures as diagnostic evidence. Select the measure first, then use a budget only after repeatability and variance are established. Record the runtime/OS, target, workload, teardown point and omitted paths or memory domains. [Leak signals and metrics](01-leak-signals.md) · [Leak testing and CI budgets](../cross-cutting/14-testing.md)

## Resources

- [Clang Static Analyzer checkers](https://clang.llvm.org/docs/analyzer/checkers.html) · [LeakSanitizer](https://clang.llvm.org/docs/LeakSanitizer.html) · [Xcode memory tools](https://developer.apple.com/documentation/xcode/gathering-information-about-memory-use)
- [LeakCanary internals](https://square.github.io/leakcanary/fundamentals-how-leakcanary-works/) · [Kotlin/Native memory manager](https://kotlinlang.org/docs/native-memory-manager.html) · [JDK 21 memory diagnostics](https://docs.oracle.com/en/java/javase/21/troubleshoot/troubleshooting-memory-leaks.html)
- [Python allocation tracing](https://docs.python.org/3/library/tracemalloc.html) · [Node heap snapshot workflow](https://nodejs.org/learn/diagnostics/memory/using-heap-snapshot) · [Chrome DevTools heap snapshots](https://developer.chrome.com/docs/devtools/memory-problems/heap-snapshots)

## Playbook checks

[ML-18](../playbook/15-static-audit.md#ml-18) · [ML-19](../playbook/15-static-audit.md#ml-19)
