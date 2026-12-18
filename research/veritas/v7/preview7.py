"""Cross-check the actual V6 and V7 deliverables against raw V3 scores, without a browser."""

import hashlib
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent.parent / "preview/results"
HOST = "10df2f35ab0c75928288fe7c44220da7f5e4256eb0f303b06b90b5f88fdd1ba8"
CANDIDATE = "912370aaec9d1cbb4bbd0899afa12dfe2ad82d4192008769389736eaba1bf967"
LESSON = "835cf4cc7083894d1d6fec608adf3da6b1cf3b58e4e334642d564eceed6cc2ec"
REV = "6d942c2bd601cb127089aed2379b3b4fc54e8d56"


def require(ok, key):
    if not ok:
        raise ValueError(key)


def expected():
    def raw(name):
        return [json.loads(s) for s in (ROOT / name).read_bytes().splitlines()]

    text = raw("text.jsonl")
    geo = raw("geometry.jsonl")
    require(
        len(text) == len({x["id"] for x in text}) == 120 and len(geo) == 384,
        "row count",
    )
    fractions = []
    exclusive = []
    lesson = {}
    for methods in [
        ("tfidf", "unigram", "majority"),
        ("combined", "forward", "frequency"),
    ]:
        primary, baseline, _ = methods
        for key, group in [("all", None), ("d", "dedication"), ("f", "funerary")]:
            pool = [x for x in text if group is None or x["group"] == group]
            n = len(pool)
            for method in methods:
                fractions.append((sum(x[method]["correct"] for x in pool), n))
            answered = [x[primary] for x in pool if x[primary]["accepted"]]
            wrong = sum(not x["correct"] for x in answered)
            fractions.extend([(len(answered), n), (wrong, len(answered))])
            if primary == "tfidf":
                lesson[key] = {"n": n, "answered": len(answered), "wrong": wrong}
            elif group is None:
                gate = (wrong, len(answered))
        fractions.append(
            (sum(x["shuffle_accepted"] for x in text), len(text))
            if primary == "tfidf"
            else gate
        )
        exclusive.append(
            tuple(
                sum(r[a]["correct"] and not r[b]["correct"] for r in text)
                for a, b in [(primary, baseline), (baseline, primary)]
            )
        )

    def part(m, k="paired"):
        return [x for x in geo if x["method"] == m and x["kind"] == k]

    for method in ("gradient", "pixels", "fixed"):
        trials = part(method)
        fractions.append((sum(x["correct"] for x in trials), len(trials)))
    a = [x for x in part("gradient") if x["accepted"]]
    fractions.extend(
        [(len(a), len(part("gradient"))), (sum(not x["correct"] for x in a), len(a))]
    )
    neg = part("gradient", "permuted")
    fractions.append((sum(x["accepted"] for x in neg), len(neg)))
    for kind in ("paired", "permuted"):
        tests = part("pixels", kind)
        fractions.append(
            (sum(x["score"] >= 0.8 and x["margin"] >= 0.04 for x in tests), len(tests))
        )
    return fractions, exclusive, lesson


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def check(content, fractions, exclusive):
    parser = Document()
    parser.feed(content)
    parser.close()
    s = " ".join(parser.parts)
    actual = [(int(a), int(b)) for a, b in re.findall(r"(\d+)\s*/\s*(\d+)", s)]
    require(actual == fractions, "fractions")
    for a, b in exclusive:
        require(
            re.search(rf"\b{a}\s*/\s*[^0-9/]{{1,55}}\b{b}\b", s), "paired discordance"
        )


def audit(host, lesson, candidate=None):
    for path, pin in [(host, HOST), (lesson, LESSON)]:
        require(
            hashlib.sha256(path.read_bytes()).hexdigest() == pin, "unexpected artifact"
        )
    fractions, pairs, counts = expected()
    with ZipFile(host) as z:
        meta = json.loads(z.read("manifest.json"))
        require(
            meta["review"] == "HOLD" and meta["comparison_revision"] == REV, "manifest"
        )
        for lang in ("en", "ru", "uz"):
            check(z.read(lang + "-methods.html").decode(), fractions, pairs)
    if candidate is not None:
        require(
            hashlib.sha256(candidate.read_bytes()).hexdigest() == CANDIDATE,
            "unexpected V7",
        )
        with ZipFile(host) as old, ZipFile(candidate) as new:
            require(
                len(old.namelist())
                == len(new.namelist())
                == len(set(old.namelist()))
                == 54
                and set(old.namelist()) == set(new.namelist()),
                "inventory",
            )
            require(
                {k for k in old.namelist() if old.read(k) != new.read(k)}
                == {"manifest.json", "notices.txt"},
                "payload drift",
            )
            anchor = b"The Metropolitan Museum of Art, New York."
            old_credit = old.read("notices.txt").partition(anchor)
            new_credit = new.read("notices.txt").partition(anchor)
            require(old_credit[1] and old_credit[1:] == new_credit[1:], "credit drift")
            meta7 = json.loads(new.read("manifest.json"))
            require(
                meta7["review"] == "HOLD"
                and meta7["parent_zip_sha256"] == HOST
                and meta7["comparison_revision"] == REV
                and meta7["links"] == meta["links"],
                "V7 manifest",
            )
            for lang in ("en", "ru", "uz"):
                check(new.read(lang + "-methods.html").decode(), fractions, pairs)
    embedded = json.loads(
        re.search(r"const records = (.+);", lesson.read_text(encoding="utf8"))[1]
    )
    require(embedded == counts, "lesson denominators")
    return {
        "fractions_per_language": len(fractions),
        "exclusive_pairs_per_language": len(pairs),
        "languages": 3,
        "candidate_checked": candidate is not None,
        "lesson": counts,
        "release": "HOLD",
    }


if __name__ == "__main__":
    print(json.dumps(audit(*map(Path, sys.argv[1:])), sort_keys=True))
