"""Pinned IRT 2009 evaluation only. No ingestion of untrusted XML."""

import math
import random
import re
import sys
from collections import Counter
from io import BytesIO
from pathlib import Path
from time import process_time_ns
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np
from scipy.optimize import linear_sum_assignment
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from common7 import ROOT, digest, output, rate, save, v6

from sources import collision, grams  # isort: skip
from build import letters, LANG  # isort: skip

ZIP = "be938f3a2bcf81283bf45abf5e09121deac9b937918404dc411b1855fca76b27"
D, F = v6.GROUPS
H = "honours"
SAFE = {
    "ab",
    "lb",
    "w",
    "persName",
    "name",
    "abbr",
    "ex",
    "expan",
    "num",
    "placeName",
    "orig",
    "seg",
    "date",
    "g",
    "rs",
    "am",
    "hi",
    "space",
    "geogName",
}
NULLS = ("whole", "prefix", "suffix", "both")
METHODS = (
    "majority",
    "length",
    "unigram",
    "nearest",
    "body",
    "edge",
    "combined",
    "old",
    "guard",
)


def parse(raw, name):
    r = ET.fromstring(raw)
    typ = r.findall(".//{*}titleStmt//{*}rs[@type='textType']")
    ds = r.findall(".//{*}div[@type='edition']")
    if len(typ) != 1 or len(ds) != 1 or ds[0].get(LANG) != "la":
        return "language_or_tags"
    g = (typ[0].text or "").strip().lower()
    if g not in (D, F, H):
        return "other"
    if b"creativecommons.org/licenses/by/2.0/uk/" not in raw:
        return "rights"
    blocks = ds[0].findall("{*}ab")
    if not blocks or any(e.tag.split("}")[-1] not in ("head", "ab") for e in ds[0]):
        return "complex"
    expanded = False
    for block in blocks:
        for e in list(block.iter()):
            tag = e.tag.split("}")[-1]
            if tag not in SAFE or e.get("cert") or e.get(LANG, "la") != "la":
                return "complex"
            if tag in ("ex", "am", "g"):
                expanded |= tag == "ex"
                e[:] = []
                e.text = ""
    s = letters("".join("".join(b.itertext()) for b in blocks))
    if not re.fullmatch("[A-Z]{16,200}", s):
        return "length_or_charset"
    loc = {
        e.get("key")
        for e in r.findall(
            ".//{*}event[@type='found']//{*}placeName[@type='ancientFindspot']"
        )
        if e.get("key")
    }
    return {
        "id": Path(name).stem,
        "text": s,
        "actual": g,
        "place": next(iter(loc)) if len(loc) == 1 else "?",
        "expanded": expanded,
        "xml": v6.sha(raw),
        "license": "CC-BY-2.0-UK",
        "member": name,
    }


def cohort(path):
    raw = Path(path).read_bytes()
    if v6.sha(raw) != ZIP:
        raise ValueError("unexpected archive")
    prior = [(x["text"], grams(x["text"], 3)) for x in v6.pool()]
    for file in sorted((ROOT.parent / "data/sicily").glob("*.jsonl")):
        prior.extend((x["text"], grams(x["text"], 3)) for x in v6.rows(file))
    data = []
    skipped = Counter()
    with ZipFile(BytesIO(raw)) as z:
        for name in sorted(z.namelist()):
            if not name.endswith(".xml"):
                skipped["not_xml"] += 1
                continue
            x = parse(z.read(name), name)
            if isinstance(x, str):
                skipped[x] += 1
            elif collision(x["text"], prior):
                skipped["overlap"] += 1
            else:
                prior.append((x["text"], grams(x["text"], 3)))
                data.append(x)
    return data, dict(skipped)


def references():
    ref, dev = [], []
    for g in (D, F):
        eligible = sorted(
            [x for x in v6.pool() if x["country"] != "Libyen" and x["group"] == g],
            key=lambda x: v6.sha(("ref7:" + x["id"]).encode()),
        )
        ref.extend(eligible[:150])
        dev.extend(eligible[150:])
    return sorted(ref, key=lambda x: x["id"]), dev


def scramble(s, mode, seed):
    a = 4 if mode in ("prefix", "both") else 0
    b = len(s) - (4 if mode in ("suffix", "both") else 0)
    return s[:a] + "".join(random.Random(seed).sample(s[a:b], b - a)) + s[b:]


class Index:
    def __init__(self, ref):
        self.ref = ref
        self.models = []
        for analyzer, span in [("char", (1, 1)), ("char", (2, 4)), (v6.edges, (1, 1))]:
            vec = TfidfVectorizer(
                analyzer=analyzer, ngram_range=span, lowercase=False, sublinear_tf=True
            )
            mat = vec.fit_transform([x["text"] for x in ref])
            means = normalize(
                np.vstack(
                    [
                        np.asarray(mat[[x["group"] == g for x in ref]].mean(axis=0))
                        for g in (D, F)
                    ]
                )
            )
            self.models.append((vec, mat, means[0] - means[1]))

    def score(self, s, seed, threshold):
        preds = {"majority": F}
        ties = ["majority"]
        lengths = [abs(len(s) - len(x["text"])) for x in self.ref]
        preds["length"] = self.ref[int(np.argmin(lengths))]["group"]
        if lengths.count(min(lengths)) > 1:
            ties.append("length")
        for m, (vec, mat, axis) in enumerate(self.models):
            q = vec.transform([s])
            if m < 2:
                k = ("unigram", "nearest")[m]
                a = (q @ mat.T).toarray()[0]
                preds[k] = self.ref[int(a.argmax())]["group"]
                if (a == a.max()).sum() > 1:
                    ties.append(k)
            if m == 1:
                body = float((q @ axis)[0])
                null = (
                    vec.transform(
                        [scramble(s, "both", f"{seed}:{i}") for i in range(39)]
                    )
                    @ axis
                )
                rank = 1 + int((abs(null) >= abs(body)).sum())
            if m == 2:
                edge = float((q @ axis)[0])
        delta = 0.7 * body + 0.3 * edge
        for k, v in [("body", body), ("edge", edge), ("combined", delta)]:
            preds[k] = D if v > 0 else F
            if v == 0:
                ties.append(k)
        preds["old"] = preds["combined"] if abs(delta) > threshold else None
        preds["guard"] = preds["old"] if rank <= 2 else None
        return {"pred": preds, "ties": ties, "rank": rank, "delta": delta}


def distances(x, y):
    a, b = x["text"], y["text"]
    u, v = Counter(a), Counter(b)
    return [
        abs(math.log(len(a) / len(b))),
        sum(abs(u[c] / len(a) - v[c] / len(b)) for c in sorted(u.keys() | v.keys()))
        / 2,
    ]


def matched(data):
    pairs = []
    for loc in sorted({x["place"] for x in data} - {"?"}):
        a, b = (
            [x for x in data if x["actual"] == g and x["place"] == loc] for g in (D, F)
        )
        if a and b:
            i, j = linear_sum_assignment([[sum(distances(x, y)) for y in b] for x in a])
            pairs.extend((a[u], b[v]) for u, v in zip(i, j, strict=True))
    return pairs


def count(rows, k="guard", kind="real"):
    valid = [x[kind] for x in rows]
    good = [x for x in rows if x[kind]["pred"][k]]
    errors = sum(x[kind]["pred"][k] != x["actual"] for x in good)
    return {
        "coverage": rate(len(good), len(rows)),
        "error": rate(errors, len(good)),
        "ties": sum(
            ("combined" if k in ("old", "guard") else k) in r["ties"] for r in valid
        ),
    }


def report(data):
    groups = {g: [x for x in data if x["actual"] == g] for g in (D, F, H)}
    main = groups[D] + groups[F]
    failed = []
    raw = {}
    for k in METHODS:
        table = {g: count(groups[g], k) for g in (D, F)}
        raw[k] = {"by_class": table}
        if all(groups[g] for g in (D, F)):
            raw[k]["mean_recall"] = (
                sum(
                    sum(x["real"]["pred"][k] == g for x in groups[g]) / len(groups[g])
                    for g in (D, F)
                )
                / 2
            )
    if min(len(groups[g]) for g in (D, F)) < 15:
        failed.append("size")
    if raw["combined"].get("mean_recall", 0) < 0.7 or raw["combined"].get(
        "mean_recall", 0
    ) <= raw["unigram"].get("mean_recall", 0):
        failed.append("raw")
    nulls = {}
    predicted = {}
    for g in (D, F):
        xs = groups[g]
        a = raw["guard"]["by_class"][g]
        if a["coverage"][0] * 2 < len(xs):
            failed.append(g + ".coverage")
        for k in ("old", "guard"):
            p = [x for x in main if x["real"]["pred"][k] == g]
            predicted.setdefault(k, {})[g] = rate(
                sum(x["actual"] != g for x in p), len(p)
            )
        for mode, r in [("actual", a["error"]), ("predicted", predicted["guard"][g])]:
            if not r[1] or 5 * r[0] > r[1]:
                failed.append(g + "." + mode)
        nulls[g] = {}
        for kind in NULLS:
            nulls[g][kind] = {
                k: count(xs, k, kind)["coverage"] for k in ("old", "guard")
            }
            if 10 * nulls[g][kind]["guard"][0] > len(xs):
                failed.append(g + "." + kind)
    honours = {k: count(groups[H], k)["coverage"] for k in ("old", "guard")}
    if not groups[H] or 10 * honours["guard"][0] > len(groups[H]):
        failed.append("honours")
    pairs = matched(main)

    def subset(xs):
        return {
            g: {
                k: count([x for x in xs if x["actual"] == g], k)
                for k in ("combined", "guard")
            }
            for g in (D, F)
        }

    def balance(p):
        return np.mean([distances(x, y) for x, y in p], axis=0).tolist() if p else None

    return {
        "performance": raw,
        "controls": nulls,
        "honours": honours,
        "predicted_error": predicted,
        "trimmed": {g: count(groups[g], "combined", "trim") for g in (D, F)},
        "matched": subset([x for p in pairs for x in p]),
        "before": balance([(a, b) for a in groups[D] for b in groups[F]]),
        "after": balance(pairs),
        "strata": {
            f: {
                str(val): subset([x for x in main if x[f] == val])
                for val in sorted({x[f] for x in main})
            }
            for f in ("place", "expanded")
        },
        "failures": failed,
        "screen": "HOLD" if failed else "internal pass",
        "release": "HOLD",
    }


def run(source, out):
    data, skipped = cohort(source)
    ref, dev = references()
    threshold = v6.calibration(ref, dev)
    index = Index(ref)
    timings = []
    for x in data:
        s = x["text"]
        for kind in ("real", *NULLS, "trim"):
            seed = f"v7:{x['id']}:{kind}"
            t = (
                s
                if kind == "real"
                else s[4:-4]
                if kind == "trim"
                else scramble(s, kind, seed)
            )
            if kind in NULLS and s == t:
                raise ValueError("unchanged shuffle")
            start = process_time_ns()
            x[kind] = index.score(t, seed, threshold)
            if kind == "real":
                timings.append((process_time_ns() - start) / 1e6)
    summary = report(data)
    summary.update(
        skipped=skipped,
        cutoff=threshold,
        local_digest=digest(data),
        nref=len(ref),
        ndev=len(dev),
    )
    save(out / "text-private.json", data)
    save(out / "text.json", summary)
    save(out / "text-ms.json", np.percentile(timings, [50, 95]).tolist())


if __name__ == "__main__":
    run(sys.argv[1], output(sys.argv[2]))
