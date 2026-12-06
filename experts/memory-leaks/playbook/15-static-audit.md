# Static audit for memory and resource leaks

> **Category** · Playbook | **Stack** · Native, mobile, JVM, Python, JS/TS | **Lifetime** · Checkout to findings report

## Profile

A reviewer can establish that a source path loses ownership, that a bound is enforced, or that a contract is missing. Runtime frequency and impact require separate evidence. Each ML number identifies one obligation. Use a finding suffix (for example ML-04.a) when independent owners fail the same check.

## Leak patterns

**Bad ❌** A dispatcher overwrites the only unsubscribe handle on a second start.

~~~js
function start() {
  stop = bus.subscribe(receive)
}
~~~

**Good ✅** A replaceable owner stops the previous subscription before changing its handle. The caller also runs close when this owner leaves scope. This example assumes subscribe returns the unsubscribe function.

~~~js
let stop
function close() {
  stop?.()
  stop = undefined
}
function start() {
  close()
  stop = bus.subscribe(receive)
}
~~~

## Detection

### Static

Read the API contract, the production entry point and every terminal edge. A match locates a decision. A missing match requires checking aliases, wrappers, generated bindings, overloads and conditional compilation. The [method](../foundations/02-static-method.md) contains a sample ownership ledger.

### Dynamic

Each check gives one discriminating experiment. Run it only within a separately authorized runtime scope. Use a controlled test target, record workload and owner counts, and distinguish a measured increase from a source prediction. [Testing guide](../cross-cutting/14-testing.md)

## How to apply

### How to run

1. **Freeze the scope.** Record revision, working-tree changes and production target. On a moving checkout identify exact file versions. Start at the daemon loop, service route, screen factory or platform adapter. Inventory source files with `rg --files "$SCOPE"` after setting SCOPE to a real source directory. Use one module at a time. Include native glue, teardown and platform variants. State excluded directories and dependencies.
2. **Trace in order.** On native code start with ML-01–05. For a screen or subscription use ML-06–10 and ML-17. For every service check ML-11–12 and the applicable runtime rows ML-13–16. At every periodic producer or replacement, hold the consumer stalled and apply ML-20. Review regression evidence and the claimed CI gate with ML-18–19. Look for project wrapper names inside the first matches, then search for those names literally and follow callers. Start/end tables and release APIs are as important as acquisition sites.
3. **Run the candidate commands** in a POSIX-style shell with ripgrep's default regex engine. Set `SCOPE=.` only for a small already-selected source root. Large trees need explicit module paths. Globs limit languages, ignore rules may omit generated/hidden files. Inspect those selectively when they implement ownership. Exit 0 means hits, 1 means no hits, 2 means the search failed. Record the path, result and next file to read. [ripgrep guide](https://github.com/BurntSushi/ripgrep/blob/master/GUIDE.md) · [ripgrep manual](https://manpages.debian.org/unstable/ripgrep/rg.1.en.html)
4. **Decide each instance.** PASS requires an identified release, transfer, contract or bound. FAIL requires a specific feasible path, owner and violated lifetime. OPEN names missing evidence and a test that can decide it. N/A requires a scope reason. Use one finding per root cause and cross-reference overlapping checks. Default severity assumes repeated ordinary use. Raise to High for credible exhaustion of essential service resources. Use Medium for foreseeable repeated retention with limited impact and Low for bounded one-time loss. Record confidence separately.
   **State the trigger and its real frequency.** Every FAIL names the condition that sets it off, such as a stalled consumer, an injected error, a full disk or an ordinary tick. It also says how often that condition happens in real use, with evidence: a log, a measured rate, a platform contract, or an explicit "never observed".
   - **The trigger only happens in a test**, such as a hung system call, a failing release API or a helper that ignores SIGTERM: report the finding as Low or OPEN, never as a bug. Give the smallest check that would show the trigger in production.
   - **The trigger happens in ordinary use:** keep the severity rule above.
   - **Projections:** a growth rate goes with the trigger's rate, for example "per stall", not with an assumed hourly rate.
5. **Challenge the result.** Identify who owns a returned handle, borrowed pointer, pooled connection or input stream. Distinguish application-lifetime registrations from repeated ones, collection capacity from live entries, allocator high-water marks from live allocations, intentional history from ineffective eviction, and cancellation requests from completed teardown. For every long-lived owner, trace four distinct scenarios: ordinary stop, destruction without a preceding stop, replacement during an in-flight call, and repeated events against a stalled consumer. A “pass” for one scenario covers only that scenario. A soak that never took the suspect branch leaves it open.
6. **Write the report** using the template below. For an audit limited to a patch, record which cross-file calls were followed and which remain opaque.

<a id="ml-01"></a>

#### ML-01 · Unwind each successful native allocation

**High** · C/C++ · [04-c-cpp](../languages/04-c-cpp.md)

One failed step in a batch can strand the previous allocation. Repeatable error exits can dominate ordinary operation.

~~~sh
rg -n -g '*.{c,h,cc,cpp,cxx,hh,hpp,hxx,m,mm}' -e '\b(malloc|calloc|realloc(?:array)?|strdup|strndup|getdelim|getline|asprintf)\s*\(' -- "$SCOPE"
~~~

**Read and decide.** Enumerate each successful prefix of setup, including partial allocation of siblings and the final failed line read. Follow every return, goto and ownership transfer. For a failed nonzero realloc, locate the old pointer and capacity. For a failed grouped initialization, inspect siblings that remain reachable but unusable. Pass when each owned allocation has a surviving owner or is freed on every path. Fail when a feasible path loses the last owner or leaves unused storage until process exit.

**Confirm.** Fail allocation N in an isolated unit harness, including each sibling in turn. Compare outstanding bytes by allocation site after the caller resumes.

<a id="ml-02"></a>

#### ML-02 · Break cycles between shared owners

**Medium** · C++ · [04-c-cpp](../languages/04-c-cpp.md)

Individually balanced RAII objects can still own one another.

~~~sh
rg -n -g '*.{h,hpp,hxx,hh,cc,cpp,cxx,mm}' -e '\b(shared_ptr|make_shared|shared_from_this|unique_ptr|make_unique|weak_ptr)\b|\.release\s*\(' -- "$SCOPE"
~~~

**Read and decide.** Draw both directions, including callbacks stored on the object and custom deleters. Pass with a non-owning back edge or an explicit cycle-breaking transition that runs. Fail when the last external owner can disappear with a strong cycle or an escaped raw resource still active.

**Confirm.** Drop the external owner and count destructor calls or test a weak_ptr after drain.

<a id="ml-03"></a>

#### ML-03 · Pair native framework and kernel resources by family

**High** · C/ObjC/Swift · [05-swift-objc](../languages/05-swift-objc.md)

ARC or free() cannot settle every framework obligation.

~~~sh
rg -n -g '*.{c,h,m,mm,swift}' -e '\b((CF|CG|IO|Sec)[A-Za-z0-9_]*(Create|Copy|Matching|Open|Retain|Register)[A-Za-z0-9_]*|IOIteratorNext|dispatch_(queue|source|group)_create(?:_with_target)?|IONotificationPortSetDispatchQueue|mach_(host|thread)_self|task_threads|(take|pass)(Retained|Unretained)(Value)?|__bridge_(retained|transfer)|CFBridging(Retain|Release))\b' -- "$SCOPE"
~~~

**Read and decide.** Read the SDK declaration, returned and consumed parameters, and wrappers on both sides. Match CF ownership, an io_object_t, an io_connect_t, Mach rights, and out-of-line storage to their documented release families. Expand nested creation arguments. Write down what the caller owns before the setter and whether the callee borrows, retains or consumes it. Check the compilation mode for dispatch objects. Read startup, reconnection and failure paths. Pass with a paired release, transfer or justified bounded process owner. Fail on an acquired right or object lost on a feasible path.

**Confirm.** In a test double count acquisitions minus releases, then exercise the same branch in a test process. Compare live CF instances or Mach send-right references as appropriate. For a manually managed dispatch object, release the test recipient’s reference and observe its finalizer.

<a id="ml-04"></a>

#### ML-04 · Close descriptors, streams and mappings

**High** · C/C++/Swift/Python/JVM/Node · [11-resource-handles](../cross-cutting/11-resource-handles.md)

FDs and address-space mappings have lifetimes independent of the managed heap.

~~~sh
rg -n -g '*.{c,h,cc,cpp,cxx,hh,hpp,hxx,m,mm,swift,py,java,kt,js,mjs,cjs,ts}' -e '\b(open|openat|fopen|fdopen|opendir|dup[23]?|pipe2?|socketpair|socket|accept4?|mmap|FileHandle|createReadStream|createWriteStream)\s*\(' -- "$SCOPE"
~~~

**Read and decide.** Trace both pipe ends, duplicate descriptors, wrap/transfer success versus failure, every timeout and reconnect. For mappings track address and length separately from the fd. Pass when each owned resource ends or transfers even on partial setup. Fail when an owner abandons a still-open resource.

**Confirm.** Repeat partial setup failures, disconnects and reconnects. Compare numeric descriptors by type or outstanding region bytes at matched idle points.

<a id="ml-05"></a>

#### ML-05 · Reap children and terminate native workers

**High** · C/C++/Swift/Python/JVM/Node · [11-resource-handles](../cross-cutting/11-resource-handles.md)

Terminated children can remain waitable. Unjoined threads or live workers can retain stacks and OS resources.

~~~sh
rg -n -g '*.{c,h,m,mm,swift,cc,cpp,cxx,hh,hpp,hxx,py,java,kt,js,mjs,cjs,ts}' -e '\b(posix_spawnp?|fork|waitpid|pthread_create|ProcessBuilder|Process|Popen|create_subprocess_exec|spawn)\s*\(' -- "$SCOPE"
~~~

**Read and decide.** Trace each successful spawn to its reaper, including WNOHANG returning zero, EINTR, timeout, signal, and shutdown. Establish who can start another child while the first is outstanding. Follow join/detach and the live thread exit condition separately. Pass with an eventual system/framework or explicit reap and bounded lifetime. Fail on an owner that drops an obligation with no such path.

**Confirm.** Use short-lived and slow test children or workers. Count running versus exited-unreaped children of the test parent and outstanding workers after drain.

<a id="ml-06"></a>

#### ML-06 · Balance registrations and their capture edges

**High** · Swift/ObjC/C++/JVM/JS · [05-swift-objc](../languages/05-swift-objc.md)

A framework may retain a callback even after its captured owner disappears.

~~~sh
rg -n -g '*.{swift,m,mm,c,h,cpp,java,kt,js,jsx,ts,tsx}' -e 'addObserver|add(Global|Local)MonitorForEvents|AddPropertyListener|AnyCancellable|NSKeyValueObservation|\.(observe|sink|assign|subscribe|addEventListener|on)\s*[(\{]|\bdelegate\s*=' -- "$SCOPE"
~~~

**Read and decide.** Trace registrar → callback → owner, token storage, identity and teardown. Test explicit stop and destruction without stop independently. A singleton caller can hide a missing teardown on a replaceable owner. For a foreign callback compare object, selector/address, queue and native block/token identity at add and remove. Inspect the ABI conversion at each call; identical Swift variable names alone cannot prove native block identity. Pass for symmetric teardown, documented automatic disposal, or a single intentional app registration. Fail when a runnable path leaves obsolete subscriptions or a strong cycle.

**Confirm.** Repeat register/close or device changes. Count invocations per event and registrations after close. Use a weak sentinel captured by the registered block. If an adapter mock passes, repeat at the real framework boundary and observe sentinel release even when removal returned success.

<a id="ml-07"></a>

#### ML-07 · Stop timers and dispatch sources

**Medium** · Swift/ObjC/Java/Kotlin/JS/Python · [13-concurrency](../cross-cutting/13-concurrency.md)

A scheduler can outlive the subscriber and repeatedly schedule more work.

~~~sh
rg -n -g '*.{swift,m,mm,kt,java,js,jsx,ts,tsx,py}' -e 'scheduledTimer|Timer\s*\(|makeTimerSource|dispatch_source_create|setInterval\s*\(|scheduleAtFixedRate|call_later\s*\(' -- "$SCOPE"
~~~

**Read and decide.** Trace repeat flag, callback capture, handle replacement, cancel/invalidate and asynchronous cancel handlers. For fd sources, identify when the fd can safely close. Pass on a reachable stop or bounded one-shot. Fail when replacing/stopping an owner leaves an old timer or source active.

**Confirm.** Start/stop the owner repeatedly and count ticks and open source handles after the last stop.

<a id="ml-08"></a>

#### ML-08 · Give tasks and subscriptions a terminating path

**High** · Swift/Kotlin/Python/JS · [13-concurrency](../cross-cutting/13-concurrency.md)

An orphan loop can outlive its owner even with a weak capture or a cancelled handle.

~~~sh
rg -n -g '*.{swift,kt,kts,py,js,ts,tsx}' -e '\bTask\s*[(\{.]|GlobalScope|CoroutineScope\s*\(|\b(launch|create_task|ensure_future|subscribe)\s*[(\{]|\.async\s*[(\{]|\bfor (try )?await\b' -- "$SCOPE"
~~~

**Read and decide.** Trace both normal stop and loss of the last external owner while enabled. Expand a weak capture through its first strong promotion and the whole async method it awaits. Check whether a nil weak owner actually ends the loop or only skips one operation. Follow cancellation into the producer; deinit cannot break a task that keeps its owner alive. Pass when old work completes within its contract or is stopped and drained. Fail when a reachable teardown leaves an indefinite producer, consumer or blocked wait without an exit. For a strong local across a finite sleep, record the possible delay separately from indefinite retention. Optimizer-dependent release timing remains OPEN in source review.

**Confirm.** Hold the worker at a deterministic await. Compare explicit stop, drop without stop, and replacement. Probe the weak owner during sleep and after its deadline; also count wake-ups after the owner dies.

<a id="ml-09"></a>

#### ML-09 · Release UI owners at their actual lifecycle boundary

**High** · Android/Compose/SwiftUI · [06-kotlin-android](../languages/06-kotlin-android.md)

A process singleton, navigation entry or retained model can keep an obsolete view hierarchy across recreation.

~~~sh
rg -n -g '*.{kt,java,swift}' -e '\b(Activity|Fragment|ViewModel|viewModelScope|lifecycleScope|remember|DisposableEffect|LaunchedEffect|StateObject|ObservedObject|viewLifecycleOwner|onViewCreated|onDestroyView|LocalContext|onDisappear)\b' -- "$SCOPE"
~~~

**Read and decide.** Identify the exact Activity, Fragment view, composition key or SwiftUI identity owning the resource. Follow retained contexts, bindings and callbacks through rotation/pop and effect key changes. Pass when shorter-lived references and work are released on that boundary. Fail when a longer-lived root continues owning a destroyed UI or a replacement effect leaves the old resource active.

**Confirm.** Recreate/navigate back repeatedly. Inspect a destroyed instance in LeakCanary or a released host via Xcode memory graph.

<a id="ml-10"></a>

#### ML-10 · Cross the Native GC and ARC boundary twice

**High** · Kotlin/Native/Swift · [07-kotlin-native](../languages/07-kotlin-native.md)

A managed heap and a reference-counted host can each keep the other half of a bridge alive.

~~~sh
rg -n -g '*.{kt,swift,m,h,mm}' -e 'StableRef|asCPointer|asStableRef|staticCFunction|nativeHeap|ComposeUIViewController|UIKitView|dismantleUIViewController|for (try )?await|SkieSwift|AsyncSequence|NativeCoroutines|interopScope' -- "$SCOPE"
~~~

**Read and decide.** Trace exported callbacks, StableRef disposal, wrapper/adaptor termination and UIKit disposal to the underlying producer. Check the actual generated signature. Pass when the bridge can be broken from a reachable teardown. Fail on a live mixed cycle, missing native dispose or exported stream that survives its owner indefinitely.

**Confirm.** Drop the host, drain main loop and Native GC cycles in a test, then compare weak host and stable-reference/heap observations.

<a id="ml-11"></a>

#### ML-11 · Bound long-lived key spaces

**High** · All · [12-growth](../cross-cutting/12-growth.md)

Distinct timestamps, IDs, paths and PIDs turn per-event state into process-lifetime state.

~~~sh
rg -n -g '*.{swift,c,h,m,mm,cc,cpp,kt,java,py,js,jsx,ts,tsx}' -e '\b(Map|HashMap|Dictionary|ConcurrentHashMap|NSCache|Set|mutableMapOf|mutableSetOf|UserDefaults|Cacheable)\b|\b(cache|history|seen|watched|registry)\s*[:=.]|\[(pid|id|key|timestamp|path)\]\s*=' -- "$SCOPE"
~~~

**Read and decide.** Follow writes to the owning object, all removal triggers and the source of keys. Inspect companion sets, nested values, retained payloads and serialized versus concurrent writers. For durable deduplication separate physical rows required by the product from full-history materialization in memory on every lookup or append. Pass with a justified, enforced capacity or deletion tied to live owners plus a bounded arrival window. Fail when realistic churn leaves obsolete entries with no effective deletion. Record soft limits as policies with uncertain peak.

**Confirm.** Feed unique IDs at steady live concurrency. Count keys and retained value bytes after churn and after eviction has had a chance to run. Check disk-backed identity sets across relaunch.

<a id="ml-12"></a>

#### ML-12 · Bound buffers, queues and persistent logs

**Medium** · All · [12-growth](../cross-cutting/12-growth.md)

A cap on work in flight can coexist with an unlimited waiting queue, history or log.

~~~sh
rg -n -g '*.{c,h,cpp,swift,kt,java,py,js,ts,conf}' -e 'O_APPEND|RotatingFileHandler|\b(append|enqueue|submit|offer|put_nowait)\s*\(|\.push\s*\(|UNLIMITED|SimpleQueue|new(?:Fixed|Cached)ThreadPool' -- "$SCOPE"
~~~

**Read and decide.** Find the slowest consumer, maximum pending item count/bytes, retention window and rate. For time windows, hold the clock constant, move it backwards and submit a burst. Derive a maximum for entries sharing one timestamp or show that the producer enforces one entry per bucket. For logs map each writer to its storage contract and rotation trigger. Pass with backpressure, a proven bound, or documented storage policy. Fail on stranded queued work, failure of a claimed bound, or retaining more than the history contract requires. A deliberately append-only audit log is a disk-growth observation. Record bytes per event and ask for the retention requirement before calling it a leak. Separate RAM and disk.

**Confirm.** Slow the test consumer or cross the configured rotation boundary. Track outstanding tasks, queue bytes and total retained file bytes after drain or rotation.

<a id="ml-13"></a>

#### ML-13 · Release pooled resources and thread-local state

**High** · JVM/Spring/Python/Node · [08-jvm-spring](../languages/08-jvm-spring.md)

Pooling keeps threads and connections alive beyond a single operation.

~~~sh
rg -n -g '*.{java,kt,py,js,ts}' -e 'ThreadLocal|ThreadPoolExecutor|Files\.(lines|walk|list|newInputStream)\s*\(|\.getConnection\s*\(|\.acquire\s*\(|createPool|\.connect\s*\(|new(?:Fixed|SingleThread|Scheduled)ThreadPool|newSingleThreadExecutor' -- "$SCOPE"
~~~

**Read and decide.** Read checkout, exception, rollback, nested ownership and cancellation. Trace ThreadLocal.remove, pool return, and executor shutdown at the correct owner. Pass on finally/try-with-resources/context management, framework ownership or intentional shared pool. Fail when the borrower drops a lease or leaves obsolete request state on a long-lived thread.

**Confirm.** Inject a transaction failure in a small test pool. Compare active leases, pool waiters and retained per-request objects after idle.

<a id="ml-14"></a>

#### ML-14 · Release deployment and component roots

**Medium** · JVM/Spring · [08-jvm-spring](../languages/08-jvm-spring.md)

Registries, threads and context classloaders can keep a retired deployment or prototype bean alive.

~~~sh
rg -n -g '*.{java,kt,xml}' -e '\b(static|ThreadLocal|ClassLoader|ApplicationListener|ExecutorService|PreDestroy|Scope|Bean)\b' -- "$SCOPE"
~~~

**Read and decide.** Trace singleton/prototype injection, shutdown hooks, classloader parents, listener removal and executor thread factories. Pass when the container or caller owns destruction and the stale graph becomes collectible. Fail when external roots still point into a closed context or its classloader.

**Confirm.** Close/recreate the test context. Compare old classloaders, live threads and GC root paths in a heap dump.

<a id="ml-15"></a>

#### ML-15 · Trace Python caches, generators and native references

**Medium** · Python/CPython C · [09-python](../languages/09-python.md)

Memoized keys can include self, and suspended generators or extension objects can own external resources.

~~~sh
rg -n -g '*.{py,c,h,cpp}' -e '@(?:functools\.)?(?:lru_cache|cache)\b|\basync (?:for|with)\b|\b(__del__|aclose|asynccontextmanager|Py(?:Unicode_FromString|List_Append)|Py_VISIT|tp_traverse|tp_clear|Py_INCREF|Py_XINCREF|Py_NewRef|PyObject_GC_Track)\b|\byield\b' -- "$SCOPE"
~~~

**Read and decide.** Read the cache object, maxsize, argument cardinality, reference ownership and close/early-break paths. Distinguish ordinary collectable cycles from externally rooted objects. Pass with a valid bound, balanced owned C references and deterministic resource cleanup where required. Fail on stale instances, released ownership with no decref, or unclosed resources across a repeatable boundary.

**Confirm.** Use weak instance probes, controlled gc.collect and tracemalloc diffs. For extension allocations outside its domains, use native allocation instrumentation.

<a id="ml-16"></a>

#### ML-16 · Terminate request I/O and React effects

**High** · JS/TypeScript/Node/React · [10-js-ts](../languages/10-js-ts.md)

Completion, disconnect, effect replacement and unmount can follow different teardown paths.

~~~sh
rg -n -g '*.{js,jsx,mjs,cjs,ts,tsx}' -e '\b(useEffect|useLayoutEffect|pipeline|createReadStream|createWriteStream|addEventListener|setInterval)\s*\(|\.(pipe|subscribe|on|once)\s*\(' -- "$SCOPE"
~~~

**Read and decide.** Read emitter/target lifetime, callback identity, effect dependencies, stream pipeline error/abort behavior, socket ownership and listener disposal. If a promise returns the unsubscribe handle, inspect disposal when unmount wins the race against registration. Pass when each applicable terminal event releases the same resource. Fail when an old target, detached node, subscription or transport is still rooted after its contract ends.

**Confirm.** Alternate normal requests and aborts or mount/unmount the component. Compare handler counts, socket counts or heap snapshot retaining paths after drain.

<a id="ml-17"></a>

#### ML-17 · Stop collectors at the intended visibility boundary

**Medium** · Kotlin/Android/KMP · [06-kotlin-android](../languages/06-kotlin-android.md)

A stopped screen can leave a producer running even after its collector stops.

~~~sh
rg -n -g '*.kt' -e '\b(collect|collectLatest|collectAsState|collectAsStateWithLifecycle|repeatOnLifecycle|launchIn|stateIn|shareIn|callbackFlow|awaitClose)\b' -- "$SCOPE"
~~~

**Read and decide.** Follow the upstream sharing scope, start/stop policy, subscription callbacks, and Fragment view versus Fragment lifecycle. Pass when collection and source lifetime match their declared owners. Fail on a surviving obsolete collector/registration. An intentional app-wide hot producer can outlive individual subscribers.

**Confirm.** Cycle visibility and navigation with upstream subscriber and callback counts. Wait past any configured stop timeout.

<a id="ml-18"></a>

#### ML-18 · Check that the regression test measures released work

**Medium** · All (test and CI sources) · [14-testing](../cross-cutting/14-testing.md)

A test can pass while retaining objects if it observes the wrong process, checks before teardown, or never enters the failing branch.

~~~sh
rg -n -g '*.{c,cpp,swift,java,kt,py,js,ts,sh,yml,yaml}' -e 'addTeardownBlock|XCTAssert(Not)?Nil|LeakAssertions|tracemalloc|writeHeapSnapshot|OldObjectSample|\b(soak|warmup|drain|threshold|iterations|max_growth)\b' -- "$SCOPE"
~~~

**Read and decide.** Read the fixture, ownership boundary, controlled fault, measurement and CI invocation. Pass coverage when the test reaches the suspect path and can fail on its predicted survivor after drain. Fail the evidence check when the claimed regression test cannot distinguish a leaking control. Missing coverage remains OPEN and does not by itself establish a production leak.

**Confirm.** Use a positive control that deliberately holds one test-owned resource per cycle and a matched release control. Require the leaky case to fail and the fixed case to pass under the same budget.

<a id="ml-19"></a>

#### ML-19 · Verify that the claimed CI leak gate can fail

**Medium** · Build and CI configuration · [03-tools](../foundations/03-tools.md)

An installed analyzer or an enabled sanitizer can cover different sources, variants and leak classes from those named in the CI claim.

~~~sh
rg -n -g '*.{sh,yml,yaml,kts,gradle,xcconfig,plist,xml,json,js,ts,cmake,pbxproj}' -e 'fsanitize=|ASAN_OPTIONS|LSAN_OPTIONS|detect_leaks|scan-build|--status-bugs|StaticFieldLeak|MustBeClosed|ignoreFailures|continue-on-error|CLANG_ANALYZER_|assertNoLeaks|exhaustive-deps' -- "$SCOPE"
~~~

**Read and decide.** Start at the job invocation and follow the toolchain, runtime support, executed fixture, exclusions and exit status to the required check. Select the workflow directory explicitly if it is hidden. Pass when the targeted class is exercised and its failure reaches CI. Fail the CI claim when the branch never runs, the runtime lacks support, or suppression swallows the failure. If no gate was claimed, record N/A.

**Confirm.** Run an intentional positive control in a disposable copy using the actual runner and a clean control. Verify both the analyzer result and CI status.

<a id="ml-20"></a>

#### ML-20 · Bound queued work while a consumer is stalled

**High** · Swift/ObjC/C/Kotlin/Java/Python/JS · [13-concurrency](../cross-cutting/13-concurrency.md)

One serial queue, actor or worker can still accept one pending job for every notification, poll or visibility change while an older read is blocked.

~~~sh
rg -n -g '*.{swift,m,mm,c,h,kt,java,py,js,ts}' -e '\.(async|submit|execute|launch|refresh)\s*[(\{]|\b(dispatch_async|Task|create_task|setInterval|scheduleAtFixedRate)\s*[(\{]|\b(tick|refresh|poll)\s*\(' -- "$SCOPE"
~~~

**Read and decide.** Map each producer to its queue or await. Hold the consumer at its slowest operation. Trace N ticks, reconnects or start/stop transitions before allowing the first completion. Count started, active and pending work separately. Pass with a proved bound on all three where relevant (for example one active read plus one coalesced refresh). Fail when N events grow the pending or suspended set with no admission bound. Check short and long cadences independently.

**Confirm.** Block a test reader at a barrier. Issue N events without releasing it, record outstanding jobs, then release and count work executed. A final queue depth of zero can hide N redundant reads; compare peak pending and total completions.

### Report template

Copy the block, replacing every placeholder. Add findings only for FAIL; list OPEN items and PASS evidence separately. A short report may have an empty Findings section.

~~~~markdown
## Findings

**ML-xx.a · Severity · path:line**
> Up to six short source lines showing the missing release, transfer or bound.
Scenario: the trigger and how often it happens in real use (with evidence, or "never observed"), the terminal event, and what remains owned.

## Evidence

### ML-xx.a

Acquisition and owner · path:line → holder → expected release.
Failing path · caller → branch → lifetime end. State the frequency or one-time bound.
Confirmation · test setup, metric, matched teardown point, expected result and what would disprove it.
Status · source-proven / dynamically observed. State whether runtime validation ran.

### Coverage

Scope · revision, working-tree state, paths, build variants and exclusions.
PASS / N/A · ML IDs, representative source anchors, evidence or applicability reason.
OPEN · ML ID, missing contract or untested condition, smallest discriminating check.
~~~~

## Resources

- [Signals and metrics](../foundations/01-leak-signals.md), [tools by stack](../foundations/03-tools.md) and [full topic index](../resource-index.md)
- [ripgrep guide](https://github.com/BurntSushi/ripgrep/blob/master/GUIDE.md) and [Clang Static Analyzer](https://clang-analyzer.llvm.org/)
