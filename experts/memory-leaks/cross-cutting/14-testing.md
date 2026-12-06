# Leak Regression Tests

> **Category** · Cross-cutting | **Stack** · native, Android, Python and JavaScript | **Lifetime** · repeatable work and teardown

## Profile

A leak regression test exercises a lifetime boundary and samples what survives. Use a direct assertion for an object, handle, registered callback or lease that must be gone. Use a memory trend when reclamation, allocator behavior or intended caching make exact byte equality inappropriate. Choose the observable from the ownership hypothesis. [Leak signals and baselines](../foundations/01-leak-signals.md)

## Leak patterns

**Bad ❌** A test checks an owner is alive before its lifetime ends.

```swift
func testSession() {
    let subject = Session()
    subject.start()
    XCTAssertNotNil(subject)
    subject.stop()
}
```

**Good ✅** For an owner with synchronous teardown, exercise stop, drop the last test reference, and assert deallocation through a weak capture. `Session` represents the production type under test.

```swift
func testSessionDeallocatesAfterStop() {
    var subject: Session? = Session()
    addTeardownBlock { [weak subject] in
        XCTAssertNil(subject)
    }

    subject?.start()
    subject?.stop()
    subject = nil
}
```

For asynchronous teardown, await the production completion signal before dropping references. Release other fixture-owned references and drain relevant autorelease pools or queues before checking. Check teardown ordering if multiple fixture cleanup blocks are registered. [XCTest teardown](https://developer.apple.com/documentation/xctest/set-up-and-tear-down-state-in-your-tests)

## Detection

### Static

Read the fixture, workload, teardown and assertion in that order. Verify that iterations exercise acquisition, failure and release in the same process, and that fixture references are gone before measuring. Identify the exact checkpoint, metric, threshold and CI job that supplies a failing assertion. A test that restarts between iterations can conceal accumulation during the process lifetime.

### Dynamic

1. **Warm up.** Pin the fixture seed, workload mix, process configuration, runtime and runner class. Bring intended pools, caches and initialization to the expected working state. Sample a baseline at quiescence. Run a no-work control for comparable elapsed time when background growth is plausible.
2. **Load.** Exercise equal batches of the suspected operation at fixed concurrency. Include controlled error, timeout and replacement batches as relevant. Record completed operations, peak use, and current resource or live-byte counts.
3. **Drain.** Stop new admissions and await documented completion conditions such as zero pending jobs, settled tasks or returned leases, with a deadline. Use the same cleanup and measurement policy after every batch, including any explicit GC used by the fixture. A drain timeout is its own useful failure.
4. **Compare.** Check several post-drain values against the warm baseline. A repeatable rise with operation count supports the retention hypothesis. A higher load peak followed by stable drained values supports transient pressure or a bounded warm-up. Inspect a surviving owner or unmatched handle to attribute the rise. [Node heap snapshot comparison workflow](https://nodejs.org/learn/diagnostics/memory/using-heap-snapshot), [resource counts](11-resource-handles.md)

| Target | Measure and witness |
|---|---|
| Destroyed Android owner | In an isolated instrumentation test with LeakCanary installed, destroy the activity or fragment before `LeakAssertions.assertNoLeaks()`. With `DetectLeaksAfterTestSuccess`, check rule order around `ActivityScenarioRule`. Keep the retaining reference path for diagnosis. [LeakCanary UI tests](https://square.github.io/leakcanary/ui-tests/) |
| Python allocation growth | Start `tracemalloc` before baseline, and keep tracing settings fixed. Compare each drained snapshot with `after.compare_to(before, "traceback")`. Track positive size and count deltas at the suspect traceback, and account for corresponding frees and tracing overhead. Observe native or handle growth with a separate metric if it falls outside tracing. [Python tracemalloc](https://docs.python.org/3/library/tracemalloc.html) |
| Node or browser retaining paths | Take a snapshot before and after identical work-and-drain checkpoints and use the DevTools Comparison view. Inspect surviving instance counts, retained size and paths to roots. For Node, `node:v8` `writeHeapSnapshot` captures the current V8 isolate and can block or consume substantial extra memory. Capture in an isolated fixture with headroom. [Node V8 snapshots](https://nodejs.org/api/v8.html#v8writeheapsnapshotfilenameoptions), [Chrome heap snapshots](https://developer.chrome.com/docs/devtools/memory-problems/heap-snapshots/) |

## How to apply

For a service suspected of leaving sockets open on failed requests, warm its connection pool, then run five equal batches of injected failures using one fixture process. After each batch, wait for the fixture's known healthy idle conditions and assert that owned socket counts are back within the verified pool and infrastructure allowance. Record errors, post-drain counts, workload parameters and the surviving handle type on failure.

In CI, prefer exact lifecycle checks when the resource has a deterministic endpoint. For noisy byte metrics, record reference-run variance across several fresh processes on the same runner class. Choose an absolute post-drain budget and a maximum allowed increase per completed operation that reflect the product budget and measured variance. Keep the fixture version, workload, warm-up, batch count, drain deadline, threshold and retry rule fixed and publish the time series on failure. Use a longer isolated soak when a relevant growth rate falls below a short run's resolution.

## Resources

- [Tool selection](../foundations/03-tools.md), [Accounting for growth](12-growth.md)
- [XCTest teardown](https://developer.apple.com/documentation/xctest/set-up-and-tear-down-state-in-your-tests), [LeakCanary UI tests](https://square.github.io/leakcanary/ui-tests/), [tracemalloc](https://docs.python.org/3/library/tracemalloc.html), [Node heap snapshot workflow](https://nodejs.org/learn/diagnostics/memory/using-heap-snapshot)

## Playbook checks

[ML-18](../playbook/15-static-audit.md#ml-18)
