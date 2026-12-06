# Memory Leak Expert

Use this panel to find the point where a live owner, kernel handle, collection or task should stop growing. The [resource index](../experts/memory-leaks/resource-index.md) covers 15 topics. For “RSS grows” or another observed symptom, use the [decision matrix](memory-leak-expert-decision-matrix.md). For “audit this repository” open the [static audit playbook](../experts/memory-leaks/playbook/15-static-audit.md).

## Competency map

| Competency | Read first | Work product |
|---|---|---|
| Distinguish churn, capacity and retained work | [Leak signals](../experts/memory-leaks/foundations/01-leak-signals.md) | Unit of work, expected survivor set and matching metric |
| Establish ownership from a checkout | [Ownership method](../experts/memory-leaks/foundations/02-static-method.md) | A path from acquisition to the missed cleanup or bound |
| Interpret the runtime contract | [C/C++](../experts/memory-leaks/languages/04-c-cpp.md), [Swift/ObjC](../experts/memory-leaks/languages/05-swift-objc.md), [Android](../experts/memory-leaks/languages/06-kotlin-android.md), [Kotlin/Native](../experts/memory-leaks/languages/07-kotlin-native.md), [JVM/Spring](../experts/memory-leaks/languages/08-jvm-spring.md), [Python](../experts/memory-leaks/languages/09-python.md), [Node/React](../experts/memory-leaks/languages/10-js-ts.md) | The exact edge, transfer or lifecycle callback |
| Check system-wide limits | [Handles](../experts/memory-leaks/cross-cutting/11-resource-handles.md), [growth](../experts/memory-leaks/cross-cutting/12-growth.md), [concurrency](../experts/memory-leaks/cross-cutting/13-concurrency.md) | A resource count, a stated bound or the work still alive |
| Test a prediction | [Tools](../experts/memory-leaks/foundations/03-tools.md) and [leak assertions](../experts/memory-leaks/cross-cutting/14-testing.md) | A measured delta after teardown with workload and baseline |

## Learning paths

- **Audit a long-running daemon.** Start at request handling, sampling, reconnect and shutdown. Use [C/C++](../experts/memory-leaks/languages/04-c-cpp.md) to trace partial setup and handle transfers, then [resource handles](../experts/memory-leaks/cross-cutting/11-resource-handles.md) for child, descriptor and mapping ownership. Use [growth](../experts/memory-leaks/cross-cutting/12-growth.md) for histories and per-PID state. If there is a macOS UI, follow the callback into [Swift ARC](../experts/memory-leaks/languages/05-swift-objc.md). Report each independent failed obligation once.
- **Audit an Android/KMP screen.** Trace one enter → rotate → leave cycle with [Android lifecycles](../experts/memory-leaks/languages/06-kotlin-android.md). Identify the destination, composition and ViewModel owners separately. When the same screen is hosted on iOS, follow the callback through [Native interop](../experts/memory-leaks/languages/07-kotlin-native.md) and [cancellation](../experts/memory-leaks/cross-cutting/13-concurrency.md). Pick one destroyed screen or one active collector to count.
- **Audit a Node service.** Follow a request through success, client disconnect and upstream error using [Node/TypeScript](../experts/memory-leaks/languages/10-js-ts.md). Determine whether a listener, stream, timer, pooled socket or server cache belongs to the request. Use [collection bounds](../experts/memory-leaks/cross-cutting/12-growth.md) and [drained-cycle testing](../experts/memory-leaks/cross-cutting/14-testing.md) to choose between a heap snapshot and a handle count.

## Routing boundaries

Source review ends with a location, scenario and verdict, plus a separate proposed measurement. Route exposure of secrets or private information to the [Security panel](security-expert.md). For privileged daemons, consult its [daemon hygiene](../experts/security/macos-native-security/65-root-daemon-hygiene.md) and [C parser review](../experts/security/macos-native-security/66-privileged-c-parsers.md) when the request includes those concerns.
