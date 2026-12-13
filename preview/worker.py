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

# Only the JSONL parser differs. Keep the scientific code and both reference
# indexes anchored to the V1 source, and distinguish live runs from exhibits.
WORKER_PIN = "1bedd40a03863bf04b0f3658cf42dcc81da1f355"
RUNTIME_FILES = {
    **FILES,
    "core.py": "79621622a2fe0eac7ea7fae413f40ca653ea41632f2b35b84fcda1671757d1f6",
}
SLOTS = BoundedSemaphore(2)
RUNTIME = ROOT / ".veritas"


class Unavailable(Exception):
    pass


def stage():
    """Extract by object id, never execute branch tips or install from the network."""
    for name, expected in RUNTIME_FILES.items():
        revision = WORKER_PIN if name == "core.py" else PIN
        data = subprocess.check_output(
            ["git", "show", f"{revision}:research/veritas/{name}"], cwd=ROOT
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
    report = evidence(key, value["result"])
    report["version"] = WORKER_PIN
    report["parameters"]["core_sha256"] = RUNTIME_FILES["core.py"]
    report["parameters"]["index_revision"] = PIN
    return report


def execute(key):
    if key not in CASES or sys.platform != "linux" or not SLOTS.acquire(blocking=False):
        raise Unavailable
    try:
        original, query = sample(key)
        ticket = secrets.token_hex(32)
        data = canonical(query)
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryFile() as out:
            for name, expected in RUNTIME_FILES.items():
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
