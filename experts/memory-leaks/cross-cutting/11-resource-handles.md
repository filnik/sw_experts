# Resource Handles

> **Category** · Cross-cutting | **Stack** · POSIX, Linux, macOS, JDBC | **Lifetime** · request, worker, child, mapping or connection checkout

## Profile

A request can leave behind a descriptor, a mapped range or a borrowed connection even when its heap objects are reclaimed. For each acquisition, record what is owned, who owns it, the success sentinel, the lifetime boundary and the exact operation that releases ownership.

| Acquisition | Required release and ownership detail |
|---|---|
| `open`, `socket`, `accept`, `pipe`, `dup` | `close` each owned descriptor, including each pipe end and duplicate. `shutdown` changes the socket's communication state. Successful `fdopen` transfers closing responsibility to `fclose`. An accepted socket has its own lifetime. [POSIX close](https://pubs.opengroup.org/onlinepubs/9799919799/functions/close.html), [shutdown](https://pubs.opengroup.org/onlinepubs/9799919799/functions/shutdown.html), [fdopen](https://pubs.opengroup.org/onlinepubs/9799919799/functions/fdopen.html), [fclose](https://pubs.opengroup.org/onlinepubs/9799919799/functions/fclose.html) |
| Joinable `pthread_create` | Arrange for the worker to exit, then `pthread_join` it, or create it detached or call `pthread_detach` if no join is needed. Detach allows reclamation after termination. A running detached worker still needs an exit path. [POSIX pthread_join](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pthread_join.html), [pthread_detach](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pthread_detach.html) |
| Successful `posix_spawn` or parent side of `fork` | Use `waitpid` or hand off to a designated reaper with a verified collection policy. Keep ownership through a timeout, stop signal or `WNOHANG` returning zero. Child exit and collecting its status are separate events. [POSIX posix_spawn](https://pubs.opengroup.org/onlinepubs/9799919799/functions/posix_spawn.html), [wait and waitpid](https://pubs.opengroup.org/onlinepubs/9799919799/functions/wait.html) |
| Successful `mmap` | Check against `MAP_FAILED`, then `munmap` the owned range after its last user. Closing the backing fd leaves the mapping valid. Check both lifetimes. [POSIX mmap](https://pubs.opengroup.org/onlinepubs/9799919799/functions/mmap.html), [munmap](https://pubs.opengroup.org/onlinepubs/9799919799/functions/munmap.html) |
| `DataSource.getConnection` | Close the borrowed `Connection` at operation end, normally via try-with-resources. The pool owns the physical connection. Its recycle and shutdown contracts determine physical closure. [JDBC PooledConnection](https://docs.oracle.com/en/java/javase/25/docs/api/java.sql/javax/sql/PooledConnection.html) |

## Leak patterns

**Bad ❌** A failed request read exits the connection handler through a different path than a successful read.

```c
void serve_client(int fd) {  // owns the result of accept()
    if (read_request(fd) < 0)
        return;
    send_response(fd);
    close(fd);
}
```

**Good ✅** Give the synchronous connection handler one release path shared by both outcomes.

```c
void serve_client(int fd) {  // owns the result of accept()
    if (read_request(fd) >= 0)
        send_response(fd);
    close(fd);
}
```

If dispatch to another worker can fail, the accepting thread owns the fd until handoff succeeds. For handlers that read via a dispatch source, release the handle after the source acknowledges cancellation. [Apple Dispatch cancellation](https://developer.apple.com/documentation/dispatch/dispatchsourceprotocol/cancel())

## Detection

### Static

- Start at the acquisition, then follow aliases, wrappers, ownership transfers and cleanup labels. Enumerate partial setup, failed handoff, interrupted I/O, cancellation and repeated replacement. Separate borrowed references from release obligations and verify that explicit cleanup and a destructor cannot release the same handle.
- For a child, follow the PID through every timeout, retry and replacement. Check what happens after `waitpid` returns zero or `EINTR`, and which component reaps during shutdown. For a mapping, follow the base address and length through each failure and replacement. Check that release covers the entire owned range. [POSIX wait and waitpid](https://pubs.opengroup.org/onlinepubs/9799919799/functions/wait.html), [POSIX munmap](https://pubs.opengroup.org/onlinepubs/9799919799/functions/munmap.html)
- Follow the pool's exception and transaction boundaries. A checked-out lease allocated inside a synchronous call can escape through a streamed result or asynchronous callback. Identify who closes it after the last consumer. [JDBC PooledConnection](https://docs.oracle.com/en/java/javase/25/docs/api/java.sql/javax/sql/PooledConnection.html)

### Dynamic

Sample the same test process and phase after warm-up and after each drain. Record collection errors and check process identity across samples. Use the same namespace and permissions throughout.

| Resource | Linux | macOS |
|---|---|---|
| Descriptors and sockets | Count entries under `/proc/$pid/fd` and classify links such as `socket:[inode]`. `FDSize` in `status` reports allocated slots. | Count numeric fd records from `lsof -nP -a -p "$pid" -Ff` or count `struct proc_fdinfo` records in the bytes returned by `proc_pidinfo` with `PROC_PIDLISTFDS`. Use `proc_fdtype == PROX_FDTYPE_SOCKET` to count socket descriptors. |
| Threads | Read `Threads` in `/proc/$pid/status` or count thread directories under `/proc/$pid/task`. | Read `proc_taskinfo.pti_threadnum` via `PROC_PIDTASKINFO` or count thread IDs returned via `PROC_PIDLISTTHREADS`. |
| Children and zombies | Filter the process table by parent PID and state `Z`, or inspect `PPid` and `State` in the children's `/proc/<pid>/status`. | Filter `ps -ax -o pid=,ppid=,state=` by parent PID and initial state `Z`. Count all matching rows for live plus zombie children, and the `Z` subset for reaping. |
| Mappings | Count VM areas or sum address-range bytes by kind in `/proc/$pid/maps`. For resident bytes by mapping use `smaps`. | Count region rows or sum virtual size by category using `vmmap "$pid"` if permitted. `PROC_PIDREGIONINFO` is the address-based libproc query when implementing a native sampler. |
| DB leases | Sample the pool's checked-out and pending counts and query completion on both OSes. Compare against idle and total pool counts. | Use the same pool instrumentation as Linux. |

[Linux procfs](https://docs.kernel.org/filesystems/proc.html), [Linux fd links](https://man7.org/linux/man-pages/man5/proc_pid_fd.5.html), [Apple libproc](https://github.com/apple-oss-distributions/xnu/blob/main/libsyscall/wrappers/libproc/libproc.c), [Darwin proc_info.h](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/proc_info.h), [Darwin ps](https://github.com/apple-oss-distributions/adv_cmds/blob/main/ps/ps.1), [Apple vmmap](https://developer.apple.com/library/archive/documentation/Performance/Conceptual/ManagingMemory/Articles/VMPages.html), [lsof format](https://lsof.readthedocs.io/en/latest/manpage/)

An `lsof` listing includes pseudo-fd entries such as `cwd`, mapped files and execution references. Counting numeric fd records avoids that inflation. Size libproc list buffers for churn, retry potential truncation, and treat failed samples as unavailable. Live thread counts can miss terminated, unreaped joinable threads. Mapping rows are regions that can split or coalesce. Socket counts describe descriptors and can include duplicate references. Pool socket counts describe physical connections while checkout counts describe application leases. Compare the resource that actually carries the release obligation. [lsof format](https://lsof.readthedocs.io/en/latest/manpage/), [XNU proc_info implementation](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/kern/proc_info.c), [POSIX pthread_join](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pthread_join.html), [JDBC PooledConnection](https://docs.oracle.com/en/java/javase/25/docs/api/java.sql/javax/sql/PooledConnection.html)

## How to apply

If failed requests each hold one connection open, drive a batch of failed reads against an isolated instance. At the drain checkpoint compare numeric socket descriptor counts with successful requests and an idle control. Match surviving sockets to accepted connections and report the failed-read path that retains ownership. Report a pool lease or a zombie against its own counter and lifetime.

## Resources

- [C and C++ ownership](../languages/04-c-cpp.md), [JVM and Spring ownership](../languages/08-jvm-spring.md), [Warm-up, load and drain](14-testing.md)
- [POSIX system interfaces](https://pubs.opengroup.org/onlinepubs/9799919799/idx/functions.html), [Linux procfs](https://docs.kernel.org/filesystems/proc.html), [Darwin libproc](https://github.com/apple-oss-distributions/xnu/blob/main/libsyscall/wrappers/libproc/libproc.c)

## Playbook checks

[ML-03](../playbook/15-static-audit.md#ml-03) · [ML-04](../playbook/15-static-audit.md#ml-04) · [ML-05](../playbook/15-static-audit.md#ml-05) · [ML-13](../playbook/15-static-audit.md#ml-13)
