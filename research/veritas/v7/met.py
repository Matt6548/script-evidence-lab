"""Download only the fixed public Met sample. Keep all bytes outside the checkout."""

import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

from PIL import Image, ImageOps

API = "https://collectionapi.metmuseum.org/public/collection/v1/objects/"
HOST = "https://images.metmuseum.org/CRDImages/"
IDS = range(544220, 544260)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def retrieve(url, path, offline):
    if path.exists():
        return path.read_bytes()
    if offline:
        raise FileNotFoundError(path)
    with urlopen(url, timeout=25) as f:
        data = f.read(32 * 1024 * 1024 + 1)
    if len(data) > 32 * 1024 * 1024:
        raise ValueError("size")
    return data


def image(cache, small, full, offline):
    for url in dict.fromkeys([small, full]):
        if not url.startswith(HOST):
            continue
        path = cache / sha(url.encode())
        try:
            raw = retrieve(url, path, offline)
            with Image.open(BytesIO(raw), formats=["JPEG"]) as im:
                if im.width * im.height > 52000000:
                    continue
                grey = ImageOps.fit(
                    ImageOps.exif_transpose(im).convert("L"),
                    (320, 320),
                    Image.Resampling.LANCZOS,
                )
            if not path.exists():
                path.write_bytes(raw)
            return {"url": url, "sha": sha(raw), "pixels": sha(grey.tobytes())}, grey
        except (OSError, ValueError):
            continue
    raise ValueError("photo unavailable")


def pair(cache, i, offline):
    path = cache / str(i)
    try:
        raw = retrieve(API + str(i), path, offline)
        x = json.loads(raw)
        if x["objectID"] != i:
            raise ValueError("id")
        if not path.exists():
            path.write_bytes(raw)
    except (OSError, ValueError):
        return "metadata unavailable", None
    if x["isPublicDomain"] is not True or x["rightsAndReproduction"]:
        return "rights", None
    if not x["additionalImages"] or not x["primaryImage"]:
        return "no pair", None
    alt = x["additionalImages"][0]
    try:
        a, ref = image(cache, x["primaryImageSmall"], x["primaryImage"], offline)
        b, q = image(cache, alt.replace("/original/", "/web-large/"), alt, offline)
    except ValueError:
        return "photo unavailable", None
    return {
        "id": i,
        "source": API + str(i),
        "accession": x["accessionNumber"],
        "credit": x["creditLine"],
        "license": "CC0-1.0",
        "ref": a,
        "query": b,
    }, (ref, q)


def inventory(cache, offline=True):
    rows = {}
    photos = {}
    used = set()
    with ThreadPoolExecutor(3) as workers:
        for i, (entry, views) in zip(
            IDS, workers.map(lambda i: pair(cache, i, offline), IDS), strict=True
        ):
            if views:
                keys = {
                    entry[role][k]
                    for role in ("ref", "query")
                    for k in ("sha", "pixels")
                }
                if len(keys) != 4 or keys & used:
                    entry = "duplicate"
                else:
                    photos[i] = views
                    used.update(keys)
            rows[i] = entry
            if not offline:
                print(i, entry if not views else "pair", flush=True)
    return rows, photos


if __name__ == "__main__":
    cache = Path(sys.argv[1])
    if cache.resolve().is_relative_to(Path(__file__).resolve().parents[3]):
        raise ValueError("Use a private cache outside the repository")
    cache.mkdir(exist_ok=True)
    data, _ = inventory(cache, False)
    (cache / "inventory.json").write_text(
        json.dumps(data, sort_keys=True, indent=2) + "\n"
    )
