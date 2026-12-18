"""Pure reporting helpers and paths to the frozen retrieval code."""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "v6"))
import transfer

v6 = transfer
from evaluate import wilson  # isort: skip


def digest(payload):
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def save(path, data):
    path.write_text(
        json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n",
        encoding="utf8",
    )


def rate(k, n):
    return [k, n, wilson(k, n)]


def output(folder):
    folder = Path(folder).resolve()
    if folder.is_relative_to(ROOT.parents[2]):
        raise ValueError("Use a private output directory outside the repository")
    folder.mkdir(parents=True, exist_ok=True)
    return folder
