"""Trusted, fixed public examples only. No dynamically supplied paths or text."""

import hashlib
import json
from io import BytesIO
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PIN = "255a21f548759013d7bac46dd81feb5d416f0b97"
FILES = {
    "core.py": "84d4d9118ce5ff10a721d31c8f0e87f4c5e6bbb8d5d1c9c78d02a917948da3dd",
    "build.py": "1c73d9cb8468ea6ab124f685eb25b882e453d4e3375bde24cd2d3742163b4ac4",
    "data/kmnist/index.jsonl": "646cd3eb2c3a259e302a2353356ba38f3325b9d204f50c231abeae8dd5a24b2a",
    "data/sicily/index.jsonl": "048e374127de9512e1e51ccb614a50e657933e5a467c94de28a5546969c15381",
}
PLATE = "6b5bee58fa1272f2647f4b24534eae993d38fef531deb3fa5203cafceb139f1e"
PROOFS = "37d1b54f12d3ef136fe5cf47c70fb2059b3ce9ad7c6f30992b14df33a1bc471f"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("ascii")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate field")
    return obj


def parse(raw):
    if not 0 < len(raw) <= 16384:
        raise ValueError("size")
    try:
        obj = json.loads(raw.decode("utf8"), object_pairs_hook=unique)
        canonical(obj)
        return obj
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid JSON") from exc


def verified(path, expected):
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError("pin mismatch")
    return data


CASES = parse(verified(ROOT / "preview/proofs.json", PROOFS))


def sample(key):
    row = CASES[key]
    query = row["request"].copy()
    if query["task"] == "shape":
        original = verified(ROOT / "studio/static/evidence/plate.png", PLATE)
        x, y = row["xy"]
        with Image.open(BytesIO(original)) as image:
            raw = image.convert("L").crop((x, y, x + 28, y + 28)).tobytes()
        query["mask"] = [int(value >= 128) for value in raw]
        if digest("".join(map(str, query["mask"])).encode()) != row["mask_sha256"]:
            raise ValueError("mask mismatch")
    else:
        original = query["text"].encode("utf8")
    return original, query


def evidence(key, result):
    row = CASES[key]
    # The entire canonical response must match an independently reproduced fixture,
    # including order, method, observed bytes, all policy flags and score types.
    if canonical(result) != canonical(row["result"]):
        raise ValueError("unexpected result")
    original, query = sample(key)
    shape = query["task"] == "shape"
    index = FILES["data/kmnist/index.jsonl" if shape else "data/sicily/index.jsonl"]
    if result["index_sha256"] != index:
        raise ValueError("wrong index")
    return {
        "schema": "sel.run.v1",
        "input_sha256": digest(original),
        "method": result["method"],
        "version": PIN,
        "parameters": {
            "case": key,
            "protocol": "veritas.v1",
            "index_sha256": index,
            "core_sha256": FILES["core.py"],
            "request_sha256": digest(canonical(query)),
            "response_sha256": digest(canonical(result)),
            "status": result["status"],
            "source_sha256": PLATE if shape else row["xml_sha256"],
            "license": row["license"],
            "review": "required",
            "score_is_probability": False,
            "xywh": [*row["xy"], 28, 28] if shape else None,
            "mask_sha256": row.get("mask_sha256"),
            "reason": result.get("reason"),
        },
        "preprocessing": [
            "L, 28x28, threshold >=128, row-major"
            if shape
            else "I.Sicily normalized masked edition, uppercase Latin"
        ],
        "seed": 0,
        "observations": [canonical(result["observed"]).decode()],
        "hypotheses": [canonical(item).decode() for item in result["hypotheses"]],
        "limitations": result["limitation"]
        + "; exploratory, unverified, no translation",
        "evidence": [
            row["source"],
            f"https://github.com/Matt6548/script-evidence-lab/blob/{PIN}/research/veritas/SOURCES.md",
        ],
    }
