"""Recount the frozen #14 inputs outside the visitor process. No model selection."""

import argparse
import json
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from subprocess import check_output

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "preview/recorded.json"
PIN = "6d942c2bd601cb127089aed2379b3b4fc54e8d56"
BLOBS = {
    "text.jsonl": "50a25c17f49b4ac9ee3b496616c3c990c2753d14",
    "geometry.jsonl": "d104f5d0a96569a985688913493f6759c2de6343",
    "summary.json": "a91af33ebf27369328141637e7221db5540b0db5",
    "met-544320.json": "0f1bb90d5cb84b3095fd81bab99af9c724e30d78",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pinned(name):
    path = f"{PIN}:research/veritas/preview/results/{name}"
    blob = check_output(["git", "rev-parse", path], cwd=ROOT).decode().strip()
    require(blob == BLOBS[name], name)
    data = check_output(["git", "cat-file", "blob", blob], cwd=ROOT)
    if name.endswith(".jsonl"):
        return [json.loads(line) for line in data.splitlines()]
    return json.loads(data)


def counts(rows, method, report):
    hits = sum(r["correct"] for r in rows)
    require((len(rows), hits) == (report["n"], report["hits"]), method)
    result = {"hits": hits, "n": len(rows)}
    if "answered" in report:
        answers = [r for r in rows if r["accepted"] is True]
        wrong = sum(not r["correct"] for r in answers)
        require((len(answers), wrong) == (report["answered"], report["wrong"]), method)
        result.update(answered=len(answers), wrong=wrong)
    return result


def text_counts(rows, report):
    require(len({x["id"] for x in rows}) == 120, "text IDs")
    require(
        Counter(x["group"] for x in rows) == {"dedication": 60, "funerary": 60},
        "groups",
    )
    out = {}
    for group in ("all", "dedication", "funerary"):
        subset = [r for r in rows if group == "all" or r["group"] == group]
        results = {}
        for method in (
            "tfidf",
            "unigram",
            "majority",
            "combined",
            "forward",
            "frequency",
        ):
            results[method] = counts(
                [r[method] for r in subset], method, report[group][method]
            )
        results["shuffle"] = sum(r["shuffle_accepted"] for r in subset)
        require(results["shuffle"] == report[group]["shuffle"]["accepted"], "shuffles")
        out[group] = results
    for a, b in (("tfidf", "unigram"), ("combined", "forward")):
        for first, second in ((a, b), (b, a)):
            out["all"][first]["only"] = sum(
                r[first]["correct"] and not r[second]["correct"] for r in rows
            )
    return out


def geometry_counts(rows, report):
    def gate(row):
        return row["score"] >= 0.80 and row["margin"] >= 0.04

    out = {}
    reference = None
    for method in ("fixed", "pixels", "gradient"):
        for kind in ("paired", "permuted"):
            group = [x for x in rows if x["method"] == method and x["kind"] == kind]
            ids = {(r["object"], r["query"], r["angle"]) for r in group}
            require(
                len(ids) == len(group) == 64 and len({x[0] for x in ids}) == 4, "pairs"
            )
            if reference is None:
                reference = ids
            require(ids == reference, "unmatched controls")
            if kind == "paired":
                require(
                    all(
                        r["correct"]
                        == ((r["best"], r["turn"]) == (r["query"], r["angle"]))
                        for r in group
                    ),
                    "patch-angle",
                )
                out[method] = counts(group, method, report[method])
            if method == "gradient":
                require(all(r["accepted"] is gate(r) for r in group), "frozen gate")
                if kind == "permuted":
                    out["negative"] = sum(map(gate, group))
                    require(
                        out["negative"] == report["negative"]["accepted"],
                        "geometry negatives",
                    )
            if method == "pixels":
                out.setdefault("posthoc", {})[kind] = sum(map(gate, group))
    require(len(rows) == 384, "geometry rows")
    return out


def stela(record):
    photo = (ROOT / "studio/static/collection/544320.webp").read_bytes()
    require(sha256(photo).hexdigest() == record["input_sha256"], "stela image")
    with Image.open(BytesIO(photo)) as image:
        require(image.size == (1047, 2000), "dimensions")
    params = record["parameters"]
    require(
        params["review"] == "pending"
        and all(
            params[k] is False for k in ("training", "publish", "score_is_probability")
        ),
        "permissions",
    )
    pool = params["candidates"]
    require(
        len(pool) == 11 and [x["id"] for x in pool[:3]] == ["a3", "a2", "b1"],
        "recorded ranks",
    )

    def error(item):
        return abs(
            Decimal(str(item["context"]))
            - Decimal("0.8") * Decimal(str(item["gradient"]))
            - Decimal("0.2") * Decimal(str(item["surround"]))
        )

    delta = max(map(error, pool))
    require(delta <= Decimal("0.00000001"), "context score")
    print(f"{len(pool)} context scores, max absolute discrepancy {delta}")
    # Project only visible measurements. Never copy raw trial rows or class labels.
    return {
        "sha256": record["input_sha256"],
        "xywh": params["xywh"],
        "candidates": [
            {
                k: c[k]
                for k in (
                    "id",
                    "xywh",
                    "ccw",
                    "context",
                    "gradient",
                    "surround",
                    "pixel",
                )
            }
            for c in pool[:3]
        ],
    }


def recount():
    report = pinned("summary.json")
    require(
        [
            report["external"]["function_screen"],
            report["external"]["restoration_screen"],
            report["geometry"]["screen"],
            report["release"],
        ]
        == ["HOLD"] * 4,
        "screen status",
    )
    return {
        "pin": PIN,
        "text": text_counts(pinned("text.jsonl"), report["external"]),
        "geometry": geometry_counts(pinned("geometry.jsonl"), report["geometry"]),
        "museum": stela(pinned("met-544320.json")),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--write", action="store_true", help="Regenerate reviewed projection"
    )
    args = cli.parse_args()
    result = recount()
    data = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
    if args.write:
        OUTPUT.write_bytes(data)
    require(OUTPUT.read_bytes() == data, "recorded projection mismatch")
    print("Text", result["text"]["all"])
    print("Geometry", result["geometry"])
    print("HOLD × 3 · projection SHA-256", sha256(data).hexdigest())
