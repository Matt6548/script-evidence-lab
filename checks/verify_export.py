"""Verify the internal ZIP against the reviewed checkout. No packages or extraction."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

REVIEW = Path(__file__).resolve().parents[1] / "docs/v4/manifest.json"


def verify(path):
    recorded = REVIEW.read_bytes()
    manifest = json.loads(recorded)
    entries = manifest["files"]
    if manifest["review"] != "HOLD" or path.stat().st_size > 4 * 1024 * 1024:
        raise ValueError("scope or size mismatch")
    with ZipFile(path) as archive:
        if sorted(archive.namelist()) != sorted([*entries, "manifest.json"]):
            raise ValueError("unexpected, missing or duplicate archive member")
        for name, expected in {
            **entries,
            "manifest.json": {
                "bytes": len(recorded),
                "sha256": sha256(recorded).hexdigest(),
            },
        }.items():
            item = archive.getinfo(name)
            if (
                item.file_size != expected["bytes"]
                or item.external_attr >> 16 != 0o100644
                or sha256(archive.read(item)).hexdigest() != expected["sha256"]
            ):
                raise ValueError(f"unverified file: {name}")
    return len(entries)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    path = cli.parse_args().archive
    print(verify(path), "payloads + reviewed manifest OK")
    print("ZIP SHA-256", sha256(path.read_bytes()).hexdigest())
