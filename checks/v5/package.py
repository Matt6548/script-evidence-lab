"""Package the exact frozen ZIP for an isolated document root. No server or network."""

import argparse
import hashlib
import json
import tarfile
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
CANDIDATE = "93f510cb353f2b9f587fcd5c2fa31d16bbb98e3a"
MANIFEST = ROOT / "docs/v4/manifest.json"
MANIFEST_SHA = "00b9cc7fa3c05f61af46d676f024889b1843e346cb4ae80fe4ebd31065dc183c"
ZIP_SHA = "0555e699f9c9a117c51774ec74773de95841bb0b1bc4f40f1c4ebd14fbc0e0bb"
ZIP_SIZE = 1178970


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pinned(path, size, digest):
    with path.open("rb") as source:
        data = source.read(size + 1)
    if len(data) != size or sha(data) != digest:
        raise ValueError(f"Unexpected length or SHA-256 for {path.name}")
    return data


def inventory():
    raw = pinned(MANIFEST, 9383, MANIFEST_SHA)
    manifest = json.loads(raw)
    entries = manifest["files"]
    if (
        manifest["review"] != "HOLD"
        or len(entries) != 51
        or sum(n.endswith(".html") for n in entries) != 42
        or sum(entry["bytes"] for entry in entries.values()) != 1678909
    ):
        raise ValueError("Unexpected release inventory")
    return {**entries, "manifest.json": {"bytes": len(raw), "sha256": MANIFEST_SHA}}


def verified_files(archive):
    """Verify the outer container before decoding, then check every member."""
    raw = pinned(archive, ZIP_SIZE, ZIP_SHA)
    approved = inventory()
    files = {}
    with ZipFile(BytesIO(raw)) as source:
        if sorted(source.namelist()) != sorted(approved):
            raise ValueError("Unexpected member list")
        for name in sorted(approved):
            item = source.getinfo(name)
            if (
                item.external_attr >> 16 != 0o100644
                or item.file_size != approved[name]["bytes"]
            ):
                raise ValueError(name)
            data = source.read(item)
            if sha(data) != approved[name]["sha256"]:
                raise ValueError(name)
            files[name] = data
    return files


def pack(archive):
    buffer = BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.USTAR_FORMAT) as out:
        for name, data in verified_files(archive).items():
            item = tarfile.TarInfo(name)
            item.size = len(data)
            item.mode = 0o644
            item.mtime = 0
            out.addfile(item, BytesIO(data))
    return buffer.getvalue()


def verify_tar(path, expected):
    # Reject noncanonical containers, including trailers and duplicate entries,
    # before any TAR parsing. Recheck all file bytes using the Git manifest.
    raw = pinned(path, len(expected), sha(expected))
    entries = inventory()
    files = {}
    with tarfile.open(fileobj=BytesIO(raw), mode="r:") as archive:
        if archive.getnames() != sorted(entries):
            raise ValueError("Hosting inventory")
        for item in archive:
            if (
                not item.isfile()
                or item.mode != 0o644
                or item.size != entries[item.name]["bytes"]
            ):
                raise ValueError(item.name)
            data = archive.extractfile(item).read()
            if sha(data) != entries[item.name]["sha256"]:
                raise ValueError(item.name)
            files[item.name] = data
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Exact #17 ZIP")
    parser.add_argument("target", type=Path, help="Separate uncompressed .tar file")
    parser.add_argument(
        "--check", action="store_true", help="Verify an existing TAR without writing"
    )
    args = parser.parse_args()
    if args.target.suffix != ".tar":
        parser.error("expected .tar")
    data = pack(args.source)
    if not args.check:
        with args.target.open("xb") as target:
            target.write(data)
    files = verify_tar(args.target, data)
    print("ASTRA #17", CANDIDATE)
    print("ZIP", ZIP_SIZE, ZIP_SHA)
    print("TAR", len(data), sha(data))
    print(
        len(files),
        "verified members including manifest ·",
        sum(map(len, files.values())),
        "bytes · HOLD",
    )


if __name__ == "__main__":
    main()
