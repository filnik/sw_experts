# Memory Leak Expert — resource index

Choose the question closest to the report. The [synthesis](../../synthesis/memory-leak-expert.md) maps investigation paths. The [decision matrix](../../synthesis/memory-leak-expert-decision-matrix.md) selects evidence from symptoms. For a source audit, start with the [playbook](playbook/15-static-audit.md).

| Topic | Question | Scope |
|---|---|---|
| 01 | [What grew after teardown?](foundations/01-leak-signals.md) | Heap reachability, RSS, footprint and handles |
| 02 | [Where did ownership end?](foundations/02-static-method.md) | Trace success, partial acquisition, retry, replacement and cancellation |
| 03 | [Which evidence can this tool produce?](foundations/03-tools.md) | Source analyzer, live count, retaining path or CI signal |
| 04 | [Who owns this pointer, descriptor or child?](languages/04-c-cpp.md) | C error exits, C++ RAII and Darwin resources |
| 05 | [Why does this controller or callback survive?](languages/05-swift-objc.md) | ARC, Foundation, SwiftUI, Core Foundation and IOKit |
| 06 | [Why is the previous Activity or view still reachable?](languages/06-kotlin-android.md) | Scope, view lifecycle, Flow and Compose effect disposal |
| 07 | [Why is the iOS host retained across the language boundary?](languages/07-kotlin-native.md) | Native GC, ARC, stable references, exported streams and Compose |
| 08 | [Why does each request or redeploy leave state?](languages/08-jvm-spring.md) | Pool threads, application roots, beans, listeners and resources |
| 09 | [What retains this instance, generator or task?](languages/09-python.md) | Method caches, cycles, native references, async shutdown |
| 10 | [Why does each request or mount leave a listener?](languages/10-js-ts.md) | Node streams, sockets and timers, React effects and detached DOM |
| 11 | [Which finite resource is still checked out?](cross-cutting/11-resource-handles.md) | Descriptors, sockets, threads, children, mappings and DB leases |
| 12 | [What bounds keys, values and backlog?](cross-cutting/12-growth.md) | Churn, window rate, queues, histories and log rotation |
| 13 | [Who stops and joins the work?](cross-cutting/13-concurrency.md) | Task trees, timers, subscriptions and replacement |
| 14 | [What would falsify the finding?](cross-cutting/14-testing.md) | Drained cycles, weak assertions, snapshots and CI budgets |
| 15 | [Can I audit this checkout without running it?](playbook/15-static-audit.md) | Ordered ML checks, verdicts and report template |
