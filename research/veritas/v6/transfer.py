"""Frozen geographic transfer. No cross-fold fitted vocabulary or label reuse."""

import math
import random
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from sources6 import GROUPS, ROOT, lines, rows, save, sha

from evaluate import wilson  # isort: skip

POLICIES = ("majority", "unigram", "nearest", "centroid", "boundary", "selective")
D, F = GROUPS


def pool():
    names = [
        "preview/assets/edh",
        "v4/inputs/edh",
        "v5/inputs/reference",
        "v5/inputs/development",
        "v5/inputs/test",
    ]
    records = [x for name in names for x in rows(ROOT.parent / (name + ".jsonl"))]
    if (
        any(len({r[k] for r in records}) != 419 for k in ("id", "tm", "place"))
        or len(records) != 419
    ):
        raise ValueError("identity drift")
    return sorted(records, key=lambda x: x["id"])


def split(data, country):
    test = [x for x in data if x["country"] == country]
    dev = []
    others = sorted(
        {x["country"] for x in data} - {country},
        key=lambda c: sha(("dev6:" + c).encode()),
    )
    for c in others:
        dev.extend(x for x in data if x["country"] == c)
        counts = Counter(x["group"] for x in dev)
        if len(dev) >= 60 and min(counts[g] for g in GROUPS) >= 15:
            break
    excluded = {x["country"] for x in dev} | {country}
    candidates = sorted(
        [x for x in data if x["country"] not in excluded],
        key=lambda x: sha(("ref6:" + x["id"]).encode()),
    )
    n = min(100, *(sum(x["group"] == g for x in candidates) for g in GROUPS))
    if not n or not test or len(dev) < 60 or min(counts[g] for g in GROUPS) < 15:
        raise ValueError("incomplete fold")
    ref = [x for g in GROUPS for x in [x for x in candidates if x["group"] == g][:n]]
    return sorted(ref, key=lambda x: x["id"]), dev, test


def edges(s):
    return [token for i in range(1, 7) for token in ("^" + s[:i], s[-i:] + "$")]


def scores(ref, queries, analyzer="char", span=(2, 4)):
    vec = TfidfVectorizer(
        analyzer=analyzer,
        ngram_range=span,
        lowercase=False,
        sublinear_tf=True,
        smooth_idf=True,
    )
    r = vec.fit_transform([x["text"] for x in ref])
    q = vec.transform(queries)
    # Sparse vectors are L2-normalized. Exact ties inherit lexical reference order.
    nearest = (q @ r.T).toarray().argmax(axis=1)
    class_means = np.vstack(
        [np.asarray(r[[x["group"] == g for x in ref]].mean(axis=0)) for g in GROUPS]
    )
    return [ref[i]["group"] for i in nearest], q @ normalize(class_means).T


def predict(ref, items):
    strings = [x["text"] for x in items]
    uni, _ = scores(ref, strings, span=(1, 1))
    nearest, body = scores(ref, strings)
    _, edge = scores(ref, strings, edges, span=(1, 1))
    for u, n, b, e in zip(uni, nearest, body, edge, strict=True):
        margin = float(0.7 * (b[0] - b[1]) + 0.3 * (e[0] - e[1]))
        yield {
            "majority": F,
            "unigram": u,
            "nearest": n,
            "centroid": D if b[0] > b[1] else F,
            "boundary": D if margin > 0 else F,
            "delta": margin,
        }


def shuffle(x):
    s = x["text"]
    t = "".join(random.Random("null6:" + x["id"]).sample(s, len(s)))
    if s == t:
        raise ValueError("unchanged null")
    return dict(x, text=t)


def calibration(ref, dev):
    margins = sorted(abs(x["delta"]) for x in predict(ref, [shuffle(r) for r in dev]))
    return margins[math.ceil(0.9 * len(dev)) - 1]


def evaluate():
    data = pool()
    for c in sorted({x["country"] for x in data}):
        ref, dev, test = split(data, c)
        cutoff = calibration(ref, dev)
        observed = list(predict(ref, test))
        negative = list(predict(ref, [shuffle(x) for x in test]))
        for x, a, b in zip(test, observed, negative, strict=True):
            a["selective"] = a["boundary"] if abs(a["delta"]) > cutoff else None
            yield dict(
                id=x["id"],
                country=c,
                actual=x["group"],
                nref=len(ref),
                ndev=len(dev),
                cutoff=cutoff,
                null_delta=b["delta"],
                **a,
            )


def metric(items, method):
    table = {}
    for g in GROUPS:
        subset = [x for x in items if x["actual"] == g]
        ct = Counter(x[method] for x in subset)
        table[g] = {D: ct[D], F: ct[F], "abstain": ct[None]}
    out = {"matrix": table, "actual": {}, "predicted": {}, "null": {}}
    recalls = []
    for g in GROUPS:
        n = sum(table[g].values())
        a = n - table[g]["abstain"]
        hits = table[g][g]
        p = sum(table[k][g] for k in GROUPS)
        out["actual"][g] = {
            "n": n,
            "answered": a,
            "wrong": a - hits,
            "error95": wilson(a - hits, a),
        }
        out["predicted"][g] = {
            "n": p,
            "wrong": p - hits,
            "error95": wilson(p - hits, p),
        }
        out["null"][g] = sum(
            x["actual"] == g
            and (method != "selective" or abs(x["null_delta"]) > x["cutoff"])
            for x in items
        )
        recalls.append(hits / n)
    out["mean_recall"] = sum(recalls) / 2
    return out


def paired(items):
    groups = sorted({x["country"] for x in items})
    parts = []
    for c in groups:
        by = [
            [x for x in items if x["country"] == c and x["actual"] == g] for g in GROUPS
        ]
        parts.append(
            [
                [
                    len(xs),
                    sum(int(x["boundary"] == g) - int(x["unigram"] == g) for x in xs),
                ]
                for xs, g in zip(by, GROUPS)
            ]
        )
    rng = random.Random(606)
    deltas = []
    for _ in range(2000):
        n, diff = np.sum(rng.choices(parts, k=len(groups)), axis=0).T
        if min(n) > 0:
            deltas.append(float(np.mean(diff / n)))
    return {"n": len(deltas), "interval": np.percentile(deltas, [2.5, 97.5]).tolist()}


def report(data):
    out = {m: metric(data, m) for m in POLICIES}
    out["paired"] = paired(data)
    failed = []
    if (
        out["boundary"]["mean_recall"] < 0.70
        or out["boundary"]["mean_recall"] <= out["unigram"]["mean_recall"]
    ):
        failed.append("balanced_accuracy")
    if out["paired"]["interval"][0] <= 0:
        failed.append("lower_bound")
    for g in GROUPS:
        s = out["selective"]
        a, p = s["actual"][g], s["predicted"][g]
        if a["answered"] * 2 < a["n"]:
            failed.append(g + ".coverage")
        if not a["answered"] or a["wrong"] * 5 > a["answered"]:
            failed.append(g + ".actual_error")
        if not p["n"] or 5 * p["wrong"] > p["n"]:
            failed.append(g + ".predicted_error")
        if 10 * s["null"][g] > a["n"]:
            failed.append(g + ".null")
    return dict(out, failed=failed, screen="HOLD" if failed else "PASS", release="HOLD")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=True)
    data = list(evaluate())
    lines(folder / "text.jsonl", data)
    save(folder / "text.json", report(data))
