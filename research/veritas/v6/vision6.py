"""CPU retrieval with explicit acquisition and source-absent controls."""

import json
import math
import random
import sys
from itertools import combinations, product
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

from sources6 import HARD, POOL, ROOT, lines, rows, save, sha

from vision import cosine, describe, variants  # isort: skip

METHODS = ("pixel", "single", "multi", "spatial")
POSITIVES = ("technical", "view", "series")
REPEAT = "brickstamp"


def features(im):
    pixel, p, d = describe(im)
    _, small, sd = describe(im.resize((224, 224), Image.Resampling.LANCZOS))
    return pixel, [(p, d), ((small + 0.5) * 320 / 224 - 0.5, sd)]


def pairs(a, b):
    # V5 mutual nearest, squared distances so the ratio must also be squared.
    if not len(a) or len(b) < 2:
        return np.array([], int), np.array([], int)
    dist = np.maximum(
        0, np.sum(a * a, axis=1)[:, None] + np.sum(b * b, axis=1) - 2 * (a @ b.T)
    )
    i = np.arange(len(a))
    j = dist.argmin(axis=1)
    keep = (dist[i, j] < 0.8**2 * np.partition(dist, 1, axis=1)[:, 1]) & (
        dist.argmin(axis=0)[j] == i
    )
    return i[keep], j[keep]


def support(points, mask):
    quadrant = (points[:, 0] >= 160).astype(int) + 2 * (points[:, 1] >= 160)
    return ((mask @ np.eye(4)[quadrant]) > 0).sum(axis=1) >= 3


def consensus(a, b, seed):
    # Same affine sampler and geometric tolerances as ../v5/vision.py.
    n = len(a)
    if n < 3:
        return 0, 0
    if math.comb(n, 3) <= 512:
        idx = np.array(list(combinations(range(n), 3)))
    else:
        rng = random.Random(seed)
        unique = set()
        while len(unique) < 512:
            unique.add(tuple(sorted(rng.sample(range(n), 3))))
        idx = np.array(sorted(unique))
    design = np.column_stack([a, np.ones(n)])
    idx = idx[np.abs(np.linalg.det(design[idx])) > 1e-7]
    if not len(idx):
        return 0, 0
    models = np.linalg.solve(design[idx], b[idx])
    det = np.linalg.det(models[:, :2, :])
    valid = models[(det >= 0.4) & (det <= 2.5)]
    if not len(valid):
        return 0, 0
    mask = ((design @ valid - b) ** 2).sum(axis=2) <= 25
    counts = mask.sum(axis=1)
    spread = support(a, mask) & support(b, mask)
    return int(counts.max()), int(counts[spread].max(initial=0))


def compare(query, ref, seed):
    values = []
    for k, ((a, d), (b, e)) in enumerate(product(query[1], ref[1])):
        i, j = pairs(d, e)
        values.append(consensus(a[i], b[j], f"{seed}:{k}"))
    raw, spread = zip(*values)
    return [cosine(query[0], ref[0]), raw[0], max(raw), max(spread)]


def load(cache, data):
    images = {}
    used = set()
    for name in POOL:
        for r in data[name]["selected"]:
            digest = r["sha256"]
            raw = (cache / digest).read_bytes()
            key = (name, r["fold"], r["role"])
            if sha(raw) != r["gray"] or digest in used or key in images:
                raise ValueError(key)
            used.add(digest)
            images[key] = Image.frombytes("L", (320, 320), raw)
    return images


def init(images):
    global gallery
    gallery = {}
    for (name, b, role), im in images.items():
        if role.startswith("ref"):
            gallery.setdefault(name, []).append((f"{name}:{b}:{role}", features(im)))
    if any(len(v) != 8 for v in gallery.values()):
        raise ValueError("incomplete references")


def probes(images):
    for (name, b, role), im in images.items():
        if role == "view":
            controls = variants(images[name, b, "refA"], im, f"tile6:{name}:{b}")
            yield name, b, "technical", controls["both"]
            yield name, b, "tiles", controls["tiles"]
        if role in ("view", "series"):
            yield name, b, role, im


def measure(task):
    name, b, kind, im = task
    q = features(im)
    scores = {}
    for obj, refs in gallery.items():
        comparisons = [compare(q, r, f"{name}:{b}:{kind}:{key}") for key, r in refs]
        scores[obj] = list(map(max, zip(*comparisons)))
    return {"object": name, "fold": b, "kind": kind, "scores": scores}


def trials(records):
    for row in records:
        yield row
        if row["kind"] == "view":
            other = {k: v for k, v in row["scores"].items() if k != row["object"]}
            yield dict(row, kind="absent", scores=other)
            if row["object"] in HARD:
                yield dict(
                    row,
                    kind="hard",
                    scores={k: v for k, v in other.items() if k in HARD},
                )


def decision(scores, i):
    ranked = sorted(scores, key=lambda k: -scores[k][i])
    a, b = ranked[:2]
    top = scores[a][i]
    gap = top - scores[b][i]
    minimum, lead = (6, 3) if i else (0.8, 0.04)
    return (a if gap else None), top >= minimum and gap >= lead


def count(records, i):
    n = ties = hits = admitted = wrong = 0
    for row in records:
        winner, answer = decision(row["scores"], i)
        match = row["kind"] in POSITIVES and row["object"] == winner
        n += 1
        ties += int(winner is None)
        hits += int(match)
        admitted += int(answer)
        wrong += int(answer and not match)
    return {
        "n": n,
        "ties": ties,
        "unique": n - ties,
        "hits": hits,
        "answered": admitted,
        "wrong": wrong,
        "error": wrong / admitted if admitted else None,
        "abstain": n - admitted,
    }


def report(records):
    keys = {(r["object"], r["kind"], r["fold"]) for r in records}
    expected = {
        (obj, kind, b)
        for obj in POOL
        for b in range(4)
        for kind in ("technical", "view", "tiles")
    }
    groups = {obj for obj, kind, _ in keys if kind == "series"}
    expected.update((obj, "series", b) for obj in groups for b in range(4))
    if keys != expected or len(keys) != len(records) or not groups.issubset(POOL):
        raise ValueError("missing or duplicate probe")
    if any(set(r["scores"]) != set(POOL) for r in records):
        raise ValueError("gallery drift")
    trial = list(trials(records))

    def summary(names):
        return {
            kind: {
                m: count(
                    [r for r in trial if r["kind"] == kind and r["object"] in names], i
                )
                for i, m in enumerate(METHODS)
            }
            for kind in (*POSITIVES, "absent", "hard", "tiles")
        }

    new = {r["object"] for r in records} - {REPEAT}
    totals = summary(new)
    failures = []
    if len(new) < 5 or len(new.intersection(HARD)) < 4 or len(groups & new) < 3:
        failures.append("objects")
    for kind, table in totals.items():
        x = table["spatial"]
        if kind in POSITIVES:
            ok = (
                x["answered"] > 0
                and x["answered"] * 2 >= x["n"]
                and x["wrong"] * 10 <= x["answered"]
            )
        else:
            ok = x["n"] > 0 and x["answered"] * 20 <= x["n"]
        if not ok:
            failures.append(kind)
    return {
        "new": totals,
        "by_object": {k: summary([k]) for k in POOL},
        "failed": failures,
        "screen": "HOLD" if failures else "PASS",
        "release": "HOLD",
    }


if __name__ == "__main__":
    cache, out = map(Path, sys.argv[1:3])
    out.mkdir(exist_ok=True)
    images = load(cache, json.loads((ROOT / "photos.json").read_bytes()))
    with Pool(int(sys.argv[3]), initializer=init, initargs=(images,)) as workers:
        lines(out / "vision.jsonl", workers.imap(measure, probes(images)))
    save(out / "vision.json", report(rows(out / "vision.jsonl")))
