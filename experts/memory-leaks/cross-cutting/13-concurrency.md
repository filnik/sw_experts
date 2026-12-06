# Concurrent Work and Cancellation

> **Category** · Cross-cutting | **Stack** · coroutine, event loop and callback runtimes | **Lifetime** · task, timer or subscription

## Profile

For each task, timer, subscription or callback source, identify the owner that establishes its lifetime, the event that ends it, the call that requests termination, and the observation that proves termination. A registration can keep its callback and captured objects live. A callback can start a second task with independent ownership. Trace both.

| Contract | What the owner checks |
|---|---|
| Kotlin coroutine | Use a parent scope that matches the feature lifetime. A structured scope waits for its children. For an explicitly stopped job, `cancelAndJoin` requests cancellation and waits for completion. Confirm suspension calls and loops cooperate and failure reporting fits the chosen scope. [Kotlin structured concurrency](https://kotlinlang.org/docs/coroutines-basics.html), [cancelAndJoin](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/cancel-and-join.html) |
| Swift Dispatch source | Cancellation stops future event handler invocations and allows a running handler to finish. A cancellation handler marks when it is safe to release an owned fd or Mach port. Trace work submitted by the event handler separately. [Apple Dispatch cancellation](https://developer.apple.com/documentation/dispatch/dispatchsourceprotocol/cancel()) |
| Python asyncio | A `TaskGroup` waits for its tasks and propagates child errors under its documented policy. It waits on normal exit, so an infinite child needs an explicit stop. `Task.cancel()` requests cooperative cancellation. Await completion and let `CancelledError` propagate from the worker after cleanup. [Python asyncio tasks](https://docs.python.org/3/library/asyncio-task.html#task-groups) |
| Node timer or subscription | Keep the timer handle for `clearInterval` or `clearTimeout`. `unref()` permits Node to exit while a timer is active. For listeners, retain the exact registered callback for removal. A callback that already started can have in-flight asynchronous work with its own cancellation and completion. [Node timers](https://nodejs.org/api/timers.html), [Node EventEmitter](https://nodejs.org/api/events.html#emitterremovelistenereventname-listener) |

## Leak patterns

**Bad ❌** A Python request starts a periodic poller using a service-wide registry. Returning from the request leaves the poller under the registry's ownership.

```python
async def handle_request():
    background_tasks.add(asyncio.create_task(poll_until_cancelled()))
    return await serve_request()
```

**Good ✅** A request that needs a poller ties it to a task group and explicitly stops the infinite child. The worker's own cleanup runs before the group exits.

```python
async def handle_request():
    async with asyncio.TaskGroup() as group:
        poller = group.create_task(poll_until_cancelled())
        try:
            return await serve_request()
        finally:
            poller.cancel()
```

The worker needs cancellation-aware await points and a `finally` block for any resource it acquires. A producer blocked in a synchronous API may need a separate wake-up or timeout provided by that API. [Python task cancellation](https://docs.python.org/3/library/asyncio-task.html#task-cancellation)

## Detection

### Static

- Read where work starts, where its handle is stored or transferred, and every normal, failure, cancellation, partial setup and replacement path. Lifecycle registration and its cleanup may live in different layers.
- Read the cancellation contract through the deepest wait. Look for an uncancellable blocking call, a loop that ignores its stop flag, a catch that suppresses cancellation, or a retry scheduled by an old callback after stop. Identify the point where work has actually ended and where failures are observed.
- Read concurrent replacement as a lifecycle transition. If old and new work share a resource, prove old work stops before replacement or that stale callbacks cannot use or mutate the new state. Trace any handoff to a longer-lived owner and bound that owner's outstanding work.


Count work waiting to *enter* serial execution as well as work currently running. A timer can append one closure per tick to a serial dispatch queue. Cancelling an old polling task can still leave it suspended in a non-cooperative read while each replacement starts another. Hold a read pending, issue a burst of refreshes and inspect the number of waiting jobs before and after the barrier. If the contract permits coalescing, a useful bound is one active read plus one pending refresh. [Dispatch queues](https://developer.apple.com/library/archive/documentation/General/Conceptual/ConcurrencyProgrammingGuide/OperationQueues/OperationQueues.html) · [Swift Task cancellation](https://developer.apple.com/documentation/swift/task/cancel())

### Dynamic

Pause work at a deterministic barrier, call stop, then release the barrier and wait to a defined deadline for completion. Repeat for initialization failure, cancellation while suspended, owner replacement and restart. At each drain count live registered timers, outstanding tasks and subscriptions. Verify stale callbacks cannot publish after the relevant stop boundary. For work that may finish later by design, record its new owner and verify that it drains within that owner's policy.

## How to apply

A connection reader owns an fd via a Dispatch source. Disconnect requests source cancellation and reports completion from its cancellation handler after closing the fd. A replacement reader can then take ownership of its own fd. Any separately launched parsing tasks must join or be fenced before publication. Test by blocking the event handler, requesting disconnect and checking that closure happens after the handler returns. [Apple Dispatch cancellation](https://developer.apple.com/documentation/dispatch/dispatchsourceprotocol/cancel())

## Resources

- [Resource release contracts](11-resource-handles.md), [Swift and Objective-C lifecycle](../languages/05-swift-objc.md), [Android coroutine lifetimes](../languages/06-kotlin-android.md)
- [Kotlin structured concurrency](https://kotlinlang.org/docs/coroutines-basics.html), [Apple Dispatch](https://developer.apple.com/documentation/dispatch/dispatchsourceprotocol/cancel()), [Python asyncio](https://docs.python.org/3/library/asyncio-task.html), [Node timers](https://nodejs.org/api/timers.html)

## Playbook checks

[ML-06](../playbook/15-static-audit.md#ml-06) · [ML-07](../playbook/15-static-audit.md#ml-07) · [ML-08](../playbook/15-static-audit.md#ml-08) · [ML-17](../playbook/15-static-audit.md#ml-17) · [ML-20](../playbook/15-static-audit.md#ml-20)
