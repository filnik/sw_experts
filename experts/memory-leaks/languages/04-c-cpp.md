# C and C++ ownership and resource lifetimes

> **Category** · Languages | **Stack** · C, C++, POSIX, macOS Core Foundation and IOKit | **Lifetime** · call, request, connection, child process, daemon

## Profile

Start at a repeatable boundary such as accepting a request, parsing a record, enumerating devices or launching a helper. For each acquisition, record what success looks like, who owns the result and which operation ends its lifetime. Walk paths where a later step fails with earlier resources still live. The signatures matter because a pointer can be borrowed, a successful call can consume a reference, and an integer can represent a descriptor or a child with distinct cleanup. [POSIX `fdopen`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/fdopen.html), [Apple IOKit API](https://developer.apple.com/documentation/iokit/iokitlib_h?language=objc), [C++ Core Guidelines resource management](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#S-resource)

## Leak patterns

### C heap ownership after partial failure

`malloc` and successful `strdup` return allocations released with `free`. With POSIX `getline`, start with a null pointer and zero capacity, or supply an allocation that can be passed to `free`. Clean up the current buffer after EOF or error too. The buffer may have been allocated before the read failed, and successful growth may move it. Retain the address written through the out-parameter. [POSIX `malloc`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/malloc.html), [POSIX `strdup`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/strdup.html), [POSIX `getline`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/getdelim.html), [Linux `getline(3)`](https://man7.org/linux/man-pages/man3/getdelim.3.html)

Both variants borrow the input stream. The record stores the returned length so a caller can handle embedded NUL bytes.

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>

struct first_line {
    char *label;
    char *text;
    size_t length;
};
```

**Bad ❌** EOF or a read error can strand both the label and the line buffer. If allocating the record fails, both allocations are already live.

```c
struct first_line *read_first_line(FILE *input, const char *label) {
    char *copy = strdup(label);
    if (!copy) return NULL;
    char *line = NULL;
    size_t capacity = 0;
    ssize_t length = getline(&line, &capacity, input);
    if (length < 0) return NULL;
    struct first_line *result = malloc(sizeof *result);
    if (!result) return NULL;
    *result = (struct first_line){copy, line, (size_t)length};
    return result;
}
```

**Good ✅** One cleanup path owns the two temporaries until the function returns a record. The caller takes the entire record and disposes of it through the paired API.

```c
struct first_line *read_first_line(FILE *input, const char *label) {
    char *copy = strdup(label);
    if (!copy) return NULL;
    char *line = NULL;
    size_t capacity = 0;
    ssize_t length = getline(&line, &capacity, input);
    if (length < 0) goto cleanup;

    struct first_line *result = malloc(sizeof *result);
    if (!result) goto cleanup;
    *result = (struct first_line){copy, line, (size_t)length};
    return result;

cleanup:
    free(line);
    free(copy);
    return NULL;
}

void free_first_line(struct first_line *record) {
    free(record->text);
    free(record->label);
    free(record);
}
```

### Losing the owner during `realloc`

For a nonzero request, failure preserves the old allocation. Commit the new pointer and any capacity field after success. Handle an intended zero size explicitly rather than depending on zero-size behavior. [POSIX `realloc`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/realloc.html)

**Bad ❌** An allocation failure overwrites the only owning address.

```c
*buffer = realloc(*buffer, bytes);  // bytes > 0
if (!*buffer) return -1;
```

**Good ✅** Failure leaves the caller's ownership intact. The caller may retry or release that allocation.

```c
void *resized = realloc(*buffer, bytes);  // bytes > 0
if (!resized) return -1;
*buffer = resized;
```

### Descriptors and transfer to a stream

Match successful descriptor acquisitions to `close`, including each independently owned end of a pipe or socket pair. Descriptor zero is valid. On successful `fdopen`, `fclose` closes the underlying descriptor. Failure leaves the caller responsible for the original descriptor. For spawn inheritance, check close-on-exec settings and child file actions as well as the parent's closes. Follow the target platform's `close` error contract before introducing retries. [POSIX `open`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/open.html), [POSIX `close`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/close.html), [POSIX `fdopen`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/fdopen.html), [POSIX `fclose`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/fclose.html), [POSIX `posix_spawn`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/posix_spawn.html)

**Bad ❌** A failed `fdopen` loses the descriptor.

```c
int fd = open(path, O_RDONLY | O_CLOEXEC);
if (fd < 0) return NULL;
return fdopen(fd, "r");
```

**Good ✅** Close on conversion failure and preserve the original error. A caller receiving a stream calls `fclose`.

```c
int fd = open(path, O_RDONLY | O_CLOEXEC);
if (fd < 0) return NULL;
FILE *stream = fdopen(fd, "r");
if (!stream) {
    int saved_errno = errno;
    close(fd);
    errno = saved_errno;
}
return stream;
```

### Spawned children that are never reaped

With normal waitable-child semantics, a successful `posix_spawn` gives the parent a child PID whose termination status must be consumed by a designated reaper. `posix_spawn` returns the error number itself on failure. `waitpid` can return `-1` with `EINTR`, or zero with `WNOHANG` when no status is available. If a timeout initiates termination, keep responsibility until a wait consumes terminal status. Review any explicit auto-reap policy, such as `SA_NOCLDWAIT`, with all child users because that policy changes whether exit status remains available. [POSIX `posix_spawn`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/posix_spawn.html), [POSIX `waitpid`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/wait.html)

**Bad ❌** Success discards the PID and leaves a terminated child waitable.

```c
pid_t pid;
return posix_spawn(&pid, path, NULL, NULL, argv, envp);
```

**Good ✅** This synchronous helper runs where a blocking wait is appropriate, with one wait owner and ordinary waitable-child semantics. It returns an error number or zero with a terminal wait status for the caller to interpret.

```c
int spawn_and_wait(const char *path, char *const argv[],
                   char *const envp[], int *status) {
    pid_t pid;
    int error = posix_spawn(&pid, path, NULL, NULL, argv, envp);
    if (error != 0) return error;

    for (;;) {
        if (waitpid(pid, status, 0) == pid) {
            if (WIFEXITED(*status) || WIFSIGNALED(*status)) return 0;
        } else if (errno != EINTR) {
            return errno;
        }
    }
}
```

For asynchronous helpers, reserve a tracked slot and arrange a single reaper that can account for an immediate exit. Follow its wakeup, timeout, cancellation and shutdown paths. A `WNOHANG` result of zero keeps that PID outstanding. Parent pipe ends and initialized spawn file actions or attributes have their own cleanup even when spawning fails. [POSIX `waitpid`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/wait.html), [POSIX spawn file actions](https://pubs.opengroup.org/onlinepubs/9799919799/functions/posix_spawn_file_actions_destroy.html), [POSIX spawn attributes](https://pubs.opengroup.org/onlinepubs/9799919799/functions/posix_spawnattr_destroy.html)

### Core Foundation and IOKit use different release operations

For CF objects, `Create`, `Copy` and an explicit `CFRetain` convey ownership. CF `Get` calls generally yield a borrow. A successful `IOServiceMatching` creates a CF dictionary, and `IOServiceGetMatchingServices` consumes one reference on both success and failure. Release the dictionary yourself if you abandon it before that call. Release the returned iterator and each nonzero `IOIteratorNext` result with `IOObjectRelease`. An `io_connect_t` from `IOServiceOpen` uses `IOServiceClose`. `IORegistryEntryCreateCFProperty` returns a CF object released with `CFRelease`. [Apple CF ownership policy](https://developer.apple.com/library/archive/documentation/CoreFoundation/Conceptual/CFMemoryMgmt/Concepts/Ownership.html), [Apple IOKit API and header contracts](https://developer.apple.com/documentation/iokit/iokitlib_h?language=objc)

**Bad ❌** Given a live iterator from successful matching, an early return strands the iterator and any entry it acquired.

```c
io_registry_entry_t entry = IOIteratorNext(iterator);
if (entry == IO_OBJECT_NULL) return NULL;
return IORegistryEntryCreateCFProperty(entry, key, kCFAllocatorDefault, 0);
```

**Good ✅** Iteration owns each entry until the property lookup completes. Release a live iterator after an early match or exhaustion. The nonnull CF return transfers to the caller, which calls `CFRelease`. This example uses `kIOMainPortDefault`, available on macOS 12 and later. [Apple IOKit API](https://developer.apple.com/documentation/iokit/iokitlib_h?language=objc)

```c
CFTypeRef copy_property(const char *service_class, CFStringRef key) {
    CFMutableDictionaryRef matching = IOServiceMatching(service_class);
    if (!matching) return NULL;

    io_iterator_t iterator = IO_OBJECT_NULL;
    if (IOServiceGetMatchingServices(kIOMainPortDefault, matching,
                                     &iterator) != KERN_SUCCESS) {
        return NULL;
    }
    if (iterator == IO_OBJECT_NULL) return NULL;

    CFTypeRef property = NULL;
    io_registry_entry_t entry;
    while ((entry = IOIteratorNext(iterator)) != IO_OBJECT_NULL) {
        property = IORegistryEntryCreateCFProperty(entry, key,
                                                   kCFAllocatorDefault, 0);
        IOObjectRelease(entry);
        if (property) break;
    }
    IOObjectRelease(iterator);
    return property;
}
```

### C++ RAII and explicit ownership transfer

Wrap an acquisition immediately in a destructor-backed owner. Use a deleter that matches the actual acquisition, such as `std::free` for `malloc`, `std::fclose` for `FILE *`, or a move-only descriptor wrapper that calls `close`. For heap objects with a single owner, use `std::unique_ptr` and pass it by value to transfer ownership. A resource borrowed through `get()` remains tied to the owner's lifetime. If `release()` is required for interop, identify the recipient and whether the callee consumes the resource on failure. [C++ Core Guidelines R.1, R.12, R.20–R.23 and R.32](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#S-resource)

**Bad ❌** The C handle has no owner beyond the local variable. Returning the read result leaves it open.

```cpp
int read_first_byte(const char* path) {
    std::FILE* input = std::fopen(path, "r");
    if (!input) return EOF;
    return std::fgetc(input);
}
```

**Good ✅** The function takes ownership by move. The deleter runs on ordinary scope exit and exception unwinding.

```cpp
#include <cstdio>
#include <memory>
#include <utility>

using File = std::unique_ptr<std::FILE, decltype(&std::fclose)>;

int read_first_byte(File input) {
    if (!input) return EOF;
    return std::fgetc(input.get());
}

int read_from_path(const char* path) {
    File input(std::fopen(path, "r"), &std::fclose);
    return read_first_byte(std::move(input));
}
```

### C++ strong reference cycles

Trace strong edges through fields, queued work and callbacks capturing a `shared_ptr` or `shared_from_this()`. A cycle keeps its strong counts positive after external owners disappear. Make genuine back-references weak or remove the owning registration at an independently reachable teardown point. Lock the weak reference before use. [C++ Core Guidelines R.24](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#Rr-weak_ptr), [C++ working draft `weak_ptr`](https://eel.is/c++draft/util.smartptr.weak)

**Bad ❌** Setting both relationships makes the parent and child own each other.

```cpp
struct Node {
    std::shared_ptr<Node> child;
    std::shared_ptr<Node> parent;
};
```

**Good ✅** The child holds a back-reference that can expire. `lock()` provides a temporary strong owner while the parent is used.

```cpp
struct Node {
    std::shared_ptr<Node> child;
    std::weak_ptr<Node> parent;
};

std::shared_ptr<Node> parent_if_alive(const Node& child) {
    return child.parent.lock();
}
```


### Owned temporaries passed directly to a setter

In plain C, a call such as `IONotificationPortSetDispatchQueue(port, dispatch_queue_create(...))` creates a reference at the inner call. The notification implementation uses the queue as a dispatch source target; passing it to the setter leaves the caller's creation reference outstanding. Hold the new queue in a local, install it, then balance that reference with `dispatch_release`. Verify dispatch object ownership separately in an Objective-C ARC translation unit. [Apple dispatch_release](https://developer.apple.com/documentation/dispatch/dispatch_release) · [Apple IOKit implementation](https://github.com/apple-oss-distributions/IOKitUser/blob/main/IOKitLib.c)

## Detection

### Static

1. List acquisitions and ownership transfers for one handler, startup routine or iteration. Follow early returns, cleanup labels, `break`, `continue`, exception unwinding, stored callbacks and shutdown. An out-parameter or a successful move can change who owns cleanup.
2. With the actual compile definitions and include paths, run Clang Static Analyzer through the existing build integration or Xcode Analyze. Relevant checkers include `unix.Malloc`, `unix.Stream`, `cplusplus.NewDeleteLeaks` and `osx.cocoa.RetainCount` for modeled CF ownership. Read the reported path alongside the API contracts. Review application-specific wrappers, child reaping, descriptor transfers and strong cycles manually. [Clang checker reference](https://clang.llvm.org/docs/analyzer/checkers.html), [Clang Analyzer in Xcode](https://clang.llvm.org/docs/analyzer/user-docs/UsingWithXCode.html)

### Dynamic

- In an isolated test build, exercise success and force failure immediately after each acquisition. Link the final test binary with the Clang driver and the same sanitizer option used for compilation. Upstream Clang documents `-fsanitize=leak` or leak detection through `-fsanitize=address` with `ASAN_OPTIONS=detect_leaks=1` on supported macOS builds. Verify support with a deliberate leak on the installed toolchain and let the test process exit for the end-of-process scan. Use Instruments if the local runtime rejects leak detection. [Clang LeakSanitizer](https://clang.llvm.org/docs/LeakSanitizer.html), [Clang AddressSanitizer](https://clang.llvm.org/docs/AddressSanitizer.html#memory-leak-detection), [Apple, Analyze heap memory](https://developer.apple.com/videos/play/wwdc2024/10173/)
- For reachable allocations or a daemon that ordinarily stays up, compare live allocation generations after equivalent work and idle periods. In Instruments, use Allocations to inspect persistent allocations and Leaks to locate unreachable heap allocations. Check a cycle's expected teardown with destructor observations or `weak_ptr::expired()` after the last external owner is released. [Apple, Analyze heap memory](https://developer.apple.com/videos/play/wwdc2024/10173/), [C++ working draft `weak_ptr`](https://eel.is/c++draft/util.smartptr.weak)
- Pair successful CF/IOKit acquisitions and releases with test wrappers or a trace that records handle kind and lifetime. Inspect descriptors and unreaped children with the platform-specific measurements in [Resource handles](../cross-cutting/11-resource-handles.md). Repeat the operation and drain asynchronous work before comparing.

## How to apply

For a request that reads a label and spawns a helper, first trace the line buffer on empty input, on read failure and on a failed allocation of the result. Then follow parent pipe ends and the PID after every spawn outcome. On spawn failure, the pipe ends and initialized spawn objects still need cleanup. On spawn success, the child belongs to a waiter even if the request times out. A terminal wait status and a return to the baseline descriptor count corroborate those two lifetimes independently. [POSIX `getline`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/getdelim.html), [POSIX `posix_spawn`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/posix_spawn.html), [POSIX `waitpid`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/wait.html)

Call a source finding confirmed when a feasible path leaves an acquired resource without either its matching release or a verifiable transfer to another owner. Record the acquisition, branch, expected lifetime end and observed release or missing release with file and line references. If the recipient or runtime contract is unavailable, record that uncertainty and the observation that would resolve it. Use [the static audit method](../foundations/02-static-method.md) to trace across wrappers and report the path.

## Resources

- [POSIX.1-2024 system interfaces](https://pubs.opengroup.org/onlinepubs/9799919799/functions/contents.html)
- [Apple Core Foundation ownership policy](https://developer.apple.com/library/archive/documentation/CoreFoundation/Conceptual/CFMemoryMgmt/Concepts/Ownership.html) and [Apple IOKit API](https://developer.apple.com/documentation/iokit/iokitlib_h?language=objc)
- [C++ Core Guidelines resource management](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#S-resource)
- [Clang Static Analyzer checker reference](https://clang.llvm.org/docs/analyzer/checkers.html) and [LeakSanitizer](https://clang.llvm.org/docs/LeakSanitizer.html)
- [Apple, Analyze heap memory](https://developer.apple.com/videos/play/wwdc2024/10173/)

## Playbook checks

[ML-01](../playbook/15-static-audit.md#ml-01) · [ML-02](../playbook/15-static-audit.md#ml-02) · [ML-03](../playbook/15-static-audit.md#ml-03) · [ML-04](../playbook/15-static-audit.md#ml-04) · [ML-05](../playbook/15-static-audit.md#ml-05)
