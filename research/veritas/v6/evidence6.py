"""Read-only check of three pinned private artifacts. No extraction, JS or HTTP."""

import hashlib
import json
import re
import sys
from pathlib import Path
from zipfile import ZipFile

OWNER = "0555e699f9c9a117c51774ec74773de95841bb0b1bc4f40f1c4ebd14fbc0e0bb"
HOST = "10df2f35ab0c75928288fe7c44220da7f5e4256eb0f303b06b90b5f88fdd1ba8"
LESSON = "835cf4cc7083894d1d6fec608adf3da6b1cf3b58e4e334642d564eceed6cc2ec"
DOI = "10.20676/00000341"
KM = "https://github.com/rois-codh/kmnist/blob/eb78dc13345cb00a9ced461e9be277f845534dff/README.md"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def original(text):
    # Reverse the permitted editorial changes. Every id, number and fragment must survive.
    text = text.replace(
        f'doi:{DOI} · <a href="{KM}">CODH · KMNIST (GitHub)</a>',
        f'<a href="https://doi.org/{DOI}">doi:{DOI}</a>',
    )
    text = text.replace(f"doi:{DOI}\n{KM}", f"https://doi.org/{DOI}")
    text = re.sub(
        r'(<a href="https://collectionapi.metmuseum.org/public/collection/v1/objects/\d+">[^<]*) \(JSON\)</a>',
        r"\1</a>",
        text,
    )
    text = text.replace(
        "https://collectionapi.metmuseum.org/public/collection/v1/objects/",
        "https://www.metmuseum.org/art/collection/search/",
    )
    text = text.replace('href="/"', 'href="index.html"')
    return re.sub(r'href="([a-zA-Z0-9-]+)(?=[#"])', r'href="\1.html', text)


def audit(owner, host, lesson):
    for path, pin in zip((owner, host, lesson), (OWNER, HOST, LESSON), strict=True):
        require(
            hashlib.sha256(path.read_bytes()).hexdigest() == pin, "unexpected input"
        )
    with ZipFile(owner) as old, ZipFile(host) as new:
        payloads = set(old.namelist()) - {"manifest.json"}
        require(
            set(new.namelist()) == set(old.namelist()) | {"_headers", "404.html"},
            "inventory",
        )
        for key in sorted(payloads):
            content = new.read(key)
            if key.endswith(".html") or key == "notices.txt":
                content = original(content.decode()).encode()
            require(content == old.read(key), key)
    path = Path(__file__).resolve().parent.parent / "preview/results/text.jsonl"
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    actual = json.loads(
        re.search(r"const records = (.+);", lesson.read_text(encoding="utf8"))[1]
    )
    for key, group in [("all", None), ("d", "dedication"), ("f", "funerary")]:
        subset = [r["tfidf"] for r in rows if group is None or group == r["group"]]
        answers = [r for r in subset if r["accepted"]]
        require(
            actual[key]
            == {
                "n": len(subset),
                "answered": len(answers),
                "wrong": sum(not r["correct"] for r in answers),
            },
            key,
        )
    return {"payloads": len(payloads), "lesson": actual}


if __name__ == "__main__":
    print(json.dumps(audit(*map(Path, sys.argv[1:])), sort_keys=True))
