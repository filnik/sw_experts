# Swift and Objective-C memory and resource leaks

> **Category** · Languages | **Stack** · Swift, Objective-C ARC, Apple platforms | **Lifetime** · object, window or view identity, session, process, native handle

## Profile

ARC reclaims a class instance when its last strong reference goes away. A strong cycle can survive after its last external owner leaves. A run loop, notification registry, or running task can also keep an object reachable beyond its intended lifetime without a cycle. Mark the intended end of each resource separately from the end of the object that starts it. An app-lifetime store can intentionally survive closing its window while the window's monitor must stop at close. [Swift ARC](https://docs.swift.org/swift-book/documentation/the-swift-programming-language/automaticreferencecounting/) · [Clang Objective-C ARC](https://clang.llvm.org/docs/AutomaticReferenceCounting.html) · [AppKit event monitoring](https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/EventOverview/MonitoringEvents/MonitoringEvents.html)

## Leak patterns

### Delegate back-references and stored callbacks

Read the actual delegate property or framework contract. If a controller owns a worker and the worker only calls back into the controller, `weak var delegate: (any WorkerDelegate)?` with an `AnyObject` protocol preserves that ownership direction. In Objective-C ARC the equivalent is an optional zeroing `weak` property. A separate owner must keep the delegate alive. Use Swift `unowned` only when every read provably occurs before the referent dies. A delayed or externally held callback usually defeats that proof. [Swift ARC](https://docs.swift.org/swift-book/documentation/the-swift-programming-language/automaticreferencecounting/) · [Clang ARC ownership qualifiers](https://clang.llvm.org/docs/AutomaticReferenceCounting.html#ownership-qualification)

**Bad ❌** A controller owns the worker, and storing the bound method in the worker's callback gives the callback a strong reference to the controller.

```swift
worker.onResult = self.render
```

**Good ✅** The worker owns the callback, which takes a temporary strong reference to the controller when invoked. Clear `onResult` at stop if the worker can outlive the session and deliveries should cease then.

```swift
worker.onResult = { [weak self] result in
    self?.render(result)
}
```

Trace capture aliases such as `let owner = self` and nested closures as well as `self`. A copied Objective-C block can capture its owner through `_ivar` access. For AppKit event monitors, keep the exact returned token and remove it once at the monitoring boundary. Check whether a second start overwrites the only token before the first registration is removed. [Swift closure captures](https://docs.swift.org/latest/documentation/the-swift-programming-language/closures/) · [Clang ARC blocks](https://clang.llvm.org/docs/AutomaticReferenceCounting.html#blocks) · [NSEvent.removeMonitor](https://developer.apple.com/documentation/appkit/nsevent/removemonitor(_:))

### Repeating timers

The run loop strongly holds a scheduled timer. A target-based timer holds its target, and a block-based timer can hold the owner through the block. Invalidate a repeating timer on the thread that installed it, including before replacement. A weak block capture can release the owner while leaving the timer scheduled. A one-shot timer invalidates after firing, so check that it can actually fire in the configured run-loop mode. [Foundation Timer](https://developer.apple.com/documentation/foundation/timer) · [Timer.invalidate](https://developer.apple.com/documentation/foundation/timer/invalidate())

**Bad ❌** The run loop keeps the timer and its target alive. Clearing the property alone cannot stop it.

```objc
self.timer = [NSTimer scheduledTimerWithTimeInterval:1.0
                                            target:self
                                          selector:@selector(refresh:)
                                          userInfo:nil
                                           repeats:YES];
```

**Good ✅** The window or session owner calls `stop` on the same thread that calls `start`. These UI methods run on the main thread.

```objc
- (void)start {
    [self stop];
    __weak typeof(self) weakSelf = self;
    self.timer = [NSTimer scheduledTimerWithTimeInterval:1.0
                                               repeats:YES
                                                 block:^(NSTimer *timer) {
        [weakSelf refresh:timer];
    }];
}

- (void)stop {
    [self.timer invalidate];
    self.timer = nil;
}
```

### Notification and observation registrations

The legacy block overload `addObserver(forName:object:queue:using:)` retains the copied callback and the opaque token until removal. Keep the token and unregister it from the same center, even for a weak capture. Selector-based registrations on iOS 9 or macOS 10.11 and later have automatic cleanup after observer deallocation. Explicit removal still ends delivery when a live observer leaves a session. Swift's KVO `NSKeyValueObservation` token invalidates on its own deinit, so check whether its change handler prevents the token owner from deinitializing. The typed notification `ObservationToken` has its own scope-based contract. Identify the overload before attributing a leak. [Block observer](https://developer.apple.com/documentation/foundation/notificationcenter/addobserver(forname:object:queue:using:)) · [Selector removal](https://developer.apple.com/documentation/foundation/notificationcenter/removeobserver(_:name:object:)) · [KVO token](https://developer.apple.com/documentation/foundation/nskeyvalueobservation/invalidate()) · [Typed notification token](https://developer.apple.com/documentation/foundation/notificationcenter/observationtoken)

**Bad ❌** The registration outlives the session and its block keeps `self` alive. The return value is the handle needed for removal.

```objc
[[NSNotificationCenter defaultCenter] addObserverForName:SessionDidChange
    object:nil queue:NSOperationQueue.mainQueue usingBlock:^(NSNotification *note) {
        [self refresh];
    }];
```

**Good ✅** Serialize registration and removal on the session's owning context. Keep the token for a matched removal before the next registration or at session end.

```objc
- (void)startObserving {
    [self stopObserving];
    __weak typeof(self) weakSelf = self;
    self.observation = [[NSNotificationCenter defaultCenter] addObserverForName:SessionDidChange
        object:nil queue:NSOperationQueue.mainQueue usingBlock:^(NSNotification *note) {
            [weakSelf refresh];
        }];
}

- (void)stopObserving {
    if (self.observation) {
        [[NSNotificationCenter defaultCenter] removeObserver:self.observation];
        self.observation = nil;
    }
}
```


A native registry may key a block by identity. Core Audio copies the listener block and retains the dispatch queue until the matching removal. Inspect the object, property address, queue and native block used at both calls. Calling add/remove with the same Swift closure variable can involve two conversions to an Objective-C block; test at the ABI boundary if identity is opaque. One auditable design stores one copied native block and its queue in a registration handle at add time, then removes that exact pair. Test watcher destruction as well as removal of a single device. A paired-call mock cannot establish release inside the real framework. [Core Audio add contract](https://developer.apple.com/documentation/coreaudio/audioobjectaddpropertylistenerblock%28_%3A_%3A_%3A_%3A%29) · [Core Audio remove contract](https://developer.apple.com/documentation/coreaudio/audioobjectremovepropertylistenerblock%28_%3A_%3A_%3A_%3A%29)

### Combine subscriptions

Follow the token through its storage to the subscriber. `AnyCancellable` calls `cancel()` on deinit, but a cycle can prevent that deinit. `assign(to:on:)` strongly retains the target until upstream completion or cancellation. Check both value and completion closures for `sink`, along with upstream operators that store closures. `assign(to: &$property)` ties cleanup to `@Published` storage and can fit a property-lifetime subscription. A session that needs earlier teardown needs an independently cancellable path. [AnyCancellable](https://developer.apple.com/documentation/combine/anycancellable) · [assign(to:on:)](https://developer.apple.com/documentation/combine/publisher/assign(to:on:)) · [assign(to:)](https://developer.apple.com/documentation/combine/publisher/assign(to:)) · [Swift closure captures](https://docs.swift.org/latest/documentation/the-swift-programming-language/closures/)

**Bad ❌** A long-lived publisher assigns to the object that stores its token. `value` belongs to the subscriber owner, and `values` below has `Failure == Never`.

```swift
subscription = values.assign(to: \.value, on: self)
```

**Good ✅** Cancel the predecessor on start and cancel the current token on session end. The value closure has no strong back-edge. Deliver values on the consumer's owning context.

```swift
func start(_ values: AnyPublisher<Int, Never>) {
    stop()
    subscription = values.sink { [weak self] value in
        self?.value = value
    }
}

func stop() {
    subscription?.cancel()
    subscription = nil
}
```

### Tasks and async streams

`Task {}` and `Task.detached` are unstructured. Losing the handle leaves the work running. A task releases its operation closure when it finishes, so establish a real finish path before flagging a strong capture. An indefinite loop, suspended `next()` or blocked continuation may retain the owner. `[weak self]` followed by a strong binding outside the loop, or `await self?.runForever()`, can hold it across the entire async call. Cancellation is cooperative. Read the underlying wait, callback producer and cancellation handler. For `AsyncStream`, inspect `continuation.onTermination` for producer teardown and `finish()` for producer completion. [Swift Concurrency](https://docs.swift.org/latest/documentation/the-swift-programming-language/concurrency/) · [Task closure lifetime and cancellation](https://developer.apple.com/documentation/swift/task) · [AsyncStream](https://developer.apple.com/documentation/swift/asyncstream) · [onTermination](https://developer.apple.com/documentation/swift/asyncstream/continuation/ontermination)

**Bad ❌** The strong binding lasts across waits for events. An idle or never-ending stream can keep the task suspended and the owner alive, preventing the owner's `deinit` from cancelling it. `events` is an input to the start method.

```swift
loop = Task { [weak self] in
    guard let self else { return }
    for await event in events {
        self.consume(event)
    }
}
```

**Good ✅** Supply the stream independently of the controller, capture the controller weakly, and borrow it only for synchronous consumption after each wait. The lifecycle owner serializes start and stop transitions and awaits stop before replacement when overlap would be unsafe. The stream adapter still owns cancellation of its upstream registration.

```swift
func start(events: AsyncStream<Int>) {
    guard loop == nil else { return }
    loop = Task { [weak self] in
        for await event in events {
            guard !Task.isCancelled, let self else { return }
            self.consume(event)
        }
    }
}

func stop() async {
    let active = loop
    active?.cancel()
    await active?.value
    loop = nil
}
```

### Dispatch sources

Inspect event, registration and cancellation handlers for ownership edges. Source cancellation is asynchronous and an active handler can finish. For a descriptor or Mach port owned by the source's setup, release it in the cancellation handler once dispatch is done with it. If setup fails before transferring ownership to the source, the acquiring scope still owns cleanup. [DispatchSourceProtocol](https://developer.apple.com/documentation/dispatch/dispatchsourceprotocol) · [Dispatch source cancellation handlers](https://developer.apple.com/library/archive/documentation/General/Conceptual/ConcurrencyProgrammingGuide/GCDWorkQueues/GCDWorkQueues.html)

**Bad ❌** The source handler retains its owner, and the dispatch source has no path to close the descriptor that it monitors.

```swift
watcher.setEventHandler { self.reload() }
watcher.activate()
source = watcher
```

**Good ✅** This fragment assumes `watcher` monitors a descriptor this session owns and `reload()` is safe on the source's queue. Register cleanup before activation. The lifecycle owner calls `stopWatching()`, and the handler captures the transferred descriptor by value.

```swift
watcher.setEventHandler { [weak self] in self?.reload() }
watcher.setCancelHandler { _ = close(fd) }
source = watcher
watcher.activate()

// In the serialized stop path:
source?.cancel()
source = nil
```

### SwiftUI view identity and effect lifetime

SwiftUI can recreate view values while keeping the same identity and state storage. `@StateObject` preserves one `ObservableObject` per declaring identity. Declare the object at the scope that owns it and pass it to children through `@ObservedObject` or the environment. With Observation, `@State` can own an `@Observable` model. Review constructors and `body` for acquisitions, including an observable model's default `@State` value, which can be evaluated during repeated view construction. A stable identity and side-effect-free construction avoid repeatedly installing registrations. Test disappearance and explicit or structural identity changes separately. [Demystify SwiftUI](https://developer.apple.com/videos/play/wwdc2021/10022/) · [StateObject](https://developer.apple.com/documentation/swiftui/stateobject) · [ObservedObject](https://developer.apple.com/documentation/swiftui/observedobject) · [State](https://developer.apple.com/documentation/swiftui/state)

**Bad ❌** Each appearance can start another unstructured listener with no cancellation handle.

```swift
content.onAppear {
    Task { await model.follow(id: id) }
}
```

**Good ✅** When listening is view-scoped, SwiftUI can cancel the modifier's task on disappearance and cancels and restarts it on an `id` change. `follow(id:)` must cooperate and tear down its producer without handing the work to an independent task.

```swift
content.task(id: id) {
    await model.follow(id: id)
}
```

For synchronous registration started by `onAppear`, trace the paired removal on `onDisappear` or the actual window or session owner. A model owned by the app or scene can intentionally outlive a view. Tie the registration to the lifetime it serves. [SwiftUI task(id:)](https://developer.apple.com/documentation/swiftui/view/task(id:name:priority:file:line:_:)) · [Demystify SwiftUI](https://developer.apple.com/videos/play/wwdc2021/10022/)

### Core Foundation and IOKit ownership

In C, a CF Create/Copy result is normally owned (+1) and a Get result is normally borrowed (+0). Use the actual API contract and headers, including ownership annotations and consuming arguments. Under Objective-C ARC, `__bridge` transfers no ownership, `__bridge_transfer` hands a +1 CF value to ARC, and `__bridge_retained` creates a +1 native reference that its receiver must balance. Bridge only compatible types. Annotated CF results imported as managed Swift types follow ARC. A Swift `Unmanaged<T>` value from an unannotated or indirect API still needs its contract checked. Use `takeRetainedValue()` to consume +1 once, or `takeUnretainedValue()` for +0. Trace retained opaque callback contexts through failed registration, unregister and the final callback. A `passRetained` context needs exactly one balancing release or ownership transfer when the native side is finished with it. [CF Ownership Policy](https://developer.apple.com/library/archive/documentation/CoreFoundation/Conceptual/CFMemoryMgmt/Concepts/Ownership.html) · [Clang bridged casts](https://clang.llvm.org/docs/AutomaticReferenceCounting.html#bridged-casts) · [Working with CF types in Swift](https://developer.apple.com/documentation/swift/working-with-core-foundation-types) · [Unmanaged](https://developer.apple.com/documentation/swift/unmanaged)

**Bad ❌** Bridging the owned copy to `NSString` leaves the original +1 unbalanced.

```objc
NSString *copyTitle(CFStringRef title) {
    return (__bridge NSString *)CFStringCreateCopy(kCFAllocatorDefault, title);
}
```

**Good ✅** Transfer the CF copy's +1 to ARC once.

```objc
NSString *copyTitle(CFStringRef title) {
    return (__bridge_transfer NSString *)CFStringCreateCopy(kCFAllocatorDefault, title);
}
```

IOKit user-space handles such as `io_service_t`, `io_iterator_t` and `IOIteratorNext` results require `IOObjectRelease` when owned. An `io_connect_t` created by `IOServiceOpen` is closed with `IOServiceClose`. `IOServiceGetMatchingService` consumes one reference to the matching dictionary and returns an owned service on success. The dictionary transfer and the service handle release are separate obligations. [IOObjectRelease](https://developer.apple.com/documentation/iokit/1514627-ioobjectrelease) · [IOServiceGetMatchingService](https://developer.apple.com/documentation/iokit/1514535-ioservicegetmatchingservice) · [IOServiceOpen](https://developer.apple.com/documentation/iokit/1514515-ioserviceopen) · [IOKit SDK header source](https://github.com/apple-oss-distributions/IOKitUser/blob/main/IOKitLib.h)

**Bad ❌** ARC cannot close an IOKit connection when the integer variable drops out of scope. The service also leaks on the early return.

```swift
let service = IOServiceGetMatchingService(kIOMainPortDefault, matching)
guard service != 0 else { return }
var connection: io_connect_t = 0
guard IOServiceOpen(service, mach_task_self_, 0, &connection) == KERN_SUCCESS else { return }
try readValues(connection)
```

**Good ✅** Bind cleanup to each successful acquisition. If `IOServiceOpen` fails, the service cleanup still runs. This scope borrows the connection for the read and then closes it even if the read throws.

```swift
let service = IOServiceGetMatchingService(kIOMainPortDefault, matching)
guard service != 0 else { return }
defer { _ = IOObjectRelease(service) }

var connection: io_connect_t = 0
guard IOServiceOpen(service, mach_task_self_, 0, &connection) == KERN_SUCCESS else { return }
defer { _ = IOServiceClose(connection) }

try readValues(connection)
```

## Detection

### Static

1. Pick a repeatable boundary such as a panel opening and closing, picking a new ID, a session ending, or one hardware read. Find the owning window/controller/model and every way the boundary ends, including early return, failed start, reopen and shutdown.
2. Draw strong arrows from framework roots, tokens, closures, task frames and parent objects. Name the exact registration or acquired handle. For each arrow or native +1, identify the call site that severs the edge and the context that can run it **before deinit**. Deinit is a sufficient boundary only if every owner reaches it and any thread or queue constraint is satisfied. [Swift ARC](https://docs.swift.org/swift-book/documentation/the-swift-programming-language/automaticreferencecounting/) · [Timer.invalidate](https://developer.apple.com/documentation/foundation/timer/invalidate())
3. Check native ownership against the SDK or imported Swift signature. Use Xcode's Clang retain-count analyzer for applicable Objective-C/C code and review the reported paths. Treat framework lifetimes and cooperating Swift task cancellation as source-tracing questions. [Xcode analyzer build settings](https://developer.apple.com/documentation/xcode/build-settings-reference) · [Clang analyzer checkers](https://clang.llvm.org/docs/analyzer/checkers.html) · [Swift Task](https://developer.apple.com/documentation/swift/task)

### Dynamic

- In a debug build of an authorized target, warm up, open and close or start and stop several times, and allow callbacks and asynchronous cancellation to drain. Count live instances of the type whose lifetime should end, active registrations and handles where applicable. A weak XCTest reference can verify object release after teardown. Count callbacks or registrations separately so a released model with a still-scheduled weak callback fails the relevant test. [Xcode memory use](https://developer.apple.com/documentation/xcode/gathering-information-about-memory-use) · [Leak tests and CI](../cross-cutting/14-testing.md)
- In Xcode's Memory Graph Debugger select a surviving instance and inspect who holds it. Enable Malloc Stack in the Run scheme when allocation sites will help. In Instruments Allocations, mark generations around repeated sessions and inspect surviving counts of the expected types after drain. Instruments Leaks or `leaks recording.memgraph` on an exported graph provides additional evidence for leaked heap blocks. A reachable timer, registry or task can retain an owner even if the leak scan reports zero. Native handles may require matching acquire/release events or handle counts. [Xcode memory graphs and Allocations](https://developer.apple.com/documentation/xcode/gathering-information-about-memory-use) · [WWDC24 Analyze heap memory](https://developer.apple.com/videos/play/wwdc2024/10173/) · [Native resource handles](../cross-cutting/11-resource-handles.md)
- For an Objective-C or Foundation-heavy tight loop, compare stable live counts after a local `@autoreleasepool` or Swift `autoreleasepool { ... }` drains. Temporary objects can inflate peak memory until pool drain. Persistent survivors with an owning edge need separate investigation. [Autorelease pool blocks](https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/MemoryMgmt/Articles/mmAutoreleasePools.html)

## How to apply

In a menu-bar window, suppose `showPanel` registers a global event monitor and saves its token. A notification can call `showPanel` while it is already visible. The second registration replaces the first token. `closePanel` removes the second token, leaving the first registration active, even if its handler captures the app delegate weakly. Confirm the source path from the notification, then simulate show → show → close with an inert monitor adapter and compare additions with removals. A memory graph can investigate any surviving controller but the registration counter establishes the unmatched monitor directly. Pass when show is idempotent or retires the prior registration, every successful registration has one removal, and cleanup can run from a live owner at close. [AppKit event monitoring](https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/EventOverview/MonitoringEvents/MonitoringEvents.html) · [NSEvent.removeMonitor](https://developer.apple.com/documentation/appkit/nsevent/removemonitor(_:))

## Resources

- [Swift ARC](https://docs.swift.org/swift-book/documentation/the-swift-programming-language/automaticreferencecounting/) and [Clang Objective-C ARC](https://clang.llvm.org/docs/AutomaticReferenceCounting.html) for ownership and bridging semantics.
- [Working with Core Foundation types](https://developer.apple.com/documentation/swift/working-with-core-foundation-types) and [IOKitLib.h](https://github.com/apple-oss-distributions/IOKitUser/blob/main/IOKitLib.h) for native resource contracts.
- [Static analysis method](../foundations/02-static-method.md), [tooling](../foundations/03-tools.md) and [Kotlin/Native interop](07-kotlin-native.md) for adjacent audits.

## Playbook checks

[ML-03](../playbook/15-static-audit.md#ml-03) · [ML-06](../playbook/15-static-audit.md#ml-06) · [ML-07](../playbook/15-static-audit.md#ml-07) · [ML-08](../playbook/15-static-audit.md#ml-08) · [ML-09](../playbook/15-static-audit.md#ml-09) · [ML-20](../playbook/15-static-audit.md#ml-20)
