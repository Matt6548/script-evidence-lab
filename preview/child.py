"""Executed by absolute path in an isolated Python interpreter on Linux."""

import ctypes
import errno
import hashlib
import json
import re
import resource
import sys

APPROVED = {
    "7f9fa8b31e8a53bd45dba795efbafd0edbcf65edad19f4cdcf99b665b3479734",  # km-r0-c29
    "ffe9aee437ba6ef9bc8fcd57b59a1dffc450ba7661689d711a58d9de24557e4b",  # km-r0-c11
    "96085570cad9b501fac294b3ae3081351f4dd7a56998461175fdd1d14e7ef4dd",  # km-r0-c22
    "032b0c21ee2cf0ae4dbfc86e3994bfac38de1b45b0e3400a3ba265cb7c227142",  # ISic000503
    "235516d14cae9f6f13a74aa1c677ca36ce530cc373d0e4863c31f60a2619bb99",  # ISic000545
}


def decode(payload):
    # Reject every input except the exact canonical bytes of the approved cases.
    # No raw JSONL from a browser, uploaded file or user document is forwarded.
    if not 0 < len(payload) <= 16384:
        raise ValueError
    obj = json.loads(payload.decode("ascii"))
    if not isinstance(obj, list) or len(obj) != 2:
        raise ValueError
    ticket, query = obj
    if (
        type(ticket) is not str
        or not re.fullmatch("[0-9a-f]{64}", ticket)
        or type(query) is not str
        or json.dumps(obj, separators=(",", ":")).encode("ascii") != payload
        or hashlib.sha256(query.encode("ascii")).hexdigest() not in APPROVED
    ):
        raise ValueError
    return ticket, query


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
    blocked = b"socket socketpair connect execve execveat clone clone3 fork vfork"
    for name in blocked.split():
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
    ticket, query = decode(payload)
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
