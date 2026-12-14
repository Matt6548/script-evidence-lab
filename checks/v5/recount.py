"""Reproduce BOSH #18 counts on pinned #16 rows only. No scoring or tuning."""

import json
import subprocess
from collections import Counter

PIN = "4d6c5acc0b2eb74957dc32f83139112df241a963"


def rows(name, blob):
    path = f"{PIN}:research/veritas/v4/results/{name}.jsonl"
    actual = subprocess.check_output(["git", "rev-parse", path]).decode().strip()
    if actual != blob:
        raise ValueError(path)
    data = subprocess.check_output(["git", "cat-file", "blob", blob])
    return [json.loads(row) for row in data.splitlines()]


def gate(x):
    return x["votes"] >= 4 and x["total"] > 0 and 4 * x["known"] >= x["total"]


def single(x):
    return x["score"] >= 0.8 and x["margin"] >= 0.04


def dual(row):
    p, g = row["pixel"], row["gradient"]
    return single(p) and single(g) and (p["best"], p["turn"]) == (g["best"], g["turn"])


def main():
    t = rows("text", "25268cd19e2a12f53f23e8d9971fa1e280c861da")
    v = rows("visual", "c7cc7081dd210f42fb0df2a04919b46cb7e37a02")
    assert len({r["id"] for r in t}) == len(t) == 195 and len(v) == 341
    methods = [
        "majority",
        "unigram",
        "tfidf",
        "fusion",
        "frequency",
        "forward",
        "combined",
    ]
    hits = [
        sum(r[m] == r["group" if i < 4 else "letter"] for r in t)
        for i, m in enumerate(methods)
    ]
    print("First choices", dict(zip(methods, hits, strict=True)))
    assert hits == [100, 125, 116, 114, 29, 59, 64]

    labels = ["dedication", "funerary"]
    assert Counter(r["group"] for r in t) == dict(zip(labels, [95, 100], strict=True))
    for label, expected in zip(
        labels, [(1, 33, 61, 15, 36, 50), (1, 83, 16, 22, 24, 52)], strict=True
    ):
        group = [r for r in t if r["group"] == label]
        predictions = Counter(r["fusion"] if gate(r) else "abstain" for r in group)
        assert set(predictions) <= {*labels, "abstain"}
        shuffles = sum(gate(r["shuffle"]) for r in group)
        restored = [r for r in group if r["forward"] == r["combined"] and r["gap"] >= 1]
        errors = sum(r["combined"] != r["letter"] for r in restored)
        print(
            label,
            dict(predictions),
            "shuffle",
            shuffles,
            "masked errors",
            errors,
            "/",
            len(restored),
        )
        assert (
            *(predictions[k] for k in labels),
            predictions["abstain"],
            shuffles,
            errors,
            len(restored),
        ) == expected
    for label in labels:
        selected = [r for r in t if gate(r) and r["fusion"] == label]
        print(
            "Predicted",
            label,
            len(selected),
            "errors",
            sum(r["group"] != label for r in selected),
        )

    positives = {"same": 27, "clean": 9, "degraded": 7}
    for kind, expected in positives.items():
        group = [r for r in v if r["kind"] == kind]
        admitted = [r for r in group if dual(r)]
        assert len(group) == 28 and len({r["object"] for r in group}) == 7
        assert len(admitted) == expected
        assert all(r["pixel"]["best"] == r["object"] for r in admitted)
        print(kind, len(admitted), "/", len(group))
    negatives = [r for r in v if r["kind"] not in positives]
    counts = [sum(single(r[m]) for r in negatives) for m in ["pixel", "gradient"]]
    counts.append(sum(dual(r) for r in negatives))
    assert len(negatives) == 257 and counts == [0, 8, 0]
    print("Correlated negatives: pixel, gradient, dual", counts, "of", len(negatives))
    print("BOSH #18 arithmetic reproduced. Scientific HOLD.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    main()
