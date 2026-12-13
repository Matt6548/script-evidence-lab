"""A synchronous, anonymous-to-worker, single-use pipe per request."""

import secrets
import subprocess
import sys
import tempfile
from pathlib import Path
from threading import BoundedSemaphore

from .protocol import (
    CASES,
    FILES,
    PIN,
    ROOT,
    canonical,
    digest,
    evidence,
    parse,
    sample,
    verified,
)

SLOTS = BoundedSemaphore(2)
RUNTIME = ROOT / ".veritas"


class Unavailable(Exception):
    pass


def stage():
    """Extract by object id, never execute branch tips or install from the network."""
    for name, expected in FILES.items():
        data = subprocess.check_output(
            ["git", "show", f"{PIN}:research/veritas/{name}"], cwd=ROOT
        )
        if digest(data) != expected:
            raise ValueError("unexpected source")
        path = RUNTIME / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def accept(key, ticket, request_bytes, reply):
    if canonical(parse(request_bytes)) != canonical(sample(key)[1]):
        raise ValueError("different input")
    value = parse(reply)
    if (
        not isinstance(value, dict)
        or set(value) != {"ticket", "digest", "result"}
        or value["ticket"] != ticket
        or value["digest"] != digest(request_bytes)
    ):
        raise ValueError("wrong binding")
    return evidence(key, value["result"])


def execute(key):
    if key not in CASES or sys.platform != "linux" or not SLOTS.acquire(blocking=False):
        raise Unavailable
    try:
        original, query = sample(key)
        ticket = secrets.token_hex(32)
        data = canonical(query)
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryFile() as out:
            for name, expected in FILES.items():
                dest = Path(folder) / name
                dest.parent.mkdir(exist_ok=True, parents=True)
                dest.write_bytes(verified(RUNTIME / name, expected))
            subprocess.run(
                [sys.executable, "-I", "-S", "-B", str(ROOT / "preview/child.py")],
                cwd=folder,
                env={},
                timeout=4,
                input=canonical([ticket, data.decode("ascii")]),
                stdout=out,
                stderr=subprocess.DEVNULL,
                check=True,
            )
            out.seek(0)
            return original, accept(key, ticket, data, out.read(16385))
    except (OSError, ValueError, subprocess.SubprocessError):
        raise Unavailable from None
    finally:
        SLOTS.release()


if __name__ == "__main__":
    stage()
    for key in CASES:
        print(key, execute(key)[1]["parameters"]["status"])
