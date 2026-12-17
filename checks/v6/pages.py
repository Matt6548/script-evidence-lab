"""Build only the hosting derivative from the exact #17 handoff. No network."""

import argparse
import json
import re
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from checks.v5.package import CANDIDATE, ZIP_SHA, pinned, sha, verified_files

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parents[1] / "docs/v6/review.json"
OLD_MET = "https://www.metmuseum.org/art/collection/search/"
MET = "https://collectionapi.metmuseum.org/public/collection/v1/objects/"
DOI = "10.20676/00000341"
OLD_KM = "https://doi.org/" + DOI
KM = "https://github.com/rois-codh/kmnist/blob/eb78dc13345cb00a9ced461e9be277f845534dff/README.md"


def record(data):
    return {"bytes": len(data), "sha256": sha(data)}


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2) + "\n").encode("ascii")


def canonical(name):
    return "/" if name == "index.html" else name.removesuffix(".html")


def rewrite(name, text):
    if name.endswith(".html"):
        text = re.sub(
            r'href="([A-Za-z0-9-]+\.html)(?=[#"])',
            lambda m: 'href="' + canonical(m[1]),
            text,
        )
        text = re.sub(
            r'(<a href="' + re.escape(OLD_MET) + r'\d+">)([^<]+)(</a>)',
            r"\1\2 (JSON)\3",
            text,
        )
        text = text.replace(
            f'<a href="{OLD_KM}">doi:{DOI}</a>',
            f'doi:{DOI} · <a href="{KM}">CODH · KMNIST (GitHub)</a>',
        )
    elif name == "notices.txt":
        text = text.replace(OLD_KM, f"doi:{DOI}\n{KM}")
    return text.replace(OLD_MET, MET).replace(OLD_KM, KM)


def build(source):
    original = verified_files(source)
    manifest = json.loads(original["manifest.json"])
    files = {}
    for name, raw in original.items():
        if name == "manifest.json":
            continue
        if name.endswith(".html") or name == "notices.txt":
            raw = rewrite(name, raw.decode()).encode()
        files[name] = raw
    files["404.html"] = (HERE / "404.html").read_bytes()
    manifest.update(
        format="sel.pages.v6",
        source_zip_sha256=ZIP_SHA,
        files={n: record(data) for n, data in files.items()},
        links=sorted(rewrite("", url) for url in manifest["links"]),
    )
    files["manifest.json"] = encode(manifest)
    control = {"_headers": (HERE / "_headers").read_bytes()}
    review = {
        "upstream": CANDIDATE,
        "source_zip_sha256": ZIP_SHA,
        "review": "HOLD",
        "public": {n: record(d) for n, d in files.items()},
        "provider_only": {n: record(d) for n, d in control.items()},
        "changed": sorted(n for n in original if original[n] != files[n]),
        "added": ["404.html", "_headers"],
    }
    out = BytesIO()
    with ZipFile(out, "w", compression=ZIP_STORED) as archive:
        for name, data in sorted((files | control).items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    data = out.getvalue()
    return data, encode(dict(review, archive=record(data)))


def check(source, target):
    data, review = build(source)
    if REVIEW.read_bytes() != review:
        raise ValueError("Review manifest mismatch")
    pinned(target, len(data), sha(data))
    return review


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--check", action="store_true")
    parser.add_argument(
        "--propose",
        type=Path,
        help="Write a proposed external review manifest to a new file",
    )
    args = parser.parse_args()
    if args.check and args.propose:
        parser.error("Use --check alone")
    data, review = build(args.source)
    if args.propose:
        with args.propose.open("xb") as f:
            f.write(review)
    elif not args.check:
        if REVIEW.read_bytes() != review:
            raise ValueError("Review manifest mismatch")
        with args.target.open("xb") as f:
            f.write(data)
    if not args.propose:
        check(args.source, args.target)
    print("HOLD", len(data), sha(data), "review", sha(review))


if __name__ == "__main__":
    main()
