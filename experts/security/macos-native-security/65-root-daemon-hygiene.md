# Root Daemon Hygiene — Files, Sockets, Processes

> **Category**: macos-native-security · **Stack**: macOS / Darwin · **OWASP/CWE**: CWE-59 (Improper Link Resolution), CWE-367 (TOCTOU), CWE-78 (OS Command Injection), CWE-770 (Resource Allocation Without Limits) · **Severity**: Critical · **Fan Monitor relevance**: Review the root daemon's socket, lock, state, settings, history and log paths alongside its power-setting subprocesses. Quit and runaway-process safeguards belong to the user-level app and need a fresh process identity check before signaling.

## Profile

### What It Is

Root daemon hygiene means the daemon owns the names it opens, the programs it starts, and the lifetime of every resource it allocates. The review follows the installed configuration, startup, normal operation, rotation, stop, and restart. For each filesystem name or process argument, identify the code that chooses it and everyone who can change it. Then determine the maximum time, descriptors, memory, and queued work one client can occupy. [Apple, Designing Secure Helpers and Daemons](https://developer.apple.com/library/archive/documentation/Security/Conceptual/SecureCodingGuide/DesigningSecureHelpers/DesigningSecureHelpers.html)

### Why It Matters

A root-owned leaf can still be replaced through a writable parent. A restrictive final socket mode says little about the mode at first exposure. An idle client or blocked reply can retain a scarce worker or descriptor, and a process ID captured for a UI row can refer to a different process by the time the app acts. [Apple, Race Conditions and Secure File Operations](https://developer.apple.com/library/archive/documentation/Security/Conceptual/SecureCodingGuide/Articles/RaceConditions.html) · [Darwin `setsockopt(2)`](https://developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man2/setsockopt.2.html) · [Darwin `kill(2)`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/kill.2)

### Where It Appears

- Runtime IPC, PID and lock files, state snapshots, persistent preferences, diagnostic logs, and installer-created directories.
- Child processes invoked by the daemon, including inherited file descriptors and output pipes.
- Daemon stop and log-reopen handlers, and the user app's manual or automatic process termination path.

### Key References

- [CWE-59](https://cwe.mitre.org/data/definitions/59.html) · [CWE-367](https://cwe.mitre.org/data/definitions/367.html) · [CWE-78](https://cwe.mitre.org/data/definitions/78.html) · [CWE-770](https://cwe.mitre.org/data/definitions/770.html)

## Attack Surface & Techniques

| Surface | Review failure | Impact |
|---|---|---|
| Files and their parents | A separate pathname check precedes a privileged open, truncation, cleanup, permission change, or replacement | Privileged read, write, or data loss |
| Unix socket | Startup trusts a stale name or the socket can be reached with broader permissions than its intended policy | Incorrect endpoint or unintended access |
| Child programs | A requester controls an executable path, shell input, command options, inherited environment, or a program's working directory | Unexpected privileged behavior |
| Client work | Accepted connections, requests, replies, or child output accumulate without an end-to-end budget | Command starvation, process exhaustion, or loss of the control loop |
| Process actions | The app acts on a stale row, an ambiguous identity, or a number interpreted as a group or broadcast target | An unintended process receives a signal |

### Real-World Example

**CVE-2005-2519** affected Directory Services in Mac OS X 10.3.9. A root service used insecure temporary files while handling keys. The case illustrates why a privileged process needs a trusted containing directory and should perform operations through the descriptor it validated. [Apple, Race Conditions and Secure File Operations](https://developer.apple.com/library/archive/documentation/Security/Conceptual/SecureCodingGuide/Articles/RaceConditions.html) · [CVE Program record](https://github.com/CVEProject/cvelistV5/blob/main/cves/2005/2xxx/CVE-2005-2519.json)

## Mitigations

### Files and directories

- [ ] Keep privileged runtime names under a dedicated trusted directory, typically under `/var/run`, and persistent state in a separately provisioned system location. Verify the resolved ancestors, effective mode and ACLs, ownership, and every group with write access. On the macOS 26.5.1 review host, `/var/run` resolved to a `root:daemon` directory with mode `0775`, and `/tmp` to a shared sticky directory with mode `1777`. Check the target installation and its group policy. The sticky bit alone leaves a directory open to new entries. [Apple, secure file operations](https://developer.apple.com/library/archive/documentation/Security/Conceptual/SecureCodingGuide/Articles/RaceConditions.html)
- [ ] Open a trusted parent directory descriptor and use fixed single-component leaves with `openat`, `renameat`, or `unlinkat` as appropriate. For a directory walk use a trusted starting descriptor and open each component with `O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC`, verifying its metadata. Darwin's `O_NOFOLLOW` protects the final component of one lookup. A fixed full pathname can still contain an unsafe intermediary. The macOS SDK declares `openat` from macOS 10.10. [Darwin `open(2)`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/open.2) · [Darwin `rename(2)`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/rename.2)
- [ ] For an existing file, open without truncating, verify the expected type, owner, mode and link count with `fstat`, and do I/O or metadata changes through that descriptor. A private regular file can require one link. For a new file, use `O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC` with the minimum initial mode. Treat an unexpected existing name as an error. Create replacement state under a unique name in the same trusted directory, complete and check the write and permissions, then publish with `renameat`. Namespace replacement and durability have separate guarantees. Define the synchronization and error-handling policy if state must survive power loss. [Apple, secure file operations](https://developer.apple.com/library/archive/documentation/Security/Conceptual/SecureCodingGuide/Articles/RaceConditions.html) · [Darwin `open(2)`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/open.2) · [Darwin `rename(2)`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/rename.2) · [Darwin `fsync(2)`](https://raw.githubusercontent.com/apple-oss-distributions/xnu/main/bsd/man/man2/fsync.2)

#### Secure Code Patterns

**Bad ❌** A metadata check on a path followed by an open that changes the file.

```c
if (stat(log_path, &st) == 0 && st.st_uid == 0)
    fp = fopen(log_path, "w");
```

**Good ✅** Append to an existing private file through the descriptor that passed validation. The caller provisions and verifies `log_dir` and `events.log`, including any extended ACL. Creation and recovery follow the exclusive-create policy above.

```c
#include <errno.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>

int open_private_log(int log_dir)
{
    struct stat st;
    int fd = openat(log_dir, "events.log", O_WRONLY | O_APPEND |
                    O_NONBLOCK | O_NOFOLLOW | O_CLOEXEC);
    if (fd < 0)
        return -1;

    if (fstat(fd, &st) < 0) {
        int error = errno;
        close(fd);
        errno = error;
        return -1;
    }

    if (!S_ISREG(st.st_mode) || st.st_uid != 0 ||
        (st.st_mode & 07777) != 0600 || st.st_nlink != 1) {
        close(fd);
        errno = EPERM;
        return -1;
    }

    return fd;
}
```

### Unix socket publication

- [ ] Use a fixed socket path under a trusted resolved parent. Coordinate exclusive instance ownership before handling stale nodes. Within that protected namespace, require an expected socket owned by the daemon before cleanup, and refuse startup on unexpected contents. Ownership of a stale-looking node alone cannot distinguish a live daemon from a stopped one. [Apple, secure file operations](https://developer.apple.com/library/archive/documentation/Security/Conceptual/SecureCodingGuide/Articles/RaceConditions.html) · [Darwin `bind(2)`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/bind.2)
- [ ] Bind with a mask that permits only the initial policy. XNU derives the filesystem socket's mode from `0777 & ~umask` and checks write authorization when connecting by pathname. For a private socket, a process-wide mask of `0177` yields `0600`. Check any inherited ACL as well. Set the mask at single-threaded startup or through the service manager. Keep any necessary mode or group adjustments inside the trusted namespace, with restrictive initial permissions and final permissions established before `listen` or handoff. Tightening permissions after a socket is reachable leaves an exposure window. A reviewed launchd `Sockets` policy can own the creation and permissions. [Darwin `umask(2)`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/umask.2) · [XNU `unp_bind` and `unp_connect`](https://raw.githubusercontent.com/apple-oss-distributions/xnu/main/bsd/kern/uipc_usrreq.c) · [Apple launchd socket setup](https://github.com/apple-oss-distributions/launchd/blob/main/support/launchctl.c)

### Logs and rotation

- [ ] Use a trusted path, restrictive mode and explicit retention for the active log and every archive. Apply the same checks to service-manager stdout/stderr redirection and generated installation paths. If external rotation renames a log, a writer with an open descriptor will continue writing to that object until it closes and reopens it. Validate the new descriptor and co-ordinate rotation with the actual reopening mechanism. Use a single rotation policy per installation mode. [Apple, secure file operations](https://developer.apple.com/library/archive/documentation/Security/Conceptual/SecureCodingGuide/Articles/RaceConditions.html) · [Darwin `rename(2)`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/rename.2) · [Darwin `newsyslog.conf(5)`](https://github.com/apple-oss-distributions/syslog/blob/main/newsyslog/newsyslog.conf.5)
- [ ] Darwin's rule format is `logfile_name [owner:group] mode count size when [flags [path_to_pid_file [signal_number]]]`. Size is in kilobytes and count excludes the current log. With no PID file, the default is SIGHUP to `syslogd`, unless flags include `N` for no signal. Use `N` only with a writer that opens by name per write or otherwise detects and handles replacement without a signal. If using a PID file, verify its protected parent, ownership, lifecycle, stale-PID handling, and intended signal. [Darwin `newsyslog.conf(5)`](https://github.com/apple-oss-distributions/syslog/blob/main/newsyslog/newsyslog.conf.5)

### Child execution and resource limits

- [ ] Map approved actions and values to fixed executable paths and program-owned argument vectors. Never open or execute a client-supplied path. Invoke a trusted absolute path with `posix_spawn` or `execve`, explicit `argv` and `envp`, and a trusted working directory. Supply only the needed environment and descriptor inheritances. Bound subprocess output and runtime, handle failures, and reap children. A literal executable still has options and configuration that affect what it does. [Apple, Designing Secure Helpers and Daemons](https://developer.apple.com/library/archive/documentation/Security/Conceptual/SecureCodingGuide/DesigningSecureHelpers/DesigningSecureHelpers.html) · [Darwin `posix_spawn(2)`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/posix_spawn.2)
- [ ] Budget accepted clients, descriptors, workers, queued work, incoming and outgoing bytes, total elapsed time, and subprocesses. Apply an absolute monotonic deadline from acceptance through the last write, including authorization and backend work. A per-operation `SO_RCVTIMEO` or `SO_SNDTIMEO` alone supplies an I/O timeout and can leave the overall request lifetime unbounded. Release all resources on timeout, EOF, oversized output and shutdown. Cap the work served per queue turn or isolate it from the control loop. Use `RLIMIT_NOFILE` as a process-wide backstop with descriptor capacity reserved for essential work. [Darwin `setsockopt(2)`](https://developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man2/setsockopt.2.html) · [Darwin `setrlimit(2)`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/setrlimit.2) · [CWE-770](https://cwe.mitre.org/data/definitions/770.html)

**Bad ❌** A shell interprets a request-derived command string.

```c
int result = system(request_command);
```

**Good ✅** The worker builds an explicit execution contract. This example uses a harmless fixed executable. Set the trusted working directory at startup and handle the returned spawn error, child deadline and reaping in the caller.

```c
#include <spawn.h>
#include <stddef.h>

int start_worker_child(pid_t *child)
{
    char *const argv[] = {"true", NULL};
    char *const envp[] = {"LC_ALL=C", NULL};
    posix_spawnattr_t attr;
    int error = posix_spawnattr_init(&attr);
    if (error != 0)
        return error;

    error = posix_spawnattr_setflags(&attr, POSIX_SPAWN_CLOEXEC_DEFAULT);
    if (error == 0)
        error = posix_spawn(child, "/usr/bin/true", NULL, &attr, argv, envp);
    posix_spawnattr_destroy(&attr);
    return error;
}
```

Use explicit spawn file actions for any child that needs input or output. The Darwin spawn flag closes descriptors in the child by default. [XNU spawn flags](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/spawn.h) · [XNU descriptor handling at exec](https://raw.githubusercontent.com/apple-oss-distributions/xnu/main/bsd/kern/kern_descrip.c)

### Signal handling and processes

- [ ] Register daemon handlers with `sigaction` and validate setup failures. Use a minimal async-signal-safe handoff, such as a `volatile sig_atomic_t` flag in a single-threaded loop or an async-signal-safe write to a nonblocking wakeup pipe. In a threaded design, define which thread receives each signal and how the normal event loop wakes. Perform logging, allocation, locking, reopen and shutdown work in normal execution context. For socket replies, set Darwin's `SO_NOSIGPIPE` where appropriate and handle `EPIPE`. [Darwin `sigaction(2)`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/sigaction.2) · [Darwin `setsockopt(2)`](https://developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man2/setsockopt.2.html)
- [ ] Keep process actions in the unprivileged user app. Save a locally captured selection identity, including PID, UID and both start-time fields. Require a positive single-process PID and re-read `proc_pidinfo(pid, PROC_PIDTBSDINFO, 0, …)` immediately before each signal. Require the exact `sizeof(struct proc_bsdinfo)` result and compare `pbi_pid`, `pbi_uid` (effective UID), `pbi_ruid` if required by the app's ownership policy, and `pbi_start_tvsec` plus `pbi_start_tvusec`. Require the UID allowed by the local app policy and recheck any current executable or eligibility assumptions the action depends on. Abort on mismatch, failed or short reads, exit or permission failure. [XNU libproc declaration](https://github.com/apple-oss-distributions/xnu/blob/main/libsyscall/wrappers/libproc/libproc.h) · [XNU libproc return semantics](https://github.com/apple-oss-distributions/xnu/blob/main/libsyscall/wrappers/libproc/libproc.c) · [XNU process fields](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/proc_info.h) · [XNU BSD process sampling](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/kern/proc_info.c)
- [ ] Document the remaining race. PID plus start time makes a stale lookup detectable. The process may still exit and the PID may be reused before `kill(pid, sig)`, or the same process may change its executable after a check. `kill(pid, 0)` sends no signal and cannot bind a later call. A kernel-provided audit token from a trusted source can add PID version to identity evidence. Converting that token back to a number for `kill` loses that binding. XNU also has a token-taking libproc signal interface, `proc_signal_with_audittoken`. Apple labels this header's interfaces private and subject to change. Its usable deployment range is **unverified**. For automatic termination where any wrong-target signal is unacceptable, disable the action unless the platform integration can bind the verified target to delivery. [Darwin `kill(2)`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/kill.2) · [XNU numeric signal implementation](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/kern/kern_sig.c) · [XNU token-based signal path](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/kern/proc_info.c) · [XNU token lookup](https://raw.githubusercontent.com/apple-oss-distributions/xnu/main/bsd/kern/kern_proc.c) · [XNU libproc declaration](https://github.com/apple-oss-distributions/xnu/blob/main/libsyscall/wrappers/libproc/libproc.h)

## How to Apply

1. **Inventory names and actors.** For each descriptor, path, executable, argument and environment value, record its source, who can write it, and how the installation and failure paths enforce that. Include the socket and its lock, temporary replacement files, logs and archives, and the bundled and source installation modes.
2. **Follow one client through the code.** Write down the total time, memory, descriptors, workers and child budget. Trace release from every terminal state and verify that the critical control loop remains independent of client I/O and queue pressure.
3. **Follow each signal to its caller.** For daemon signals, locate the handoff to normal execution and the serialized reopen/stop action. For app-level signals, locate the last identity check, what is bound at actual delivery, and the behavior when identity is ambiguous.
4. **Route neighboring concerns.** See 62 for client identity and authorization, 63 for service-manager policy, 66 for parser bounds and grammar, 67 for hardware recovery, and 69 for log and diagnostic privacy.

## Resources

- [Apple Secure Coding Guide, Race Conditions and Secure File Operations](https://developer.apple.com/library/archive/documentation/Security/Conceptual/SecureCodingGuide/Articles/RaceConditions.html) and [Designing Secure Helpers and Daemons](https://developer.apple.com/library/archive/documentation/Security/Conceptual/SecureCodingGuide/DesigningSecureHelpers/DesigningSecureHelpers.html).
- Darwin syscall contracts for [`open(2)`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/open.2), [`bind(2)`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/bind.2), [`umask(2)`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/umask.2), [`sigaction(2)`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/sigaction.2), and [`kill(2)`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/kill.2).
- Apple open source for [XNU libproc](https://github.com/apple-oss-distributions/xnu/blob/main/libsyscall/wrappers/libproc/libproc.c), [XNU process-info definitions](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/proc_info.h), and [Darwin `newsyslog.conf(5)`](https://github.com/apple-oss-distributions/syslog/blob/main/newsyslog/newsyslog.conf.5).

## Verification checks

- [MP-07 · Review the privileged filesystem and socket](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-07)
- [MP-08 · Bound helpers and local clients](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-08)
- [MP-09 · Check the process before signaling it](../testing-monitoring-response/71-macos-privileged-app-verification.md#mp-09)
