"""Executed by absolute path in an isolated Python interpreter on Linux."""

import ctypes
import errno
import hashlib
import json
import resource
import sys


def bound():
    for limit, n in [
        (resource.RLIMIT_CPU, 2),
        (resource.RLIMIT_AS, 192 * 1024 * 1024),
        (resource.RLIMIT_FSIZE, 16384),
        (resource.RLIMIT_CORE, 0),
        (resource.RLIMIT_NOFILE, 24),
    ]:
        resource.setrlimit(limit, (n, n))
    # No socket creation, execution or new processes, including through libc.
    lib = ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.restype = ctypes.c_void_p
    ctx = ctypes.c_void_p(lib.seccomp_init(0x7FFF0000))
    if not ctx:
        raise RuntimeError
    for (
        name
    ) in b"socket socketpair connect execve execveat clone clone3 fork vfork".split():
        number = lib.seccomp_syscall_resolve_name(name)
        if number < 0 or lib.seccomp_rule_add(ctx, 0x50000 | errno.EPERM, number, 0):
            raise RuntimeError
    if lib.seccomp_load(ctx):
        raise RuntimeError
    lib.seccomp_release(ctx)


def main():
    bound()
    # Only the pinned source pair and two reference indexes are staged here.
    sys.path.append(".")
    import core

    payload = sys.stdin.buffer.read(16385)
    if not 0 < len(payload) <= 16384:
        raise ValueError
    ticket, query = json.loads(payload)
    result = core.handle(query.encode("ascii"))
    print(
        json.dumps(
            {
                "ticket": ticket,
                "digest": hashlib.sha256(query.encode("ascii")).hexdigest(),
                "result": result,
            },
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
