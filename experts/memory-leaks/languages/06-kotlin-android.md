# Activity, View and Composition Lifetimes in Kotlin on Android

> **Category** · Languages | **Stack** · Kotlin/JVM, Android Views, Jetpack Compose | **Lifetime** · process → ViewModel store, Activity, Fragment view, Composition, active UI subscription

## Profile

Establish which owner is supposed to survive rotation, backgrounding, back-stack removal or a change of screen input. A configuration change can recreate the `Activity` while its `ViewModel` stays in the same store. A Fragment instance can outlive its view and create another. Composition membership and Android lifecycle state are independent boundaries. [Activity lifecycle](https://developer.android.com/guide/components/activities/activity-lifecycle) · [Fragment lifecycle](https://developer.android.com/guide/fragments/lifecycle) · [ViewModel scope](https://developer.android.com/topic/libraries/architecture/viewmodel#scope) · [Compose side effects](https://developer.android.com/develop/ui/compose/side-effects)

| Work or state | Owner and end |
|---|---|
| Process-wide repository or service | Application lifetime. If it needs a process context, obtain it via `applicationContext`. Keep screen references out of dependencies and registered callbacks. [Context API](https://developer.android.com/reference/android/content/Context#getApplicationContext()) |
| Business work that survives rotation | The actual `ViewModelStoreOwner`, which may be an Activity, a navigation entry or another owner. `viewModelScope` is cancelled when the ViewModel is cleared. [ViewModel overview](https://developer.android.com/topic/libraries/architecture/viewmodel) |
| Activity-bound work or Fragment view-bound work | `lifecycleScope` is cancelled at `DESTROYED` for the chosen owner. Use `viewLifecycleOwner` for Fragment view work, and `repeatOnLifecycle(STARTED)` when the work should stop below `STARTED`. [Lifecycle coroutines](https://developer.android.com/topic/libraries/architecture/coroutines) · [Lifecycle API](https://developer.android.com/reference/kotlin/androidx/lifecycle/Lifecycle) |
| Composable listener, coroutine or state | Composition membership and effect keys govern disposal and restart. For paired start/stop work that must also stop in the background, `LifecycleStartEffect` runs its `onStopOrDispose` cleanup on stop or exit from Composition. [Compose side effects](https://developer.android.com/develop/ui/compose/side-effects) · [Lifecycle in Compose](https://developer.android.com/topic/libraries/architecture/lifecycle) |

## Leak patterns

The snippets use illustrative app types such as `StatusSource` and `FragmentFeedBinding`.

### A longer-lived owner retains a screen

Trace an `Activity`, `View`, binding or callback from its creation to every field and registry that can keep it alive. A ViewModel should hold UI data and business dependencies. Check for indirect captures inside listeners, lambdas and context wrappers. Use an application context for process-scoped operations such as resolving a cache directory, and keep themed views and window operations with the current UI. [Android architecture recommendations](https://developer.android.com/topic/architecture/recommendations) · [Context API](https://developer.android.com/reference/android/content/Context#getApplicationContext()) · [Android heap dump guide](https://developer.android.com/studio/profile/capture-heap-dump)

**Bad ❌**

```kotlin
object CoverDirectory {
    lateinit var activity: Activity

    fun directory(): File = File(activity.cacheDir, "covers")
}
```

**Good ✅**

```kotlin
class CoverDirectory(context: Context) {
    val directory: File = File(context.applicationContext.cacheDir, "covers")
}
```

The good version keeps a `File` value. In the bad version, if initialization runs only once, the object holds the original Activity across every subsequent rotation.

### A Fragment retains its old view or its collector

Clear a stored binding at `onDestroyView()` and detach adapters or listeners that have another owner. A fragment-wide coroutine can keep a previously captured binding even after the field is cleared. `GlobalScope` has no parent `Job` to cancel its children as a group. Use a scope rooted in the view for rendering. Use an owned scope for longer-running work, propagate `CancellationException`, and verify that blocking calls and loops can actually stop. [View binding](https://developer.android.com/topic/libraries/view-binding#fragments) · [Fragment lifecycle](https://developer.android.com/guide/fragments/lifecycle#fragment-view-destroyed) · [GlobalScope](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-global-scope/) · [Coroutine cancellation](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/cancel.html)

**Bad ❌** Fragment members keep the binding and start a collector outside the view lifecycle.

```kotlin
private lateinit var binding: FragmentFeedBinding

override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
    binding = FragmentFeedBinding.bind(view)
    val boundView = binding
    GlobalScope.launch(Dispatchers.Main) {
        model.uiState.collect { render(boundView, it) }
    }
}
```

**Good ✅** One collector per view generation. Binding stays local when all its uses fit within that owner.

```kotlin
override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
    val binding = FragmentFeedBinding.bind(view)
    val owner = viewLifecycleOwner
    owner.lifecycleScope.launch {
        owner.repeatOnLifecycle(Lifecycle.State.STARTED) {
            model.uiState.collect { render(binding, it) }
        }
    }
}
```

Install the repeating block once per view at `onViewCreated`. For parallel collections, put each `collect` in its own child `launch` inside the block. In Android Compose, `StateFlow.collectAsStateWithLifecycle()` uses `STARTED` by default, while `collectAsState()` follows the Composition. If a Fragment hosts a `ComposeView`, verify its `ViewCompositionStrategy` against the actual host, such as `DisposeOnViewTreeLifecycleDestroyed` for a Fragment view. [Lifecycle API](https://developer.android.com/reference/kotlin/androidx/lifecycle/Lifecycle) · [Lifecycle-aware Compose collection](https://developer.android.com/reference/kotlin/androidx/lifecycle/compose/collectAsStateWithLifecycle.composable) · [Compose state](https://developer.android.com/develop/ui/compose/state#other-supported-types-of-state) · [ComposeView disposal](https://developer.android.com/develop/ui/compose/migrate/interoperability-apis/compose-in-views#composition-strategy)

### A Flow collector stops, but its producer still owns a callback

Check both the UI collector and the scope passed to `shareIn` or `stateIn`. `SharingStarted.WhileSubscribed` can stop the upstream after the last subscriber and configured timeout. Its default replay expiration retains cached values while the shared flow remains reachable. Keep UI objects out of emissions and decide whether the producer and its cache should survive inactive UI. For a `callbackFlow` bridge, release the exact registration at cancellation or close. Verify how the callback API serializes registration and unregistration, including their required thread. [SharingStarted.WhileSubscribed](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-sharing-started/-companion/-while-subscribed.html) · [shareIn](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/share-in.html) · [callbackFlow](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/callback-flow.html)

**Bad ❌** The producer waits indefinitely and cancellation leaves its listener in the external registry.

```kotlin
fun StatusSource.updates(channel: String): Flow<Status> = callbackFlow {
    val listener: (Status) -> Unit = { trySend(it) }
    addListener(channel, listener)
    awaitCancellation()
}
```

**Good ✅** The bridge unregisters the same listener on the same source and channel.

```kotlin
fun StatusSource.updates(channel: String): Flow<Status> = callbackFlow {
    val listener: (Status) -> Unit = { trySend(it) }
    addListener(channel, listener)
    awaitClose { removeListener(channel, listener) }
}
```

### A Compose acquisition follows the wrong keys

`remember` keeps an object across recompositions and forgets it on removal. An external registry can still hold it after that. Key `DisposableEffect` on the owner and inputs that define the registration. Use `rememberUpdatedState` for behavior that may change without replacing that registration. For suspending work tied to a changing input, use `LaunchedEffect(input)` so a key change cancels the previous child and starts a new one. Use `rememberCoroutineScope()` for event-handler launches tied to Composition membership. All such cancellations still depend on cooperative work. [Compose state](https://developer.android.com/develop/ui/compose/state) · [Side effects and restart keys](https://developer.android.com/develop/ui/compose/side-effects#restarting-effects) · [Coroutine cancellation](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/cancel.html)

**Bad ❌** Replacing the source or channel creates a new registration while the old registry entry still captures the callback.

```kotlin
remember(source, channel) {
    source.addListener(channel, onStatus)
}
```

**Good ✅** The disposer closes over the old source, channel and listener. Callback changes alone keep the subscription.

```kotlin
val currentOnStatus by rememberUpdatedState(onStatus)
DisposableEffect(source, channel) {
    val listener: (Status) -> Unit = { currentOnStatus(it) }
    source.addListener(channel, listener)
    onDispose { source.removeListener(channel, listener) }
}
```

Review constant keys such as `LaunchedEffect(Unit)` against captured values. A one-time effect for the same call site can be intentional. When the source or record identity determines the job, use that identity as a key. For a lazy list, also inspect item keys so moving a row preserves the intended item identity. [Restarting effects](https://developer.android.com/develop/ui/compose/side-effects#restarting-effects) · [Compose lifecycle](https://developer.android.com/develop/ui/compose/lifecycle)

## Detection

### Static

- Start with one screen and its Android host. Follow screen state through its actual ViewModel store, dependency-injection registrations, Flow adapters and every callback that crosses a lifetime. Read the acquisition and the exact teardown together, including early cancellation and recreation.
- Check the module's Android lint configuration for `StaticFieldLeak`, including baselines and suppressions. The detector flags certain static context references. A clean run leaves custom registries, escaped closures and teardown paths to source review. The module's `lint` Gradle task runs Android lint if available in the checkout. [Android lint](https://developer.android.com/studio/write/lint) · [StaticFieldLeak implementation](https://android.googlesource.com/platform/tools/base/+/570e0644661734c97c646e96119b3181b25c8bc9/lint/libs/lint-checks/src/main/java/com/android/tools/lint/checks/LeakDetector.kt)
- Check the installed detekt version and configuration for `GlobalCoroutineUsage` and `SuspendFunSwallowedCancellation`. Inspect type-resolution setup where required. Follow the actual scope and cleanup calls to cover wrappers and manually created jobs. [detekt coroutine rules](https://detekt.dev/docs/rules/coroutines/)

### Dynamic

1. In a debug build, reproduce one boundary at a time. Rotate for an Activity recreation, navigate so the Fragment view is destroyed or the ViewModel store is cleared, background to cross below `STARTED`, or change a Compose input while its call site stays mounted. Verify that the expected transition actually occurred. [Activity lifecycle](https://developer.android.com/guide/components/activities/activity-lifecycle) · [Fragment lifecycle](https://developer.android.com/guide/fragments/lifecycle) · [Compose side effects](https://developer.android.com/develop/ui/compose/side-effects)
2. With LeakCanary installed through `debugImplementation`, inspect retained destroyed Activities, Fragment views and cleared ViewModels. Watch custom objects at their own teardown boundary, using the API of the installed LeakCanary version. After teardown and idle, inspect the reported strong reference chain and find its first app-owned edge. Repeat the same transitions and compare retired generations. [LeakCanary setup](https://square.github.io/leakcanary/getting_started/) · [Detection and heap analysis](https://square.github.io/leakcanary/fundamentals-how-leakcanary-works/) · [Fixing a leak](https://square.github.io/leakcanary/fundamentals-fixing-a-memory-leak/)
3. Use an Android Studio heap dump when you need to inspect fields and retained size. For work that might continue without retaining the UI, count active upstream registrations or jobs from acquire through teardown, after configured sharing timeouts. One heap dump can show a retained object and its path. Compare counts across matched iterations to distinguish delayed cleanup from accumulation. [Android Studio heap dumps](https://developer.android.com/studio/profile/capture-heap-dump) · [SharingStarted.WhileSubscribed](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-sharing-started/-companion/-while-subscribed.html)

## How to apply

1. Write down the expected end per resource. Common boundaries are `ON_STOP`, `onDestroyView`, Activity destruction, store clearing, key replacement and composition exit.
2. Name the retaining path and the lifecycle mismatch. For example, an application-scoped status source holds a listener that captures a binding from a destroyed view. The expected release is unregistering the listener at `onDestroyView`, on key replacement, or when collection reaches `awaitClose`, depending on its acquisition site.
3. Fix the retaining edge. For the status listener, replace the registration at the owning boundary and verify one expected active listener after recreation, no active listener after teardown and no retired view reachable through that registry. Review both the consumer and shared upstream policy when a Flow connects them.

## Resources

- [Android ViewModel overview](https://developer.android.com/topic/libraries/architecture/viewmodel)
- [Android Fragment lifecycle](https://developer.android.com/guide/fragments/lifecycle)
- [Compose side-effect API guide](https://developer.android.com/develop/ui/compose/side-effects)
- [Kotlin callbackFlow API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/callback-flow.html)
- [LeakCanary leak detection in UI tests](https://square.github.io/leakcanary/ui-tests/)

## Playbook checks

[ML-06](../playbook/15-static-audit.md#ml-06) · [ML-08](../playbook/15-static-audit.md#ml-08) · [ML-09](../playbook/15-static-audit.md#ml-09) · [ML-17](../playbook/15-static-audit.md#ml-17)
