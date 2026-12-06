# What grows after the work ends?

> **Category** · Foundations | **Stack** · All | **Lifetime** · Operation, session, process

## Profile

A leak claim names something still allocated, retained or reserved after its last legitimate use. A daemon can survive millions of small ownership mistakes. A one-shot command can lose a large allocation on a single error path. Record both **loss per event** and **events per process lifetime**. [Memcheck leak kinds](https://valgrind.org/docs/manual/mc-manual.html#mc-manual.leaks)

| Class | Example | Evidence to seek |
|---|---|---|
| Unreachable native storage | Last pointer overwritten before cleanup | Allocation site, surviving path, lost owner |
| Logical retention | Registry holds a dismissed screen | Long-lived root → registry → obsolete screen |
| Unbounded growth | One live cache entry per request ever seen | Key source, insertion rate, bound at steady load |
| Resource leak | Stream object dies with an outstanding database lease | Successful checkout, missing return, pool exhaustion |

## Leak patterns

**Bad ❌** A worker testing for duplicates keeps every distinct ID it has ever seen.

~~~python
seen = set()
def first_in_batch(event_id):
    first = event_id not in seen
    seen.add(event_id)
    return first
~~~

**Good ✅** When the contract is uniqueness *within one bounded batch*, give the set that lifetime.

~~~python
def process_batch(batch):
    seen = set()
    for event in batch:
        if event.id not in seen:
            seen.add(event.id)
            handle(event)
~~~

## Detection

### Static

Identify the work unit and the expected survivor set. For the example, the caller must bound the batch. If IDs need durable, global deduplication, moving the set changes the contract. Define a retention policy with the product owner.

### Dynamic

| Metric | What a rise suggests | Next discriminator |
|---|---|---|
| Live heap objects/bytes | More live allocations in the measured allocator or runtime | Compare end-of-cycle counts and retaining paths. Cumulative allocations measure traffic. [Apple TN2434](https://developer.apple.com/library/archive/technotes/tn2434/_index.html) |
| RSS | More physical pages resident for this process, including file mappings and shared pages | Split anonymous/file/shared regions. Summing RSS across processes counts some pages repeatedly. [Linux procfs](https://www.kernel.org/doc/html/latest/filesystems/proc.html) |
| Apple memory footprint | Memory charged to the process, including dirty and compressed/swapped memory | Compare VM Tracker categories with live allocations. Resident size and footprint answer different questions. [Apple VM Tracker](https://developer.apple.com/documentation/xcode/analyzing-the-memory-usage-of-your-metal-app) |
| Outstanding handles, workers, leases | A finite OS or pool resource is being consumed | Count the specific type at the same idle point. A service can exhaust descriptors with a level heap. [Resource handles](../cross-cutting/11-resource-handles.md) |

Take a warm baseline, repeat equal work, then release owners and let queues drain. Compare the **floor after each drain**. A rising peak with a flat floor points to temporary demand. A staircase that plateaus may represent cache fill or allocator capacity. A rising floor after warm-up merits a retaining path, outstanding handle, or insertion/removal count. Record sample interval, units, workload and the number of cycles before attributing growth. [Apple memory guidance](https://developer.apple.com/library/archive/documentation/Performance/Conceptual/ManagingMemory/) · [Apple heap analysis](https://developer.apple.com/videos/play/wwdc2024/10173/)

## How to apply

Write a falsifiable observation. For example, “After each disconnected client, the server retains one additional socket while active clients return to zero.” Choose the count and ownership boundary before choosing a profiler. For setup failures, count attempts and distinguish one-time loss from a retry loop.

## Resources

- [Failure-path analysis](02-static-method.md) and [matched-load experiments](../cross-cutting/14-testing.md)
- [Valgrind Memcheck](https://valgrind.org/docs/manual/mc-manual.html) and [Apple memory diagnostics](https://developer.apple.com/videos/play/wwdc2021/10180/)
