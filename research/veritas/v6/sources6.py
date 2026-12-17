"""Rebuild one inventory at a time from public pinned Git repositories."""

import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "v5"))
import collect

GROUPS, git, save, sha = collect.GROUPS, collect.git, collect.save, collect.sha
lines, rows = collect.lines, collect.rows

HARD = ("gudea", "jerichoSkull", "kourosHead", "mentuemhatStatue", "statueOfRy")
POOL = sorted((*HARD, "brickstamp", "falseDoorOfPtahshepses", "moldGoldCape"))


def previous():
    old = set()
    for k, field in [("v4", "photos"), ("v5", "selected")]:
        data = json.loads((ROOT.parent / k / "inputs/photos.json").read_bytes())
        for obj in data.get("museum", data).values():
            old.update(x["sha256"] for x in obj[field])
    return old


def prepare(repo, pin, cache):
    name = repo.name
    records = defaultdict(list)
    skipped = Counter()
    seen = previous()
    if name not in POOL:
        raise ValueError(name)
    if name == "mentuemhatStatue":
        terms = git(repo, "show", pin + ":README.md")
        if (
            b"Creative Commons By Attribution Share-Alike Non-Commercial license"
            not in terms
        ):
            raise ValueError(name)
        license_id = "CC BY-NC-SA (version unspecified)"
    else:
        terms = git(repo, "show", pin + ":LICENSE.md")
        if b"Attribution-NonCommercial-ShareAlike 4.0 International" not in terms:
            raise ValueError(name)
        license_id = "CC-BY-NC-SA-4.0"
    listing = git(repo, "ls-tree", "-r", pin).decode().splitlines()
    files = [
        line.split("\t")
        for line in listing
        if re.search(r"\timages/.*\.jpe?g$", line, re.IGNORECASE)
    ]
    with subprocess.Popen(
        ["git", "-C", repo, "cat-file", "--batch"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as proc:
        for meta, path in files:
            oid = meta.split()[-1]
            proc.stdin.write((oid + "\n").encode())
            proc.stdin.flush()
            blob, kind, size = proc.stdout.readline().decode().split()
            raw = proc.stdout.read(int(size))
            if oid != blob or kind != "blob" or proc.stdout.read(1) != b"\n":
                raise ValueError(path)
            digest = sha(raw)
            if digest in seen:
                skipped["duplicate_or_previous"] += 1
                continue
            seen.add(digest)
            with Image.open(BytesIO(raw), formats=["JPEG"]) as im:
                ex = im.getexif()
                camera = (ex.get(272) or "").strip()
                time = ex.get_ifd(34665).get(36867) or ""
                if not camera or not re.fullmatch(
                    r"\d{4}:\d\d:\d\d \d\d:\d\d:\d\d", time
                ):
                    skipped["metadata"] += 1
                    continue
            records[(time[:10], camera)].append(
                {"path": path, "sha256": digest, "camera": camera, "time": time}
            )
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError(name)
    groups = sorted(records, key=lambda x: (-len(records[x]), x))
    selected = []
    for j, group in enumerate(groups[:2]):
        batch = sorted(records[group], key=lambda r: (r["time"], r["path"]))
        if len(batch) < (4 if j else 12):
            break
        for b in range(4):
            chunk = batch[b * len(batch) // 4 : (b + 1) * len(batch) // 4]
            roles = (
                [("series", len(chunk) // 2)]
                if j
                else [("refA", 0), ("refB", -1), ("view", len(chunk) // 2)]
            )
            for role, i in roles:
                x = chunk[i]
                raw = git(repo, "show", pin + ":" + x["path"])
                if sha(raw) != x["sha256"]:
                    raise ValueError("digest")
                with Image.open(BytesIO(raw), formats=["JPEG"]) as im:
                    small = ImageOps.fit(
                        ImageOps.exif_transpose(im).convert("L"),
                        (320, 320),
                        Image.Resampling.LANCZOS,
                    )
                pixels = small.tobytes()
                (cache / x["sha256"]).write_bytes(pixels)
                selected.append(dict(x, fold=b, role=role, gray=sha(pixels)))
    return {
        "revision": pin,
        "license": license_id,
        "terms_sha256": sha(terms),
        "n": len(files),
        "skipped": skipped,
        "groups": [[a, b, len(records[a, b])] for a, b in groups],
        "selected": selected,
        "source": f"https://github.com/BritishMuseumDH/{name}/tree/{pin}",
    }


if __name__ == "__main__":
    base, cache, output = map(Path, sys.argv[1:])
    cache.mkdir(exist_ok=True)
    pins = json.loads((ROOT / "pins.json").read_bytes())
    save(output, {k: prepare(base / k, pins[k], cache) for k in POOL})
