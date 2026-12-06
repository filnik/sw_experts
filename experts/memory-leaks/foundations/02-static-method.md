# Trace an acquisition to its last owner

> **Category** · Foundations | **Stack** · All | **Lifetime** · Success, partial setup, replacement, cancellation and shutdown

## Profile

Start at a repeatable boundary such as accepting a client, opening a screen, waking a daemon or retrying setup. Mark which successful action creates an obligation. Draw each transfer and identify the code that can still discharge it after the initiating function returns. Trace the boundary from both ends. [Clang Static Analyzer](https://clang-analyzer.llvm.org/) · [Swift ARC](https://docs.swift.org/swift-book/documentation/the-swift-programming-language/automaticreferencecounting/)

## Leak patterns

**Bad ❌** The second acquisition can fail while the first remains owned by this invocation.

~~~c
char *row = malloc(width);
if (!row) return -1;
FILE *in = fopen(path, "r");
if (!in) return -1;
int rc = parse(in, row, width);
fclose(in);
free(row);
return rc;
~~~

**Good ✅** Unwind the completed prefix of setup, including the branch that returns to the retry loop.

~~~c
char *row = malloc(width);
if (!row) return -1;
FILE *in = fopen(path, "r");
int rc = -1;
if (in) {
    rc = parse(in, row, width);
    fclose(in);
}
free(row);
return rc;
~~~

Here the caller supplies a positive width, and parse borrows both arguments. A consuming parser would change the release obligation. [POSIX fopen](https://pubs.opengroup.org/onlinepubs/9799919799/functions/fopen.html) · [POSIX free](https://pubs.opengroup.org/onlinepubs/9799919799/functions/free.html)

## Detection

### Static

1. **Map the lifecycle.** Name creator, long-lived root, borrowers, expected teardown and every caller that can start again. Include lifecycle hooks invoked by the framework. For an effect, trace key changes as well as unmount. [React effect lifecycle](https://react.dev/learn/lifecycle-of-reactive-effects)
2. **Walk each outcome.** Inspect early return, thrown error, failed second acquisition, cancelled await, timeout, retry, replacement and teardown. For an ownership transfer, follow the recipient's release and check what happens if transfer fails. Record file and line for both edges.
3. **Prove bounds.** List each long-lived collection keyed by time, ID, PID or path, including sibling sets used for deduplication. Find the writer and the *executed* removal path. Bound outer keys, values per key, maximum payload and pending writers. Test the argument against unique-key churn and a slow consumer.
4. **Follow live work.** For every timer, task and subscription, follow the handle to stop and then to completion. Can teardown run while the callback still owns the object? Which wait wakes up? Does the same token reach unregister?
5. **Test alternative explanations.** A borrowed result, bounded single instance, cleanup in a wrapper or framework disposal can resolve a match. If a necessary caller or external lifetime contract is missing, record an open question and its decision dependency.

### Dynamic

Pick one counter for the obligation and one teardown event. For the C example, repeatedly fail file open **after** allocation, return to idle, and inspect outstanding allocations from that call site. A passing success-only loop cannot adjudicate the error path. [LLVM LeakSanitizer](https://clang.llvm.org/docs/LeakSanitizer.html)

## How to apply

| Acquire → owner | Terminal event | Success | Partial failure | Replacement / cancellation |
|---|---|---|---|---|
| row → parser invocation | return to caller | free after parse | free if open fails | no asynchronous transfer in this function |
| file → parser invocation | return to caller | close after parse | no file acquired | inspect parse contract for nonlocal exits |

Report each distinct mechanism once, with its path, expected lifetime, severity, frequency and a confirmation that could disprove it. Record passing paths and uncovered build variants separately. Use the [audit and report template](../playbook/15-static-audit.md).

## Resources

- [Clang analyzer checkers and their coverage](https://clang.llvm.org/docs/analyzer/checkers.html)
- [Swift ownership cycles](https://docs.swift.org/swift-book/documentation/the-swift-programming-language/automaticreferencecounting/) and [React effect cleanup](https://react.dev/reference/react/useEffect)
