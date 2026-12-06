# Kotlin/Native and iOS ownership

> **Category** · Languages | **Stack** · Kotlin Multiplatform, Kotlin/Native, Swift/Objective-C, Compose Multiplatform, SKIE | **Lifetime** · iOS scene, controller, composition, collection, native callback

## Profile

Kotlin/Native traces from roots in a shared heap. It can reclaim an unreachable Kotlin-only cycle. Swift and Objective-C use ARC, so a strong cycle that crosses the bridge can keep both sides alive. Follow the Swift strong reference to the exported Kotlin object, the Kotlin reference to the imported object or block, and the reference back to Swift. [Kotlin/Native memory management](https://kotlinlang.org/docs/native-memory-manager.html) · [Kotlin ARC integration](https://kotlinlang.org/docs/native-arc-integration.html#retain-cycles)

A Swift object held through Kotlin can outlive its last Swift use until Kotlin collects and the bridge releases it. An acyclic chain alternating between Kotlin and Swift can require multiple collections. Release through the bridge can occur on the main queue or on a GC thread, depending on how the object crossed the bridge and the runtime configuration. Use the actual owner’s teardown to stop thread-affine resources. [Kotlin ARC integration](https://kotlinlang.org/docs/native-arc-integration.html#garbage-collection-and-lifecycle)

## Leak patterns

### A Swift capture closes the cycle

This Objective-C export example assumes a Kotlin `ScreenModel` with `var onChange: (() -> Unit)? = null` and delivery on the UI thread. Swift sees the callback as returning `KotlinUnit`. The Swift controller owns the model and the model owns the bridged Swift closure. [Kotlin Objective-C function type mappings](https://kotlinlang.org/docs/native-objc-interop.html#function-types)

**Bad ❌** The closure strongly captures the controller that owns the model.

```swift
// Inside the UIViewController subclass that owns model.
func startObserving() {
    model.onChange = {
        self.view.setNeedsLayout()
        return KotlinUnit()
    }
}
```

**Good ✅** The closure holds the controller weakly. The screen owner calls `stopObserving()` on permanent removal or replacement. For a shared model with concurrent screens, use per-subscriber tokens and remove the matching registration.

```swift
func startObserving() {
    model.onChange = { [weak self] in
        self?.view.setNeedsLayout()
        return KotlinUnit()
    }
}

func stopObserving() {
    model.onChange = nil
}
```

Apply the same reasoning to a stored Swift delegate or completion block. Follow the retention policy to its declaration and inspect captures transitively. A weak capture breaks that retaining edge. Unregistering at the boundary also stops callbacks to dead screens. [Kotlin ARC integration](https://kotlinlang.org/docs/native-arc-integration.html#retain-cycles)

### C holds a Kotlin object through a callback handle

`StableRef.create(value)` keeps a Kotlin object available to C through `asCPointer()`. The callback retrieves it with `asStableRef<T>().get()`. The owning code disposes the handle once, after C has finished using the pointer. A `staticCFunction` callback cannot capture variables, so trace its user-data argument as a separate lifetime. [Kotlin C interoperability](https://kotlinlang.org/docs/native-c-interop.html#callbacks) · [StableRef API](https://kotlinlang.org/api/core/kotlin-stdlib/kotlinx.cinterop/-stable-ref/)

The examples assume `callC` invokes callbacks synchronously and returns with no outstanding use of the context. `Handler` is the application's callback state. They use `kotlinx.cinterop` with `ExperimentalForeignApi` opt-in.

**Bad ❌** The C operation returns and the handle remains live.

```kotlin
fun invokeWithContext(handler: Handler, callC: (COpaquePointer) -> Unit) {
    val ref = StableRef.create(handler)
    callC(ref.asCPointer())
}
```

**Good ✅** Release the handle on return and on a Kotlin failure.

```kotlin
fun invokeWithContext(handler: Handler, callC: (COpaquePointer) -> Unit) {
    val ref = StableRef.create(handler)
    try {
        callC(ref.asCPointer())
    } finally {
        ref.dispose()
    }
}
```

- For asynchronous registration, keep the handle until unregister has stopped new callbacks and any in-flight use has finished. Read the foreign contract to find that boundary and who owns cleanup if registration fails. [Kotlin C interoperability](https://kotlinlang.org/docs/native-c-interop.html#pass-user-data-to-callbacks)
- Pair `nativeHeap` allocations with `nativeHeap.free`. For synchronous borrowing, use `memScoped` or `usePinned` and keep pointer use inside the scope. Follow the acquisition contract of foreign allocations, Core Foundation references and other handles to the matching release or documented ownership transfer. [Kotlin C interoperability](https://kotlinlang.org/docs/native-c-interop.html#memory-allocation) · [Kotlin usePinned API](https://kotlinlang.org/api/core/kotlin-stdlib/kotlinx.cinterop/use-pinned.html) · [Core Foundation ownership policy](https://developer.apple.com/library/archive/documentation/CoreFoundation/Conceptual/CFMemoryMgmt/Concepts/Ownership.html)

### Composition, native view and host have distinct lifetimes

`ComposeUIViewController` can host multiple Compose destinations. Check which lifetime owns each effect or handle. Leaving composition or changing keys disposes a `DisposableEffect` and cancels a `LaunchedEffect`. Work launched into another scope has that scope's lifetime. For a UIKit node's own resources, `UIKitView` and `UIKitViewController` offer `onRelease` on permanent removal and `onReset` for rebinding a reused instance. [Compose effects](https://developer.android.com/develop/ui/compose/side-effects) · [UIKitView source](https://github.com/JetBrains/compose-multiplatform-core/blob/jb-main/compose/ui/ui/src/iosMain/kotlin/androidx/compose/ui/viewinterop/UIKitView.ios.kt) · [UIKitViewController source](https://github.com/JetBrains/compose-multiplatform-core/blob/jb-main/compose/ui/ui/src/iosMain/kotlin/androidx/compose/ui/viewinterop/UIKitViewController.ios.kt)

Here `PreviewView` is an application `UIView` subclass whose `start()` and `stop()` own a native preview subscription. `stop()` detaches the callback and ends the subscription on its required queue.

**Bad ❌** The interop view starts a subscription and there is no corresponding stop at its removal.

```kotlin
UIKitView(factory = { PreviewView().also { it.start() } })
```

**Good ✅** The permanent removal callback tears down what the factory started.

```kotlin
UIKitView(
    factory = { PreviewView().also { it.start() } },
    onRelease = { it.stop() },
)
```

If work must stop while hidden, tie it to the visibility boundary too. Compose's iOS lifecycle maps `viewDidDisappear` to `ON_STOP` and leaving the window hierarchy to `ON_DESTROY`. For extra app-owned cleanup around a Compose controller, use SwiftUI's `dismantleUIViewController` or the explicit UIKit host removal path. A custom container removes child constraints, the child’s view and the controller containment after `willMove(toParent: nil)`, then clears app-owned references. [Compose Multiplatform iOS lifecycle](https://kotlinlang.org/docs/multiplatform/compose-lifecycle.html#ios) · [SwiftUI dismantleUIViewController](https://developer.apple.com/documentation/swiftui/uiviewcontrollerrepresentable/dismantleuiviewcontroller%28_%3Acoordinator%3A%29) · [UIKit container removal](https://developer.apple.com/documentation/uikit/creating-a-custom-container-view-controller)

### SKIE collection ends but its producer can outlive it

With SKIE Flow interop enabled, Swift consumes the generated `AsyncSequence`. Cancelling the Swift task cancels bridged Kotlin collection. Cancellation from Kotlin also propagates through the bridge, with the Swift loop ending without a Kotlin `CancellationException`. A `StateFlow` has no normal completion. An upstream shared with `stateIn` or `shareIn` has its own scope and start/stop policy. Follow its owner separately from the collector. [SKIE Flow interop](https://skie.touchlab.co/features/flows) · [StateFlow](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-state-flow/) · [SharingStarted.WhileSubscribed](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-while-subscribed.html)

**Bad ❌** A SwiftUI appearance starts a task on each entry and discards the cancellation handle. Prior tasks can remain suspended in collection.

```swift
Content()
    .onAppear {
        Task {
            for await state in model.states {
                render(state)
            }
        }
    }
```

**Good ✅** SwiftUI owns collection for this view and restarts it when `modelID` changes. Use the identity of the source for that key. In UIKit, store the task, cancel it when the owner ends or replaces the subscription, and avoid holding the controller strongly across the loop's suspension. [SwiftUI task(id:)](https://developer.apple.com/documentation/swiftui/view/task%28id%3Aname%3Apriority%3Afile%3Aline%3A_%3A%29) · [Swift Task](https://developer.apple.com/documentation/swift/task)

```swift
Content()
    .task(id: modelID) {
        for await state in model.states {
            render(state)
        }
    }
```

On the Kotlin side, match an instance-owned `CoroutineScope` to cancellation at the instance's end. Cancellation is cooperative. Check for long non-suspending loops and the foreign API's own stop mechanism. When removal must wait for child cleanup, use job completion as the boundary. For `callbackFlow`, verify that `awaitClose` unregisters the actual callback on cancellation or completion and respects the foreign API's concurrency contract. For a shared producer, read its owning scope, last-subscriber stop timeout and replay expiration. `WhileSubscribed` keeps replay by default, so also inspect what the latest or replayed value retains. [Kotlin CoroutineScope](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-coroutine-scope/) · [Cooperative cancellation](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/cancel.html) · [callbackFlow](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/callback-flow.html) · [SharingStarted.WhileSubscribed](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-while-subscribed.html)

## Detection

### Static

1. Pick a repeatable boundary such as pop, dismissal, host replacement, changed composition key, cancellation or failed C registration. Map `commonMain`, the Native source set, cinterop declarations and the Swift or Objective-C host. Read the framework export and project’s SKIE configuration before assuming the cancellation contract. [Kotlin C interoperability](https://kotlinlang.org/docs/native-c-interop.html#bindings) · [SKIE coroutines configuration](https://skie.touchlab.co/configuration/coroutines)
2. Record the concrete owning edges and entry points. Expand callback captures, delegates, foreign user data and cached value types. Trace detach or release through error, normal stop and replacement. If a scope cancels or a C token unregisters, identify what can still be active until completion.

### Dynamic

1. Warm up a diagnostic build, then repeat start and teardown with equal idle periods. Track surviving screens via a weak Swift reference or deinit probe, and log matching counts for registrations, native handles, Swift tasks, Kotlin collectors and producer starts/stops. Allow bridged deinit and multiple GC cycles before comparing samples. In a cancellation test, exercise cancellation from Swift and Kotlin independently. [Kotlin ARC integration](https://kotlinlang.org/docs/native-arc-integration.html#garbage-collection-of-swift-and-kotlin-objects-chains) · [SKIE Flow interop](https://skie.touchlab.co/features/flows)
2. Use Xcode's Memory Graph and Instruments Allocations generations to inspect native survivors and reference edges visible to those tools. Correlate with the source trace at the Kotlin boundary. A clean Leaks scan leaves strongly reachable but unused objects undiagnosed. [Apple memory measurement](https://developer.apple.com/documentation/xcode/gathering-information-about-memory-use?changes=_7) · [Apple memory change guidance](https://developer.apple.com/documentation/xcode/making-changes-to-reduce-memory-use)
3. In an isolated test, sample the Kotlin heap after collection with `kotlin.native.runtime.GC.collect()` and `GC.lastGCInfo?.memoryUsageAfter?.get("heap")?.totalObjectsSizeBytes`. Check the project's compiler for this unstable runtime API and its opt-ins. Enable `-Xruntime-logs=gc=info` to inspect GC and root-set trends. VM Tracker can show Kotlin allocator regions under the documented mmap, paging and tagging configuration. Tagged VM regions and post-GC object bytes measure different things. [Kotlin memory manager](https://kotlinlang.org/docs/native-memory-manager.html#monitor-memory-consumption) · [Kotlin GC API](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.native.runtime/-g-c/) · [MemoryUsage API](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.native.runtime/-memory-usage/)
4. If stable refs rise during a hot interop loop, try a short diagnostic run with a per-iteration `autoreleasepool` around temporary Objective-C work. Compare the count after the workload drains. A sustained rise after draining calls for a retention trace. [Kotlin ARC integration](https://kotlinlang.org/docs/native-arc-integration.html#objective-c-objects-lifecycle)

## How to apply

For a screen leak after pop, start where Swift creates the Compose controller. Trace removal, then the destination's effect cleanup, then any flow or native callback kept outside the composition. Record one path per owner, such as `Swift screen → collection task → SKIE → callbackFlow → native registration`. If teardown cancels the task and unregisters the callback but new entries still retain screens, inspect the shared producer's scope and replay for captured UI state. If only process memory stays high, compare surviving instance counts and Kotlin object bytes with allocator regions before assigning a leak. See [the static method](../foundations/02-static-method.md) and [leak signals](../foundations/01-leak-signals.md).

## Resources

- [JetBrains Kotlin/Native memory management](https://kotlinlang.org/docs/native-memory-manager.html), [ARC integration](https://kotlinlang.org/docs/native-arc-integration.html), and [C interoperability](https://kotlinlang.org/docs/native-c-interop.html)
- [JetBrains Compose UIKit integration](https://kotlinlang.org/docs/multiplatform/compose-uikit-integration.html), [SwiftUI integration](https://kotlinlang.org/docs/multiplatform/compose-swiftui-integration.html), and [Multiplatform lifecycle mapping](https://kotlinlang.org/docs/multiplatform/compose-lifecycle.html)
- [Touchlab SKIE Flows](https://skie.touchlab.co/features/flows) and [coroutines interop configuration](https://skie.touchlab.co/configuration/coroutines)
- [Swift and Objective-C ownership](05-swift-objc.md) and [Android Kotlin lifecycle](06-kotlin-android.md)

## Playbook checks

[ML-03](../playbook/15-static-audit.md#ml-03) · [ML-08](../playbook/15-static-audit.md#ml-08) · [ML-09](../playbook/15-static-audit.md#ml-09) · [ML-10](../playbook/15-static-audit.md#ml-10) · [ML-17](../playbook/15-static-audit.md#ml-17)
