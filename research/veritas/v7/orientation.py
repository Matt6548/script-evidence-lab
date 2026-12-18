"""Same gallery and geometric verifier for three local feature methods."""

import sys
from collections import Counter
from pathlib import Path
from time import process_time_ns

import cv2
import numpy as np

from common7 import digest, output, rate, save
from met import inventory

from vision import describe, mutual, permute, register  # isort: skip

METHODS = ("upright", "reset", "oriented")
KINDS = ("rotation", "view", "absent", "tiles")


def features(im, method):
    if method == "upright":
        return describe(im)[1:]
    a = np.asarray(im)
    sift = cv2.SIFT_create(nfeatures=300)
    points = list(sift.detect(a, None))[:300]
    if method == "reset":
        for p in points:
            p.angle = 0
    pts, d = sift.compute(a, points)
    if d is None:
        return np.empty((0, 2)), np.empty((0, 128))
    return np.array([p.pt for p in pts]), d


def compare(q, r, seed):
    i, j = mutual(q[1], r[1])
    source = set()
    dest = set()
    keep = []
    for n, (u, v) in enumerate(zip(i, j, strict=True)):
        a, b = tuple(q[0][u]), tuple(r[0][v])
        if a not in source and b not in dest:
            keep.append(n)
            source.add(a)
            dest.add(b)
    return register(q[0][i[keep]], r[0][j[keep]], seed)


def decision(scores):
    order = sorted(scores, key=scores.get, reverse=True)
    top, second = order[:2]
    margin = scores[top] - scores[second]
    return top if margin else None, scores[top] >= 6 and margin >= 3


def summarize(rows):
    n = len(rows)
    tied = answered = wrong = hits = 0
    for row in rows:
        winner, ok = decision(row["scores"])
        correct = winner == row["id"] and row["kind"] in ("rotation", "view")
        hits += int(correct)
        tied += int(winner is None)
        answered += int(ok)
        wrong += int(ok and not correct)
    return {
        "hits": hits,
        "ties": tied,
        "coverage": rate(answered, n),
        "error": rate(wrong, answered),
    }


def report(data):
    summary = {
        m: {
            k: summarize([x for x in data if x["method"] == m and x["kind"] == k])
            for k in KINDS
        }
        for m in METHODS
    }
    candidate = summary["oriented"]
    failed = []
    a, n, _ = candidate["view"]["coverage"]
    if n < 10:
        failed.append("size")
    if 2 * a < n:
        failed.append("coverage")
    if not a or candidate["view"]["error"][0] * 10 > a:
        failed.append("error")
    for k in ("absent", "tiles"):
        if 20 * candidate[k]["coverage"][0] > n:
            failed.append(k)
    return {
        "scores": summary,
        "failures": failed,
        "screen": "HOLD" if failed else "internal pass",
        "release": "HOLD",
    }


def run(cache, out):
    cv2.setNumThreads(1)
    cv2.ocl.setUseOpenCL(False)
    records, images = inventory(cache)
    if len(images) < 3:
        raise ValueError("incomplete photo cache")
    rows = []
    latency = {}
    for method in METHODS:
        gallery = {i: features(ref, method) for i, (ref, _) in images.items()}
        costs = []
        for i, (ref, view) in images.items():
            for kind, probe in [
                ("view", view),
                ("rotation", ref.rotate(90)),
                ("tiles", permute(view, f"v7:{i}")),
            ]:
                start = process_time_ns()
                q = features(probe, method)
                scores = {
                    j: compare(q, g, f"{kind}:{i}:{j}") for j, g in gallery.items()
                }
                if kind == "view":
                    costs.append((process_time_ns() - start) / 1e6)
                    rows.append(
                        {
                            "method": method,
                            "id": i,
                            "kind": "absent",
                            "scores": {j: v for j, v in scores.items() if j != i},
                        }
                    )
                rows.append({"method": method, "id": i, "kind": kind, "scores": scores})
        latency[method] = np.percentile(costs, [50, 95]).tolist()
    summary = report(rows)
    summary.update(
        skipped=dict(Counter(x for x in records.values() if isinstance(x, str))),
        matrix_digest=digest(rows),
        inventory_digest=digest(records),
    )
    save(out / "photos-private.json", records)
    save(out / "vision-private.json", rows)
    save(out / "vision.json", summary)
    save(out / "vision-ms.json", latency)


if __name__ == "__main__":
    run(Path(sys.argv[1]), output(sys.argv[2]))
