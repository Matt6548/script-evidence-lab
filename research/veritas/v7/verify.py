"""Verify local-only evidence against the aggregate records before interpretation."""

import json
import sys
from collections import Counter
from pathlib import Path

import external as t
import orientation as o
from common7 import ROOT, digest
from met import IDS


def require(check, label):
    if not check:
        raise ValueError(label)


def validate(folder):
    def read(name):
        return json.loads((folder / name).read_bytes())

    text = read("text-private.json")
    photos = read("photos-private.json")
    matrix = read("vision-private.json")
    for row in matrix:
        row["scores"] = {int(k): v for k, v in row["scores"].items()}
    releases = ROOT / "results"
    for kind in ("vision", "text"):
        require(
            read(kind + ".json")
            == json.loads((releases / (kind + ".json")).read_bytes()),
            kind + " summary drift",
        )
    summary = read("text.json")
    require(digest(text) == summary["local_digest"], "text rows")
    require(len(text) == len({x["id"] for x in text}) == 74, "unique XML records")
    require(
        Counter(x["actual"] for x in text) == {t.D: 36, t.F: 24, t.H: 14},
        "group labels",
    )
    require(all(x["license"] == "CC-BY-2.0-UK" for x in text), "license")
    for row in text:
        for k in ("real", *t.NULLS, "trim"):
            v = row[k]
            p = v["pred"]
            require(
                p["old"]
                == (p["combined"] if abs(v["delta"]) > summary["cutoff"] else None),
                "score cutoff",
            )
            require(p["guard"] == (p["old"] if v["rank"] <= 2 else None), "rank cutoff")
    require(all(summary[k] == v for k, v in t.report(text).items()), "text recount")
    ref, _ = t.references()
    for r, x in zip(t.v6.predict(ref, text), text, strict=True):
        require(abs(r["delta"] - x["real"]["delta"]) < 1e-12, "V6 margin")
        for key in ("unigram", "nearest"):
            require(r[key] == x["real"]["pred"][key], "V6 baseline")
    summary = read("vision.json")
    records = {int(k): v for k, v in photos.items()}
    require(
        digest(records) == summary["inventory_digest"] and set(records) == set(IDS),
        "inventory",
    )
    require(digest(matrix) == summary["matrix_digest"], "matrix drift")
    gallery = {k for k, v in records.items() if isinstance(v, dict)}
    require(len(gallery) == 26, "cohort size")
    for field in ("sha", "pixels"):
        require(
            len({records[k][view][field] for k in gallery for view in ("ref", "query")})
            == 52,
            "photo uniqueness",
        )
    keys = {(r["id"], r["kind"], r["method"]) for r in matrix}
    require(
        len(keys) == len(matrix)
        and keys == {(i, k, m) for i in gallery for k in o.KINDS for m in o.METHODS},
        "probe grid",
    )
    for r in matrix:
        require(
            set(r["scores"])
            == (gallery - {r["id"]} if r["kind"] == "absent" else gallery),
            "gallery membership",
        )
    require(all(summary[k] == v for k, v in o.report(matrix).items()), "vision recount")
    print("PASS · 74 editions, 52 photos, 312 visual trials · both screens HOLD")


if __name__ == "__main__":
    validate(Path(sys.argv[1]))
