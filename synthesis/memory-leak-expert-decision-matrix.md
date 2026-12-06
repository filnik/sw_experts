# Memory Leak Expert — decision matrix

Select one row, inspect its source discriminator, then open the linked topic. Use the [playbook](../experts/memory-leaks/playbook/15-static-audit.md) for a complete audit.

## Symptom to evidence

| What the user observes | First source question | Read | Dynamic discriminator |
|---|---|---|---|
| RSS grows slowly in a daemon | Which post-drain floor rises? Split heap, file-backed mappings and outstanding handles. | [01 leak-signals](../experts/memory-leaks/foundations/01-leak-signals.md) · [04 c-cpp](../experts/memory-leaks/languages/04-c-cpp.md) · [11 resource-handles](../experts/memory-leaks/cross-cutting/11-resource-handles.md) | Live allocations plus VM regions at equal work counts |
| FDs grow, heap steady | Walk accept/open through failed setup, timeout, transfer and reconnect. | [11 resource-handles](../experts/memory-leaks/cross-cutting/11-resource-handles.md) · [04 c-cpp](../experts/memory-leaks/languages/04-c-cpp.md) | Count numeric descriptors by type after each disconnect |
| Zombie process after a timeout | Trace successful spawn through the reap, including nonblocking polls and shutdown. | [04 c-cpp](../experts/memory-leaks/languages/04-c-cpp.md) · [11 resource-handles](../experts/memory-leaks/cross-cutting/11-resource-handles.md) | Count exited children of the test parent after it drains |
| Screen leaks after rotation | Find the old view or Activity in a root path. Check which lifecycle owns the collector. | [06 kotlin-android](../experts/memory-leaks/languages/06-kotlin-android.md) · [13 concurrency](../experts/memory-leaks/cross-cutting/13-concurrency.md) | LeakCanary trace for the destroyed instance |
| iOS controller survives closing a KMP screen | Trace host → Kotlin subscription → Swift closure → host and identify disposal across the bridge. | [07 kotlin-native](../experts/memory-leaks/languages/07-kotlin-native.md) · [05 swift-objc](../experts/memory-leaks/languages/05-swift-objc.md) | Weak host probe plus Native GC observations |
| A Swift panel gets more callbacks each time it opens | Trace token identity on replacement and removal. Inspect what the closure captures. | [05 swift-objc](../experts/memory-leaks/languages/05-swift-objc.md) · [13 concurrency](../experts/memory-leaks/cross-cutting/13-concurrency.md) | Callback multiplicity after close/reopen and an Xcode memory graph |
| Java heap climbs per request or redeploy | Find pool-thread values, singleton collections and old classloader roots. | [08 jvm-spring](../experts/memory-leaks/languages/08-jvm-spring.md) · [12 growth](../experts/memory-leaks/cross-cutting/12-growth.md) | Compare surviving classes and root paths after idle |
| Python service keeps model instances | Trace bound-method cache keys, pending tasks and generator consumers. | [09 python](../experts/memory-leaks/languages/09-python.md) · [13 concurrency](../experts/memory-leaks/cross-cutting/13-concurrency.md) | tracemalloc deltas and a backreference to a survivor |
| Node heap grows per request | Check server listeners, timer handles, per-request Map entries and disconnect cleanup. | [10 js-ts](../experts/memory-leaks/languages/10-js-ts.md) · [12 growth](../experts/memory-leaks/cross-cutting/12-growth.md) | Compare heap snapshot retainers after equal drained batches |
| React view accumulates detached nodes | Walk effect dependencies and cleanup with the exact listener identity. | [10 js-ts](../experts/memory-leaks/languages/10-js-ts.md) · [13 concurrency](../experts/memory-leaks/cross-cutting/13-concurrency.md) | Detached subtree retaining path after unmount |
| History or queue grows under constant traffic | Check distinct keys, value sizes, production rate, eviction trigger and slow consumer. | [12 growth](../experts/memory-leaks/cross-cutting/12-growth.md) · [14 testing](../experts/memory-leaks/cross-cutting/14-testing.md) | Record depth/bytes and drain before comparing |
| DB pool exhausted at steady heap | Trace checkout through transaction error, early return and cancellation. | [08 jvm-spring](../experts/memory-leaks/languages/08-jvm-spring.md) · [11 resource-handles](../experts/memory-leaks/cross-cutting/11-resource-handles.md) | Borrowed versus returned leases after rollback |

A flat heap during normal use can coexist with a backlog under stalled I/O. For “more refreshes after every toggle,” follow [ML-20](../experts/memory-leaks/playbook/15-static-audit.md#ml-20) and compare peak pending work with completed reads after drain.

## Tool choice by stack

| Topic | Static starting point | Runtime follow-up |
|---|---|---|
| [c-cpp](../experts/memory-leaks/languages/04-c-cpp.md) | Clang Static Analyzer with project macros | LSan on a supported build for lost native allocations, OS counters for fds/children |
| [swift-objc](../experts/memory-leaks/languages/05-swift-objc.md) | Read capture lists, registration contracts and paired teardown; Clang analyzes ObjC paths | Xcode Memory Graph for retaining paths, Instruments Allocations for live growth |
| [kotlin-android](../experts/memory-leaks/languages/06-kotlin-android.md) | Android lint and lifecycle-aware review; detekt with the project ruleset | LeakCanary for retained Android objects |
| [kotlin-native](../experts/memory-leaks/languages/07-kotlin-native.md) | Read exported APIs, wrapper ownership and disposal on both sides | Native heap statistics and Instruments for the Swift/ObjC side |
| [jvm-spring](../experts/memory-leaks/languages/08-jvm-spring.md) | Error Prone and SpotBugs with configured checks, bean and pool review | JFR samples to localize, heap dump for GC roots |
| [python](../experts/memory-leaks/languages/09-python.md) | Trace object ownership, context managers and task shutdown | tracemalloc snapshot diffs, objgraph for Python references |
| [js-ts](../experts/memory-leaks/languages/10-js-ts.md) | ESLint React Hooks dependency checks plus manual identity/abort review | Chrome DevTools/V8 snapshot for heap, Node process memory categories for external growth |

For tool support, blind spots and CI gates, see [the tooling guide](../experts/memory-leaks/foundations/03-tools.md) and [the testing guide](../experts/memory-leaks/cross-cutting/14-testing.md).
