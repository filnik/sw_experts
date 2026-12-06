# Python memory and resource leaks

> **Category** · Languages | **Stack** · Python, CPython extensions, asyncio | **Lifetime** · request, instance, task, stream, worker

## Profile

Start with what should end, such as a request, a task, or a stream. In a long-lived worker, a module global can outlive all three. Trace its keys, values, callbacks and suspended frames to the object or handle you expected to release. CPython's cyclic collector supplements reference counting and can collect unreachable cycles. A strong path from a live module, cache or task registry keeps its target reachable even during a full collection. Use the actual teardown boundary to judge excess retention. [Python data model](https://docs.python.org/3/reference/datamodel.html#objects-values-and-types) · [Python `gc`](https://docs.python.org/3/library/gc.html)

## Leak patterns

### A class-level method cache retains `self`

`lru_cache` retains keys and results until eviction or `cache_clear()`. An instance method includes `self` in the key. `maxsize` limits entries, while the size and lifetime of their object graphs depend on what each key and value references. `@cache` and `maxsize=None` have no size limit. [Python `functools`](https://docs.python.org/3/library/functools.html#functools.lru_cache)

**Bad ❌**

```python
from functools import lru_cache

class Report:
    def __init__(self, body):
        self.body = body

    @property
    @lru_cache(maxsize=128)
    def lines(self):
        return tuple(self.body.splitlines())
```

**Good ✅** Compute once on the instance when `body` stays fixed for that instance's lifetime. For parameterized methods, use a per-instance bounded cache or a shared bounded function keyed by the smallest immutable inputs and returning detached values. Check the cache value's graph as well as the key. [Python `cached_property`](https://docs.python.org/3/library/functools.html#functools.cached_property) · [Python FAQ on caching methods](https://docs.python.org/3/faq/programming.html#how-do-i-cache-method-calls)

```python
from functools import cached_property

class Report:
    def __init__(self, body):
        self.body = body

    @cached_property
    def lines(self):
        return tuple(self.body.splitlines())
```

### A module registry retains completed jobs

Trace `sys.modules` → module namespace → registry → job. The same path can run through a registered bound method to its instance or through a stored exception's traceback to frame locals. For data that should survive a request, specify a bound and invalidation policy as in [unbounded growth](../cross-cutting/12-growth.md). [Python `sys.modules`](https://docs.python.org/3/library/sys.html#sys.modules) · [Python data model](https://docs.python.org/3/reference/datamodel.html#special-read-only-attributes)

**Bad ❌** Each invocation inserts a distinct entry, even if running the job raises or is cancelled.

```python
active_jobs = {}

async def handle(job):
    active_jobs[object()] = job
    return await job.run()
```

**Good ✅** Use a unique token per invocation and remove it on every exit. The registry tracks live work. A separate admission limit bounds concurrent jobs if the service needs one.

```python
active_jobs = {}

async def handle(job):
    token = object()
    active_jobs[token] = job
    try:
        return await job.run()
    finally:
        del active_jobs[token]
```

### Finalizer registration keeps its own target alive

CPython 3.4 and later can collect isolated Python cycles with `__del__` under PEP 442. Inspect reachability, resurrection, disabled automatic GC and extension traversal. Extension instances with a legacy `tp_del` slot can still end up in `gc.garbage`. `__del__` timing is unsuitable for a request-scoped close, and a finalizer callback that captures its own target can make the target reachable for the worker's lifetime. [PEP 442](https://peps.python.org/pep-0442/) · [Python `gc.garbage`](https://docs.python.org/3/library/gc.html#gc.garbage) · [Python `__del__`](https://docs.python.org/3/reference/datamodel.html#object.__del__) · [Python `weakref.finalize`](https://docs.python.org/3/library/weakref.html#weakref.finalize)

**Bad ❌** `self.close` is a bound method that owns a strong reference to `self`. The finalizer retains it while waiting for `self` to disappear.

```python
from weakref import finalize

class Reader:
    def __init__(self, path):
        self.file = open(path, encoding="utf-8")
        finalize(self, self.close)

    def close(self):
        self.file.close()

def first_line(path):
    return Reader(path).file.readline()
```

**Good ✅** Give the file a lexical lifetime. If a finalizer is useful as a fallback for another resource, check that its callable and arguments have no path back to the target. For several acquisitions, register each cleanup as soon as its acquisition succeeds with `ExitStack` or `AsyncExitStack`. [Python file objects](https://docs.python.org/3/tutorial/inputoutput.html#reading-and-writing-files) · [Python `contextlib`](https://docs.python.org/3/library/contextlib.html#contextlib.ExitStack)

```python
def first_line(path):
    with open(path, encoding="utf-8") as file:
        return file.readline()
```

### A task outlives the request that started it

An unfinished task can retain coroutine locals and resources through its suspended work. A retained completed task can keep its result or failure. A background task needs a strong owner because the event loop's task tracking uses weak references. A service-wide owner also needs a completion path that removes finished tasks, observes failures and cancels and awaits outstanding tasks at shutdown. [Python asyncio tasks](https://docs.python.org/3/library/asyncio-task.html#creating-tasks) · [Python asyncio futures](https://docs.python.org/3/library/asyncio-future.html#asyncio.Future)

**Bad ❌** The module keeps every heartbeat task, and ending the connection leaves its heartbeat running.

```python
import asyncio

tasks = set()

async def serve(handle_requests, send_heartbeats):
    tasks.add(asyncio.create_task(send_heartbeats()))
    await handle_requests()
```

**Good ✅** The connection owns the task. On Python 3.11+, `TaskGroup` awaits its children at exit. Cancel an indefinite child at normal exit too. Put resource cleanup inside the child using `finally` or a context manager and propagate `CancelledError` if caught for cleanup. With an explicit task owner, `cancel()` requests cancellation and awaiting the task establishes completion. [Python task cancellation](https://docs.python.org/3/library/asyncio-task.html#task-cancellation) · [Python task groups](https://docs.python.org/3/library/asyncio-task.html#task-groups)

```python
import asyncio

async def serve(handle_requests, send_heartbeats):
    async with asyncio.TaskGroup() as group:
        heartbeat = group.create_task(send_heartbeats(), name="connection-heartbeat")
        try:
            await handle_requests()
        finally:
            heartbeat.cancel()
```

### An early return leaves an owned generator suspended

At `yield`, the generator keeps its local bindings. If they include a file or cursor, the handle can remain open while the generator is reachable. Follow ownership from acquisition to every consumer that may stop early. For a synchronous generator, `contextlib.closing()` calls `close()` on scope exit. For an async generator, `contextlib.aclosing()` (3.10+) awaits `aclose()` in the iteration context. [Python yield expressions](https://docs.python.org/3/reference/expressions.html#yield-expressions) · [Python `closing`](https://docs.python.org/3/library/contextlib.html#contextlib.closing) · [Python `aclosing`](https://docs.python.org/3/library/contextlib.html#contextlib.aclosing)

**Bad ❌** `first_event` owns closing the generator. Returning at the first event leaves its cleanup pending, for example when the caller still retains an alias.

```python
async def first_event(events):
    async for event in events:
        return event
    return None
```

**Good ✅** Finish generator cleanup as part of returning the first event. A borrowed generator belongs under its caller's cleanup scope.

```python
from contextlib import aclosing

async def first_event(events):
    async with aclosing(events) as stream:
        async for event in stream:
            return event
    return None
```

### A C extension loses an owned reference or hides a cycle

`PyUnicode_FromString()` gives the caller a new reference. `PyList_Append()` adds the list's own reference on success and the caller still owns its original reference on both paths. APIs that steal references have a different contract. Read the API documentation for the exact call, including failure, before classifying a missing `Py_DECREF()`. [CPython extension ownership](https://docs.python.org/3/extending/extending.html#ownership-rules) · [CPython `PyUnicode_FromString`](https://docs.python.org/3/c-api/unicode.html#c.PyUnicode_FromString) · [CPython `PyList_Append`](https://docs.python.org/3/c-api/list.html#c.PyList_Append)

**Bad ❌** The new reference is lost after the append attempt.

```c
static int append_name(PyObject *items, const char *name)
{
    PyObject *value = PyUnicode_FromString(name);
    if (value == NULL) {
        return -1;
    }
    return PyList_Append(items, value);
}
```

**Good ✅** Release the caller's reference after the append attempt.

```c
static int append_name(PyObject *items, const char *name)
{
    PyObject *value = PyUnicode_FromString(name);
    if (value == NULL) {
        return -1;
    }
    int result = PyList_Append(items, value);
    Py_DECREF(value);
    return result;
}
```

For GC-aware types, check `Py_TPFLAGS_HAVE_GC`, `tp_traverse` over owned references that can participate in cycles, and `tp_clear` for mutable containers. Review tracking, untracking and `tp_dealloc` in the type's allocation and destruction path. For module state, follow `m_traverse`, `m_clear` and `m_free` to release its references, including deallocation paths that skip `m_clear`. Match native buffer allocations to the allocator that frees them. [CPython GC support](https://docs.python.org/3/c-api/gcsupport.html) · [CPython module state](https://docs.python.org/3/c-api/module.html#c.PyModuleDef) · [CPython allocator domains](https://docs.python.org/3/c-api/memory.html#allocator-domains)

## Detection

### Static

Find candidate declarations and call sites with the queries below. Trace the surviving owner back from each retained instance or handle. Inspect both cache keys and values, task submitters and shutdown, and every generator consumer that breaks, returns, raises or is cancelled. In extensions, map each API-returned reference to its ownership rule before following success, failure and transfer.

### Dynamic

- Start `tracemalloc` early with `python -X tracemalloc=25 ...` or `tracemalloc.start(25)`. Compare allocation snapshots after equivalent teardown points using `after.compare_to(before, "traceback")`. Positive `size_diff` or `count_diff` repeated at the same allocation site identifies where retained blocks were allocated. Find the retaining path separately. Plain native `malloc()` allocations need native profiling or extension instrumentation such as `PyTraceMalloc_Track()` and `PyTraceMalloc_Untrack()`. [Python `tracemalloc`](https://docs.python.org/3/library/tracemalloc.html) · [CPython tracing API](https://docs.python.org/3/c-api/memory.html#tracemalloc-c-api)
- Use `gc.collect()` in a focused diagnostic to see if an unreachable cycle is reclaimed, then `gc.get_referrers()` or `objgraph.find_backref_chain(obj, objgraph.is_proper_module)` to look for remaining roots. Inspector locals can retain the object. These methods depend on GC-visible references. `gc.DEBUG_LEAK` enables `DEBUG_SAVEALL`, which puts unreachable objects into `gc.garbage` for inspection and can itself cause retention. [Python `gc`](https://docs.python.org/3/library/gc.html#gc.get_referrers) · [objgraph backreferences](https://mg.pov.lt/objgraph/#memory-leak-example)
- After closing a connection on a live loop, sample `asyncio.all_tasks()` and inspect the names and `get_stack()` of surviving tasks. Separately count any completed tasks held in an application registry. For generators and other handle owners, assert that the close callback ran at the boundary, and use [resource handles](../cross-cutting/11-resource-handles.md) if you need OS-level evidence. [Python task introspection](https://docs.python.org/3/library/asyncio-task.html#introspection) · [Python `Task.get_stack`](https://docs.python.org/3/library/asyncio-task.html#asyncio.Task.get_stack)

## How to apply

For the method cache above, create one `Report`, evaluate `report.lines`, store a `weakref.ref(report)` and drop the strong local. In an isolated test, the weak reference still resolves after `gc.collect()` with the method cache. `Report.lines.fget.cache_info().currsize` shows the entry, and `Report.lines.fget.cache_clear()` removes the cache's edge. With the per-instance property the reference is dead after collection, assuming the test holds no other strong reference to the instance. Apply the same decision rule elsewhere by identifying the owner that survives teardown, removing its edge or releasing the resource, and verifying the corresponding observable changes. [Python weak references](https://docs.python.org/3/library/weakref.html#weakref.ref) · [Python cache instrumentation](https://docs.python.org/3/library/functools.html#functools.lru_cache) · [General leak test protocol](../cross-cutting/14-testing.md)

## Resources

- Core lifetime rules in [Python's data model](https://docs.python.org/3/reference/datamodel.html), [PEP 442](https://peps.python.org/pep-0442/) and [`gc`](https://docs.python.org/3/library/gc.html).
- Ownership boundaries in [`functools`](https://docs.python.org/3/library/functools.html), [`asyncio` tasks](https://docs.python.org/3/library/asyncio-task.html) and [`contextlib`](https://docs.python.org/3/library/contextlib.html).
- Extension contracts in [CPython reference counting](https://docs.python.org/3/c-api/refcounting.html) and [cyclic GC support](https://docs.python.org/3/c-api/gcsupport.html).
- Allocation and reference evidence in [`tracemalloc`](https://docs.python.org/3/library/tracemalloc.html) and [objgraph](https://mg.pov.lt/objgraph/objgraph.html#objgraph.find_backref_chain).

## Playbook checks

[ML-04](../playbook/15-static-audit.md#ml-04) · [ML-08](../playbook/15-static-audit.md#ml-08) · [ML-11](../playbook/15-static-audit.md#ml-11) · [ML-13](../playbook/15-static-audit.md#ml-13) · [ML-15](../playbook/15-static-audit.md#ml-15)
