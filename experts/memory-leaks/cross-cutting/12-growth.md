# Unbounded Growth

> **Category** · Cross-cutting | **Stack** · service, daemon and UI | **Lifetime** · cache, history, queue or log retention

## Profile

A reachable data structure grows when its owner retains more entries or larger values than its operating budget permits. For each container, prove the peak entry count, bytes per entry, aggregate bytes across all owners, and duration of retention. For nested caches, include the number of outer keys. Include in-flight operations, pending producers, retries, copied views, indexes and temporary buffers that retain copies or references.

| Structure | Bound to establish |
|---|---|
| ID, PID or timestamp map | Bound distinct key insertions and per-key value size. Look up or evict process state by incarnation where reused PIDs matter. A bounded current process list says little about a map that accumulates across successive process lists. |
| Cache with expiry | Require a count or weight cap when arbitrary arrivals fit inside the expiry window. Distinguish expiry at lookup from physical removal during idle. Caffeine performs expiry maintenance during writes and some reads. Configure a scheduler when prompt idle removal matters. Its weights are recorded at insertion or update, and size or weight can temporarily exceed the threshold during eviction. Allow for that overshoot in a peak budget. [Caffeine eviction](https://github.com/ben-manes/caffeine/wiki/Eviction), [Caffeine builder API](https://github.com/ben-manes/caffeine/blob/master/caffeine/src/main/java/com/github/benmanes/caffeine/cache/Caffeine.java) |
| History or ring | Require an overwrite or deletion rule and a bound on record size. For an age window, also require a bound on arrivals in that window. Count both stored data and any decoded materialized copy. A Python `deque(maxlen=N)` discards older entries on append and bounds item count. [Python collections](https://docs.python.org/3/library/collections.html#collections.deque) |
| Work or retry queue | Establish a capacity, a maximum payload size and a full-queue policy. Include waiting producers, queued retries and concurrent workers. Python `queue.Queue(maxsize=N)` bounds queued item count for positive `N`. Default `maxsize=0` and `SimpleQueue` allow unbounded insertion. [Python queue](https://docs.python.org/3/library/queue.html) |
| Logs | Bound the memory buffer, active file, archive sizes, archive count and number of streams. Inspect the deployed rotation schedule and writer reopen behavior. Periodic size checks permit overshoot between invocations. Include the maximum write rate, missed-run behavior and continuous writer using an old file. [logrotate manual](https://github.com/logrotate/logrotate/blob/main/logrotate.8.in), [macOS newsyslog.conf](https://github.com/apple-oss-distributions/syslog/blob/main/newsyslog/newsyslog.conf.5) |

## Leak patterns

**Bad ❌** Every sample is appended to a long-lived history.

```python
history = []

def record(sample: bytes) -> None:
    history.append(sample)
```

**Good ✅** Give the history a fixed entry capacity, reject oversized records and choose overwriting because the use case only needs recent samples.

```python
from collections import deque

history: deque[bytes] = deque(maxlen=256)

def record(sample: bytes) -> None:  # standalone immutable encoded record
    if len(sample) > 1024:
        raise ValueError("history record is too large")
    history.append(sample)
```

The history owns at most 256 KiB of record payload plus object and container overhead. Apply the same reasoning to readers and upstream decoding if they retain their own copies. [Python collections](https://docs.python.org/3/library/collections.html#collections.deque)

## Detection

### Static

- Read constructors, every insertion or resizing call, rules for removal and configuration inheritance. Determine whether writes are serialized so concurrent inserts obey the intended bound. Trace policy bypasses in errors, retries, administrative imports and fan-out.
- For expiry, read scheduler startup, error handling and shutdown. Test the assumption that an entry will be removed when traffic stops. For overload, trace reject, drop, coalesce or backpressure behavior through clients and retries. For logs, verify that the rotation configuration is installed and that the writer will release an archived file.
- Write the arithmetic. For a strict cap of 256 entries × 1 KiB × 10 owners, stored payload is at most 2.5 MiB. Add measured or bounded overhead and temporary copies separately. For a time-only policy with maximum arrivals `R` per second and verified removal lag `L` seconds, a `T` second window needs capacity for arrivals over `T + L`, including bursts. Mark unknown inputs before assigning a byte budget.


For a ten-minute history, append many distinct measurements with the *same* timestamp. Expiry alone retains all of them. A count bound requires an independent cap, a bounded arrival rate on the clock used for expiry, or one retained value per bucket. Repeat after a wall-clock adjustment and check the last permitted bucket at both window endpoints. For an append-only audit log or durable deduplication index, state the retention requirement and its disk cost. Loading and copying the complete persisted history on each event is a separate memory obligation.

### Dynamic

Run distinct-key churn with small and maximum allowed values, sustained overload, an idle period beyond configured expiry, and failure or retry bursts. Record current and high-water entries, payload bytes, pending producer count and eviction, drop or rejection counters. Inject a clock for expiry tests. For log rotation record bytes across active files and archives, confirm the writer switches to the active file after forced rotation in the fixture, and test behavior when rotation is delayed. [Caffeine ticker and scheduler](https://github.com/ben-manes/caffeine/wiki/Eviction), [logrotate manual](https://github.com/logrotate/logrotate/blob/main/logrotate.8.in)

## How to apply

A process sampler records history per PID. Read both the outer PID map and each inner history. If each history holds 60 samples but visited PIDs are never removed, unique PID churn makes the total grow. Bound and evict outer keys independently, or rebuild the map from the live snapshot when past processes are irrelevant. Confirm by cycling through more distinct process identities than the intended cap and measuring outer keys and retained sample bytes after drain.

## Resources

- [Leak signals and baselines](../foundations/01-leak-signals.md), [Testing budgets](14-testing.md)
- [Caffeine eviction and testing time](https://github.com/ben-manes/caffeine/wiki/Eviction), [Python queue](https://docs.python.org/3/library/queue.html), [Python deque](https://docs.python.org/3/library/collections.html#collections.deque), [logrotate manual](https://github.com/logrotate/logrotate/blob/main/logrotate.8.in)

## Playbook checks

[ML-11](../playbook/15-static-audit.md#ml-11) · [ML-12](../playbook/15-static-audit.md#ml-12) · [ML-20](../playbook/15-static-audit.md#ml-20)
