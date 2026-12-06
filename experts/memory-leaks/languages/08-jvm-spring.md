# JVM memory and resource leaks in Java, Kotlin and Spring

> **Category** · Languages | **Stack** · Java, Kotlin/JVM, HotSpot, Spring Framework | **Lifetime** · Request, task, bean, deployment, JVM

## Profile

Start with the lifetime that should end, then identify the longer-lived owner that can keep the object or resource. A request can end while a static map, singleton field, publisher, worker thread or task queue still reaches its payload. Across redeploys, a surviving reference to a class, class instance or defining loader can keep old application classes alive. Java permits unloading a class only when its defining loader can be reclaimed. [Java language specification on reachability and class unloading](https://docs.oracle.com/javase/specs/jls/se21/html/jls-12.html#jls-12.7)

Use separate observables for heap retention, worker termination and release of external resources. An idle worker may retain one request per thread without producing steady heap growth. A connection leak can exhaust a pool even if heap use stays flat. For JVM versus native memory, see [leak signals](../foundations/01-leak-signals.md) and [resource handles](../cross-cutting/11-resource-handles.md). [HotSpot memory leak troubleshooting](https://docs.oracle.com/en/java/javase/21/troubleshoot/troubleshooting-memory-leaks.html) · [JDBC pooled connection contract](https://docs.oracle.com/en/java/javase/21/docs/api/java.sql/javax/sql/PooledConnection.html)

## Leak patterns

### Static fields and singleton caches

**Bad ❌** Every request stores its payload in a static map keyed by a fresh UUID. The process can keep each payload after the corresponding request completes.

```java
private static final Map<UUID, byte[]> PAYLOADS = new ConcurrentHashMap<>();

void handle(UUID requestId, byte[] payload) {
    PAYLOADS.put(requestId, payload);
    process(requestId, PAYLOADS.get(requestId));
}
```

**Good ✅** Give request-local data to the operation that uses it. For deliberate shared caches, establish the size, expiry and scope-end behavior. [Unbounded growth](../cross-cutting/12-growth.md)

```java
void handle(UUID requestId, byte[] payload) {
    process(requestId, payload);
}
```

### Listener identity and deployment roots

**Bad ❌** A shared publisher keeps a job listener after the job ends. A listener held by a parent-loader registry can also keep an old deployment alive. Inspect both the listener instance and anything it captures. [Spring listener registration API](https://docs.spring.io/spring-framework/docs/6.2.x/javadoc-api/org/springframework/context/event/ApplicationEventMulticaster.html) · [Java class unloading](https://docs.oracle.com/javase/specs/jls/se21/html/jls-12.html#jls-12.7)

```java
void runJob(ApplicationEventMulticaster publisher, ReportJob job) {
    publisher.addApplicationListener(new JobListener(job));
    job.run();
}
```

**Good ✅** Keep the registration identity and remove it at the job boundary, including the exception path. If the publisher dispatches asynchronously, trace queued and in-flight callbacks to their own completion or cancellation.

```java
void runJob(ApplicationEventMulticaster publisher, ReportJob job) {
    var listener = new JobListener(job);
    publisher.addApplicationListener(listener);
    try {
        job.run();
    } finally {
        publisher.removeApplicationListener(listener);
    }
}
```

**Bad ❌** A shared worker runs plugin code with the deployment's context class loader and keeps that loader after the call.

```java
Thread.currentThread().setContextClassLoader(pluginLoader);
runPlugin();
```

**Good ✅** Restore the borrowed worker's previous context class loader on that worker. Check child threads too, because a new thread can inherit its parent's context class loader. At unloading, sever external references such as surviving threads and parent registries. If the deployment owns a `URLClassLoader`, close it to release opened files, then verify the loader can become unreachable. [Thread context class loader](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/lang/Thread.html#getContextClassLoader()) · [URLClassLoader.close](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/net/URLClassLoader.html#close())

```java
Thread worker = Thread.currentThread();
ClassLoader previous = worker.getContextClassLoader();
worker.setContextClassLoader(pluginLoader);
try {
    runPlugin();
} finally {
    worker.setContextClassLoader(previous);
}
```

### ThreadLocal on reusable workers

**Bad ❌** A pooled thread holds the context after the logical job ends. Inspect `withInitial` and `get` as well as `set`, because reading can initialize a value. In OpenJDK 21, the map entry has a weak key and a strong value. A collected key can leave a stale value in the worker's map until the entry is expunged. [ThreadLocal API](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/lang/ThreadLocal.html) · [OpenJDK 21 ThreadLocal implementation](https://github.com/openjdk/jdk21u/blob/master/src/java.base/share/classes/java/lang/ThreadLocal.java)

```java
private static final ThreadLocal<RequestContext> CURRENT = new ThreadLocal<>();

void runOnWorker(RequestContext context, Runnable work) {
    CURRENT.set(context);
    work.run();
}
```

**Good ✅** End the outermost binding with `remove()` on the same thread. A nested binding must restore the previous context using the binding's contract. Across coroutine suspension, pass context explicitly or use a `ThreadLocal.asContextElement(value)` for the supplied value. The element installs that value when the coroutine resumes and does not track subsequent writes to the thread-local. [ThreadLocal.remove](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/lang/ThreadLocal.html#remove()) · [kotlinx.coroutines asContextElement](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/as-context-element.html)

```java
void runOnWorker(RequestContext context, Runnable work) {
    CURRENT.set(context);
    try {
        work.run();
    } finally {
        CURRENT.remove();
    }
}
```

### Spring scopes and shutdown

A Spring singleton is scoped to its container and bean definition. Spring resolves a directly injected prototype when the singleton is created and the singleton can then retain it for its entire life. Spring hands prototypes to the caller after creating them and does not invoke their configured destruction callbacks. Request or session proxies resolve targets in the active scope. Follow any concrete target or payload that escapes into a singleton, static field or queue. [Spring bean scopes](https://docs.spring.io/spring-framework/reference/core/beans/factory-scopes.html)

**Bad ❌** A singleton directly injects a prototype `ReportSession` with resources intended to last one report.

```java
@Service
final class ReportService {
    private final ReportSession session;

    ReportService(ReportSession session) {
        this.session = session;
    }

    void generate() {
        session.generate();
    }
}
```

**Good ✅** Resolve the prototype per operation and have the caller close it. Here `ReportSession` implements `AutoCloseable` and its `close()` does not declare checked exceptions. [Spring ObjectProvider](https://docs.spring.io/spring-framework/docs/6.2.x/javadoc-api/org/springframework/beans/factory/ObjectProvider.html)

```java
@Service
final class ReportService {
    private final ObjectProvider<ReportSession> sessions;

    ReportService(ObjectProvider<ReportSession> sessions) {
        this.sessions = sessions;
    }

    void generate() {
        try (ReportSession session = sessions.getObject()) {
            session.generate();
        }
    }
}
```

For context-owned singleton resources, trace the real close path through `ConfigurableApplicationContext.close()` and the registered destruction callback. For a manually created context, verify who calls `close()` or registers its JVM shutdown hook. Spring can infer a public no-argument `close()` or `shutdown()` for an `@Bean`. Check the instance, its configured `destroyMethod` and the scope. A manually instantiated object needs a separate owner. Use `SmartLifecycle` when components must stop in dependency order, such as stopping intake before draining workers. A stop callback may be skipped on refresh failure, so preserve cleanup in a destruction callback and roll back partial acquisition locally if initialization fails before the callback is available. [Spring lifecycle callbacks](https://docs.spring.io/spring-framework/reference/core/beans/factory-nature.html) · [Bean.destroyMethod](https://docs.spring.io/spring-framework/docs/6.2.x/javadoc-api/org/springframework/context/annotation/Bean.html#destroyMethod()) · [SmartLifecycle](https://docs.spring.io/spring-framework/docs/6.2.x/javadoc-api/org/springframework/context/SmartLifecycle.html) · [ConfigurableApplicationContext](https://docs.spring.io/spring-framework/docs/6.2.x/javadoc-api/org/springframework/context/ConfigurableApplicationContext.html)

### Executor shutdown and queued work

**Bad ❌** A request creates an executor, submits work and drops its reference without shutting down the executor. A fixed pool keeps its core worker available until shutdown. [JDK Executors.newFixedThreadPool](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/Executors.html#newFixedThreadPool(int))

```java
void enqueue(Runnable task) {
    ExecutorService worker = Executors.newFixedThreadPool(1);
    worker.execute(task);
}
```

**Good ✅** One Spring-managed owner creates the pool, bounds its queue and initiates shutdown. The submission path handles rejection according to the caller's contract. Here the owner uses `execute` for tasks whose resources are acquired only when they run.

```java
@Component
final class ReportWorker {
    private final ExecutorService pool = new ThreadPoolExecutor(
        1, 1, 0, TimeUnit.SECONDS, new ArrayBlockingQueue<>(64));

    void enqueue(Runnable task) {
        pool.execute(task);
    }

    @PreDestroy
    void stop() {
        pool.shutdown();
        try {
            if (!pool.awaitTermination(5, TimeUnit.SECONDS)) {
                pool.shutdownNow();
                if (!pool.awaitTermination(5, TimeUnit.SECONDS)) {
                    System.getLogger(ReportWorker.class.getName()).log(
                        System.Logger.Level.ERROR, "Report worker did not terminate");
                }
            }
        } catch (InterruptedException interrupted) {
            pool.shutdownNow();
            Thread.currentThread().interrupt();
        }
    }
}
```

`shutdown()` stops acceptance and lets submitted work finish. `shutdownNow()` only attempts to interrupt running work and returns tasks that never started. If the submitter has already acquired resources or published futures for those tasks, arrange cleanup or cancellation for them. Check scheduling wrappers separately. A `ScheduledThreadPoolExecutor` keeps cancelled delayed tasks in its queue until their delay elapses by default. Where immediate removal is needed, configure `setRemoveOnCancelPolicy(true)` on the owner. `ExecutorService.close()` has been available since Java 19 and its default implementation waits until termination. Use an explicit time budget when shutdown has a deadline. [ExecutorService](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/ExecutorService.html) · [ThreadPoolExecutor](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/ThreadPoolExecutor.html) · [ScheduledThreadPoolExecutor](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/ScheduledThreadPoolExecutor.html)

### Owned streams, database handles and partial acquisition

**Bad ❌** A terminal stream operation leaves the file-backed stream open.

```java
long countLines(Path path) throws IOException {
    return Files.lines(path).count();
}
```

**Good ✅** Close the stream with try-with-resources. In Kotlin, use `Files.lines(path).use { it.count() }` on the JVM. Keep the terminal operation inside that scope.

```java
long countLines(Path path) throws IOException {
    try (Stream<String> lines = Files.lines(path)) {
        return lines.count();
    }
}
```

Declare JDBC connection, statement and result set in acquisition order in try-with-resources. Java closes successfully initialized resources in reverse order even if a later acquisition throws. For an owned pooled connection handle, `close()` returns the lease to the pool. For Spring-managed transactions, follow the acquisition API's contract. A connection acquired via `DataSourceUtils.getConnection()` pairs with `DataSourceUtils.releaseConnection()`, which accounts for transaction binding. Close custom transaction scopes with an explicit commit or rollback as appropriate before releasing the connection. For any resource passed out of the method, identify the caller responsible for closure. [Files.lines](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/nio/file/Files.html#lines(java.nio.file.Path)) · [Java try-with-resources](https://docs.oracle.com/javase/specs/jls/se21/html/jls-14.html#jls-14.20.3) · [Kotlin use](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/use.html) · [PooledConnection](https://docs.oracle.com/en/java/javase/21/docs/api/java.sql/javax/sql/PooledConnection.html) · [Connection.close](https://docs.oracle.com/en/java/javase/21/docs/api/java.sql/java/sql/Connection.html#close()) · [Spring DataSourceUtils](https://docs.spring.io/spring-framework/docs/6.2.x/javadoc-api/org/springframework/jdbc/datasource/DataSourceUtils.html)

## Detection

### Static

1. Read the actual JDK, Spring and dependencies in use, including bean registration and scope, configured executors, data sources and event publishers. Trace from a specific acquisition or state write to its owner. Follow startup failure, exceptions, cancellation, reload and normal shutdown. Check ownership transfer at adapters and executor submissions.
2. Record a concrete path. For example, a pooled worker reaches `ThreadLocalMap.Entry.value`, which reaches a completed job's report buffer. Establish that the job exits without restoration and that the worker stays alive on that path. If a framework interceptor appears to clean up, resolve it to the wrapper actually executed by that worker.
3. Use Error Prone's Java checks `MustBeClosedChecker` for supported APIs and factories annotated with `@MustBeClosed`, and `StreamResourceLeak` for resource-backed stream APIs. SpotBugs checks include `OS_OPEN_STREAM_EXCEPTION_PATH`, `ODR_OPEN_DATABASE_RESOURCE_EXCEPTION_PATH` and `OBL_UNSATISFIED_OBLIGATION_EXCEPTION_EDGE`. Check build settings, suppressions and coverage of the code under review. Manual review still needs to trace registrations, custom owners, scopes and configuration. [Error Prone MustBeClosedChecker](https://errorprone.info/bugpattern/MustBeClosedChecker) · [Error Prone StreamResourceLeak](https://errorprone.info/bugpattern/StreamResourceLeak) · [SpotBugs descriptions](https://spotbugs.readthedocs.io/en/stable/bugDescriptions.html)

### Dynamic

Use a test JVM you started with representative data. Compare a warm idle baseline with idle after repeated requests, jobs or same-process deployment reloads. Observe live heap after comparable collections and confirm the intended cleanup boundary in the test. For a database pool, record checked-out leases after the failure workload and after quiescence. Opening a pool's configured minimum physical connections can be normal. [HotSpot memory leak troubleshooting](https://docs.oracle.com/en/java/javase/21/troubleshoot/troubleshooting-memory-leaks.html) · [PooledConnection](https://docs.oracle.com/en/java/javase/21/docs/api/java.sql/javax/sql/PooledConnection.html)

| Evidence | What it establishes |
|---|---|
| JFR allocations, GC and `jdk.OldObjectSample` | Allocation events locate allocation activity. Old object events can show the age, allocation stack when captured and a root path when available for sampled survivors. An empty sample set is inconclusive. The event window and settings determine coverage. [JDK Flight Recorder leak diagnosis](https://docs.oracle.com/en/java/javase/21/troubleshoot/troubleshooting-memory-leaks.html) |
| `GC.class_histogram` | Class counts and summed object sizes at capture. Trending a class can narrow the search. Use a dump for retaining edges and retained size. [JDK jcmd](https://docs.oracle.com/en/java/javase/21/docs/specs/man/jcmd.html) |
| `GC.heap_dump` inspected in Eclipse MAT | An HPROF snapshot gives object references at capture. Rank dominators by retained size, then inspect paths to GC roots, excluding weak referents when testing strong reachability. Multiple paths may keep an object reachable. Use source and repeated observations to establish that the object stayed live beyond its intended lifetime. [JDK jcmd](https://docs.oracle.com/en/java/javase/21/docs/specs/man/jcmd.html) · [MAT dominator tree](https://help.eclipse.org/latest/topic/org.eclipse.mat.ui.help/concepts/dominatortree.html) · [MAT paths to GC roots](https://help.eclipse.org/latest/topic/org.eclipse.mat.ui.help/reference/inspections/path_to_gc_roots.html) |
| `VM.classloader_stats`, thread dumps, executor counters, connection pool metrics | Compare old loader populations after redeploy and reclamation opportunities, worker identities and stacks after stop, queue depth, and checked-out handles. On JDK 21, use `Thread.print` for platform threads or `Thread.dump_to_file -format=json <file>` to inspect virtual threads. Use a heap dump to prove a retaining path to an old loader and the owner's close contract to interpret lease counts. [JDK jcmd](https://docs.oracle.com/en/java/javase/21/docs/specs/man/jcmd.html) · [JDK virtual thread diagnostics](https://docs.oracle.com/en/java/javase/21/core/virtual-threads.html) |
| `VM.native_memory` | With HotSpot NMT enabled at startup using `-XX:NativeMemoryTracking=summary`, compare `baseline` and `summary.diff` for JVM-managed native categories such as thread stacks and class metadata. Use OS measurements for allocations outside NMT's coverage. [JDK Native Memory Tracking](https://docs.oracle.com/en/java/javase/21/troubleshoot/diagnostic-tools.html) |

On HotSpot 21, set `JVM_PID` to the test process and `ARTIFACT_DIR` to an existing absolute directory writable by that JVM. Check target JDK help since flags and impact vary. Collect the recording around the repeatable workload. Root path collection can pause the JVM. Use heap dumps on a controlled test, since the default `GC.heap_dump` requests a full GC and the dump may include in-memory data.

```bash
jcmd "$JVM_PID" help JFR.dump
jcmd "$JVM_PID" JFR.start name=leak settings=profile maxsize=64m
# Run the workload and wait for its expected cleanup boundary.
jcmd "$JVM_PID" JFR.dump name=leak filename="$ARTIFACT_DIR/leak.jfr" path-to-gc-roots=true
jcmd "$JVM_PID" JFR.stop name=leak
jfr print --events jdk.OldObjectSample "$ARTIFACT_DIR/leak.jfr"
jcmd "$JVM_PID" GC.heap_dump "$ARTIFACT_DIR/after.hprof"
```

The HotSpot 21 option is `path-to-gc-roots` as shown by command help and OpenJDK source. [JDK JFR leak diagnosis](https://docs.oracle.com/en/java/javase/21/troubleshoot/troubleshooting-memory-leaks.html) · [OpenJDK JFR.dump implementation](https://raw.githubusercontent.com/openjdk/jdk21u/master/src/jdk.jfr/share/classes/jdk/jfr/internal/dcmd/DCmdDump.java) · [JDK jcmd](https://docs.oracle.com/en/java/javase/21/docs/specs/man/jcmd.html)

## How to apply

1. Select one completed request, stopped context or retired deployment. Write its expected end and the scope that outlives it.
2. Read the source from the retaining field, registration, binding or acquire call to every terminal branch. Record the first edge or missing release that violates the intended lifetime. If the bound, owner or framework behavior is unresolved, record the missing evidence.
3. For a worker-thread example, use `ExecutorService.submit()` on a one-thread pool to run a task that sets a context and throws. After the first future reports failure, submit an inspection task without establishing a fresh context. Confirm both tasks ran on the same thread. With cleanup, the second task observes the unbound value and shutdown terminates the owned worker within its budget. [ExecutorService.submit](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/ExecutorService.html)

## Resources

- Read [Spring bean scopes](https://docs.spring.io/spring-framework/reference/core/beans/factory-scopes.html) and [lifecycle callbacks](https://docs.spring.io/spring-framework/reference/core/beans/factory-nature.html) when ownership crosses a Spring context.
- Use [Oracle's JDK 21 memory leak guide](https://docs.oracle.com/en/java/javase/21/troubleshoot/troubleshooting-memory-leaks.html) with the [jcmd reference](https://docs.oracle.com/en/java/javase/21/docs/specs/man/jcmd.html) and the target JDK's command help.
- For common patterns, see [resource handles](../cross-cutting/11-resource-handles.md), [unbounded growth](../cross-cutting/12-growth.md) and [concurrency leaks](../cross-cutting/13-concurrency.md).

## Playbook checks

[ML-04](../playbook/15-static-audit.md#ml-04) · [ML-06](../playbook/15-static-audit.md#ml-06) · [ML-07](../playbook/15-static-audit.md#ml-07) · [ML-11](../playbook/15-static-audit.md#ml-11) · [ML-12](../playbook/15-static-audit.md#ml-12) · [ML-13](../playbook/15-static-audit.md#ml-13) · [ML-14](../playbook/15-static-audit.md#ml-14)
