# JavaScript, TypeScript, Node.js and React leaks

> **Category** · Languages | **Stack** · JavaScript, TypeScript, browser, React, Node.js | **Lifetime** · request, effect synchronization, connection, process

## Profile

A short-lived object stays alive while a reachable owner retains it. Trace the concrete edge. A process-wide emitter can retain a request through a listener closure. A window listener can retain a screen through a detached DOM node. A module-level `Map` can retain finished operations through its entries. A stream or socket can also outlive its consumer and hold buffers or an OS handle. [Chrome heap snapshot retainers](https://developer.chrome.com/docs/devtools/memory-problems/heap-snapshots) · [Node.js streams](https://nodejs.org/api/stream.html) · [ECMAScript keyed collections](https://tc39.es/ecma262/multipage/keyed-collections.html)

| Lifetime | End to prove | Edge or handle to follow |
|---|---|---|
| React effect synchronization | Dependency replacement or unmount | Listener, observer, scheduled callback, subscription, request |
| Node.js request | Success, failure, cancellation or deadline | Request-scoped callback on a shared emitter, timer, registry entry, response body |
| Socket or stream | EOF, early exit, peer disconnect, failure or explicit transfer | Owned stream, reader lock, socket, queued writes, connection-level callback |

Start with the lifetime promised by the caller. A shared connection pool or a single application listener may intentionally persist across requests. For an idle connection, check pool ownership. For an idle request, check that its state and subscriptions were released. Node HTTP keep-alive can reuse a socket across multiple `IncomingMessage` objects. [Node.js HTTP `IncomingMessage`](https://nodejs.org/api/http.html#class-httpincomingmessage)

## Leak patterns

### Longer-lived listeners capture shorter-lived state

**Bad ❌** Every call registers a different closure on a process-wide emitter and leaves the closure there when the request settles.

```js
async function handleRequest(bus, context, signal) {
  bus.on('update', update => context.record(update));
  return runRequest(context, signal);
}
```

**Good ✅** Pair every addition with removal using the same emitter, event and callback. Here `runRequest` must settle on request cancellation as well as success and failure.

```js
async function handleRequest(bus, context, signal) {
  signal.throwIfAborted();
  const onUpdate = update => context.record(update);
  bus.on('update', onUpdate);
  try {
    return await runRequest(context, signal);
  } finally {
    bus.off('update', onUpdate);
  }
}
```

`EventEmitter` allows duplicate registrations and one `off()` removes one instance. An emitter's `once()` registration still needs a cancellation path when the event may never fire. For a one-event await in Node, `events.once(emitter, name, { signal })` accepts cancellation. A `MaxListenersExceededWarning` points to a registration site or unexpected concurrency. It is a warning threshold and registration continues. [Node.js events](https://nodejs.org/api/events.html)

### React effects leave timers and detached DOM reachable

**Bad ❌** Removing the node at unmount leaves a window listener and an interval closing over the node. Calling `removeEventListener('resize', () => redraw(panel), true)` would use a fresh function and leave the original listener installed.

```js
useEffect(() => {
  window.addEventListener('resize', () => redraw(panel), true);
  window.setInterval(() => redraw(panel), 1000);
}, [panel, redraw]);
```

**Good ✅** The effect closes over the identities it acquired. React invokes cleanup for the old dependencies before setup for the new dependencies, and again for the last setup at unmount.

```js
useEffect(() => {
  const onResize = () => redraw(panel);
  window.addEventListener('resize', onResize, true);
  const timer = window.setInterval(onResize, 1000);
  return () => {
    window.removeEventListener('resize', onResize, true);
    window.clearInterval(timer);
  };
}, [panel, redraw]);
```

For DOM removal, match the target, event type, callback object and capture flag. A listener registered with `{ signal }` is removed on abort. Cancel timeout, interval or animation-frame work using the handle from that setup. An interval clear stops future ticks. If a tick has already started I/O or can schedule its successor after an `await`, trace cancellation into the work and guard the reschedule. In Node.js, `timeout.unref()` only changes whether the active timer keeps the process alive. Clear the timer to cancel it. [DOM `EventTarget`](https://dom.spec.whatwg.org/#interface-eventtarget) · [HTML timers](https://html.spec.whatwg.org/multipage/timers-and-user-prompts.html#timers) · [HTML animation frames](https://html.spec.whatwg.org/multipage/imagebitmap-and-animations.html#animation-frames) · [Node.js timers](https://nodejs.org/api/timers.html) · [React `useEffect`](https://react.dev/reference/react/useEffect)

Follow detached nodes through refs, shared observers, widgets and registries as well as listeners. For a widget and DOM element that become unreachable together, React documents an example where GC suffices. For a long-lived observer, verify `unobserve()` or owner-wide `disconnect()` as appropriate. For a blob URL, find the `URL.revokeObjectURL()` after its last consumer. [React widget example](https://react.dev/reference/react/useEffect#controlling-a-non-react-widget) · [Chrome detached DOM diagnostics](https://developer.chrome.com/docs/devtools/memory-problems#discover_detached_dom_tree_memory_leaks_with_heap_snapshots) · [Resize Observer lifetime](https://www.w3.org/TR/resize-observer/#lifetime) · [Intersection Observer lifetime](https://w3c.github.io/IntersectionObserver/#lifetime) · [File API blob URL lifetime](https://w3c.github.io/FileAPI/#lifeTime)

### Cancellation stops at a wrapper or misses a late handle

**Bad ❌** Changing `url` or unmounting prevents stale state updates, while `fetch` and body consumption can still run to completion. The stale-update guard alone establishes no persistent leak. Check whether requests or their retained state accumulate.

```js
useEffect(() => {
  let ignore = false;
  void (async () => {
    try {
      const response = await fetch(url);
      if (!response.ok) {
        await response.body?.cancel();
        throw new Error(`HTTP ${response.status}`);
      }
      const data = await response.json();
      if (!ignore) setData(data);
    } catch (error) {
      if (!ignore) setError(error);
    }
  })();
  return () => { ignore = true; };
}, [url]);
```

**Good ✅** Each effect setup owns a fresh controller. Its signal reaches `fetch`, and the continuation checks cancellation before committing a result.

```js
useEffect(() => {
  const controller = new AbortController();
  const { signal } = controller;
  void (async () => {
    try {
      const response = await fetch(url, { signal });
      if (!response.ok) {
        await response.body?.cancel();
        throw new Error(`HTTP ${response.status}`);
      }
      const data = await response.json();
      if (!signal.aborted) setData(data);
    } catch (error) {
      if (!signal.aborted) setError(error);
    }
  })();
  return () => controller.abort();
}, [url]);
```

These setters are from `useState`. For an asynchronously acquired subscription, cleanup can run before a handle arrives. Mark the setup disposed synchronously and release a handle that resolves after disposal as well as a handle already stored at cleanup. If teardown itself is asynchronous, handle its rejection and check whether the next setup can safely overlap it. Follow the signal across request helpers, SDK adapters, retries and stream readers. If adding a Node abort listener to a long-lived signal, dispose the result of `events.addAbortListener()` when the operation settles, including normal completion. [React fetch example](https://react.dev/reference/react/useEffect#fetching-data-with-effects) · [Fetch abort algorithm](https://fetch.spec.whatwg.org/#abort-fetch) · [Node.js `events.addAbortListener()`](https://nodejs.org/api/events.html#eventsaddabortlistenersignal-listener)

### A shared `Map` outlives each entry's owner

**Bad ❌** A completed operation's state remains in a module-level registry. The key is unique on each call.

```js
const inFlight = new Map();

async function run(state, signal) {
  const operation = Symbol();
  inFlight.set(operation, state);
  return perform(state, signal);
}
```

**Good ✅** Delete the exact entry after the asynchronous operation settles. Confirm that `perform` observes the cancellation policy and settles when the request lifetime ends.

```js
const inFlight = new Map();

async function run(state, signal) {
  const operation = Symbol();
  inFlight.set(operation, state);
  try {
    return await perform(state, signal);
  } finally {
    inFlight.delete(operation);
  }
}
```

For reused keys, verify that an old operation cannot delete a newer entry. A `WeakMap` suits metadata tied to the reachability of an object key. If that key is still reachable elsewhere, the metadata stays reachable through the map. A `WeakMap` offers neither deterministic disposal nor an enumerable size. For cache cardinality and byte limits, see [Unbounded growth](../cross-cutting/12-growth.md). [ECMAScript `Map` and `WeakMap`](https://tc39.es/ecma262/multipage/keyed-collections.html)

### Streams and sockets outlive their consumer

**Bad ❌** A source error in a Node `pipe()` chain can leave a writable open. The callback below reports the source error and leaves destination cleanup unowned.

```js
function transfer(source, destination, reportError) {
  source.on('error', reportError);
  source.pipe(destination);
}
```

**Good ✅** Transfer two fresh, operation-owned streams to `pipeline()` and await its terminal result. The caller handles rejection and aborts the signal when the operation ends early.

```js
import { pipeline } from 'node:stream/promises';

async function transfer(source, destination, signal) {
  await pipeline(source, destination, { signal });
}
```

Trace acquisition first. If opening the second stream fails before `pipeline()` receives the first, the caller still owns the first. `pipeline()` can destroy its participants on failure or abort, so check the contract before passing a shared transport or an HTTP stream whose socket still needs to send a response. Avoid reusing a failed pipeline's stream stages without accounting for listeners the pipeline can leave attached. Promise-based `finished(stream, { cleanup: true })` releases its observation listeners when appropriate for the stream's error-handling contract. Aborting `finished()` stops the wait and leaves the stream running. [Node.js stream promises API](https://nodejs.org/api/stream.html#streams-promises-api) · [Node.js `stream.pipeline()`](https://nodejs.org/api/stream.html#streampipelinesource-transforms-destination-callback) · [Node.js `stream.finished()`](https://nodejs.org/api/stream.html#streamfinishedstream-options-callback)

With a WHATWG reader, the consumer owns the lock until `releaseLock()`. If that consumer also owns a readable it abandons early, use `reader.cancel()` while holding the lock and release it even if cancellation rejects. A `net.Socket` idle timeout emits a notification. Its owner still decides whether to finish writes with `end()` or force teardown with `destroy()`, and observes terminal `close`. Review retry timers and listeners on a separate owner when replacing a connection. [WHATWG reader](https://streams.spec.whatwg.org/#default-reader-class) · [Node.js `net.Socket`](https://nodejs.org/api/net.html#class-netsocket)

## Detection

### Static

1. Select the failing lifetime. Start at the route handler, component/custom effect hook, or connection factory and follow production callers and wrappers. Record the expected end, the longer-lived owner, and the retained value or open handle.
2. Read registration and cleanup together. Resolve callback and timer identity, the old effect's dependency values, and which terminal paths invoke cleanup. Follow acquisition that finishes after teardown, repeated subscriptions on retry, short reads and disconnects. Check whether cancellation actually reaches the last operation.
3. Use `react-hooks/exhaustive-deps` to find missing reactive inputs and stale captures. Configure custom effect hooks with `settings.react-hooks.additionalEffectHooks` on `eslint-plugin-react-hooks` 6.1.1 or later. A clean lint result leaves disposer identity, handle races and SDK cancellation to source review. [React Hooks `exhaustive-deps`](https://react.dev/reference/eslint-plugin-react-hooks/lints/exhaustive-deps)

### Dynamic

- **Browser and React.** Warm the same build and route, capture a baseline, repeat mount → dependency change → unmount, then capture at the same idle state. In Chrome DevTools Memory, compare heap snapshots, filter for `Detached` and inspect Retainers to find the owning window listener, context, ref or map. Repeat a second batch to distinguish stable retention from growth. Avoid inspecting candidate objects in the console during the run, since DevTools can itself retain them. With Strict Mode at the root, React development builds add a setup → cleanup → setup stress cycle. Recheck repeated real transitions as well. [Chrome memory problems](https://developer.chrome.com/docs/devtools/memory-problems) · [Chrome heap snapshots](https://developer.chrome.com/docs/devtools/memory-problems/heap-snapshots) · [React `useEffect`](https://react.dev/reference/react/useEffect)
- **Node heap and buffers.** Sample `process.memoryUsage()` at the same idle boundary after repeated request or connection batches. Compare `heapUsed`, `rss`, `external` and `arrayBuffers`. V8 heap measures and RSS have different scope, and `arrayBuffers` is included in `external`. For rising retained JS objects, capture and compare snapshots from the affected isolate using the Node Inspector or `node:v8` `writeHeapSnapshot()`. Use a disposable process with memory headroom. Snapshot generation blocks its thread, can roughly double heap use and captures application objects. The main thread's snapshot excludes worker isolates. [Node.js process memory usage](https://nodejs.org/api/process.html#processmemoryusage) · [Node.js snapshot procedure](https://nodejs.org/learn/diagnostics/memory/using-heap-snapshot) · [Node.js `writeHeapSnapshot()`](https://nodejs.org/api/v8.html#v8writeheapsnapshotfilenameoptions)
- **Node resources.** Measure `emitter.listenerCount(eventName)` before and after each batch, and use `node --trace-warnings` in the test process for unexpected listener warnings. For an exit hang, `process.getActiveResourcesInfo()` reports types keeping the event loop alive and can omit unref'd resources. Instrument actual owned transfers and sockets through terminal `close` and corroborate open handle counts by following [Resource handles](../cross-cutting/11-resource-handles.md). A stable heap can coexist with growing resource counts. [Node.js events](https://nodejs.org/api/events.html) · [Node.js active resources](https://nodejs.org/api/process.html#processgetactiveresourcesinfo) · [Node.js timers](https://nodejs.org/api/timers.html#timeoutunref)

## How to apply

For a tab that grows when switching rooms, choose the dependency change as the teardown boundary. Follow `roomId` into the effect's connection, then follow each listener, timer and in-flight response. Suppose the effect registers a `window` listener that closes over room A's root element, then removes a newly constructed lambda during cleanup. The expected retaining path is `Window` → registered handler → captured room A element. After two equal batches of switches, compare snapshots at the same returned room and inspect the old elements' Retainers. Then compare a change that removes the original callback. The source path establishes the teardown bug. The retained object count and path establish the measured impact. [DOM `EventTarget`](https://dom.spec.whatwg.org/#interface-eventtarget) · [Chrome heap comparison](https://developer.chrome.com/docs/devtools/memory-problems/heap-snapshots#comparison_view)

For a Node service growing per request, choose one repeatable route and inject a normal completion, a failure and an early client disconnect. Record the handler's release edge for each path. If counts return to baseline for the emitter but owned sockets keep accumulating, trace the socket owner and its timeout/close path. For a full measurement protocol, see [Testing for leaks](../cross-cutting/14-testing.md).

## Resources

- [React effect lifecycle](https://react.dev/learn/lifecycle-of-reactive-effects) · [ESLint React Hooks `exhaustive-deps`](https://react.dev/reference/eslint-plugin-react-hooks/lints/exhaustive-deps)
- [Node.js events](https://nodejs.org/api/events.html) · [timers](https://nodejs.org/api/timers.html) · [streams](https://nodejs.org/api/stream.html) · [sockets](https://nodejs.org/api/net.html)
- [Node.js heap snapshots](https://nodejs.org/learn/diagnostics/memory/using-heap-snapshot) · [Chrome DevTools memory problems](https://developer.chrome.com/docs/devtools/memory-problems)
- [DOM event target](https://dom.spec.whatwg.org/#interface-eventtarget) · [Fetch](https://fetch.spec.whatwg.org/) · [WHATWG Streams](https://streams.spec.whatwg.org/) · [ECMAScript keyed collections](https://tc39.es/ecma262/multipage/keyed-collections.html)

## Playbook checks

[ML-06](../playbook/15-static-audit.md#ml-06) · [ML-07](../playbook/15-static-audit.md#ml-07) · [ML-08](../playbook/15-static-audit.md#ml-08) · [ML-11](../playbook/15-static-audit.md#ml-11) · [ML-12](../playbook/15-static-audit.md#ml-12) · [ML-16](../playbook/15-static-audit.md#ml-16)
