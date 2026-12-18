"""Offline V7 release preparation. Does not authenticate, upload or deploy."""

import argparse
import json
import stat
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from checks.v5.package import pinned, sha
from checks.v6.pages import REVIEW, encode, record

BASE = "4e6f0ebc06e348c8a52f0a94823ff1e67101e764"
ZIP_SHA = "10df2f35ab0c75928288fe7c44220da7f5e4256eb0f303b06b90b5f88fdd1ba8"
REVIEW_SHA = "a72a16356f39fb7471e98131f0f3286cffcb1d2fdff30509b961590940409356"
CONFIG = Path(__file__).with_name("assets.json")
CONFIG_SHA = "7f54b58223c2f9fd5cf5884d14361a561d84e8f1b83613ff714e5066d8183a94"
# Owner scope recorded at #22 issuecomment-7833800910. No upload authority.
APPROVED_NOTICE_SHA = "ea681524b05cb8d093ef884caf2489d18dbc34990df5ed874c938f7c63d3eb39"
CREDITS = b"The Metropolitan Museum of Art, New York."


def read_host(path):
    """Trust only an exact outer pin and the matching, independently pinned inventory."""
    data = pinned(path, 1694076, ZIP_SHA)
    review = json.loads(pinned(REVIEW, 9109, REVIEW_SHA))
    expected = review["public"] | review["provider_only"]
    with ZipFile(BytesIO(data)) as z:
        if sorted(z.namelist()) != sorted(expected) or z.testzip() is not None:
            raise ValueError("Host inventory")
        files = {name: z.read(name) for name in expected}
    if {n: record(b) for n, b in files.items()} != expected:
        raise ValueError("Host payload")
    return files


def derivative(source):
    """Apply only a reviewed front notice. Preserve third-party credits and science."""
    if not APPROVED_NOTICE_SHA:
        raise ValueError("HOLD: missing owner software notice pin")
    notice = Path(__file__).with_name("approved-notice.txt").read_bytes()
    if sha(notice) != APPROVED_NOTICE_SHA or not notice.decode().strip():
        raise ValueError("Unreviewed software notice")
    original = source["notices.txt"]
    _, marker, credits = original.partition(CREDITS)
    if not marker or CREDITS in credits or CREDITS in notice:
        raise ValueError("Attribution boundary")
    files = source.copy()
    files["notices.txt"] = notice.rstrip() + b"\n\n" + marker + credits
    manifest = json.loads(files["manifest.json"])
    manifest["files"]["notices.txt"] = record(files["notices.txt"])
    manifest["format"] = "sel.assets.v7"
    manifest["parent_zip_sha256"] = ZIP_SHA
    manifest["review"] = "HOLD"
    manifest["review_scope"] = (
        "Scientific claims. Release decisions are recorded separately."
    )
    files["manifest.json"] = encode(manifest)
    return files


def archive(files):
    result = BytesIO()
    with ZipFile(result, "w", compression=ZIP_STORED) as z:
        for name in sorted(files):
            item = ZipInfo(name)
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            z.writestr(item, files[name])
    return result.getvalue()


def prepare(host, with_notice=False):
    files = read_host(host)
    if with_notice:
        files = derivative(files)
    config = pinned(CONFIG, 292, CONFIG_SHA)
    payload = archive(files)
    if not with_notice and sha(payload) != ZIP_SHA:
        raise ValueError("Unexpected packaging drift")
    receipt = encode(
        {
            "baseline": BASE,
            "baseline_zip_sha256": ZIP_SHA,
            "baseline_review_sha256": REVIEW_SHA,
            "candidate": record(payload),
            "configuration": record(config),
            "provider_only": {"_headers": record(files["_headers"])},
            "public_manifest": record(files["manifest.json"]),
            "public_count": len(files) - 1,
            "notice": record(files["notices.txt"]),
            "mode": "rights-review" if with_notice else "frozen-baseline",
            "deployment": "HOLD",
            "origin": None,
        }
    )
    entries = {"public/" + name: data for name, data in files.items()}
    return entries | {
        "assets.json": config,
        "receipt.json": receipt,
        "candidate.zip": payload,
    }


def verify(root, expected):
    """Check the entire isolated directory, including hidden names and nested links."""
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Missing or linked stage")
    folders = {
        str(p) for name in expected for p in Path(name).parents if p != Path(".")
    }
    seen = set()

    def visit(folder):
        for item in folder.iterdir():
            name = item.relative_to(root).as_posix()
            mode = item.lstat().st_mode
            if name in folders and stat.S_ISDIR(mode):
                visit(item)
            elif name in expected and stat.S_ISREG(mode) and item.stat().st_nlink == 1:
                pinned(item, len(expected[name]), sha(expected[name]))
                seen.add(name)
            else:
                raise ValueError(f"Unlisted or linked entry: {name}")

    visit(root)
    if seen != expected.keys():
        raise ValueError("Missing staged file")


def stage(root, entries):
    root.mkdir(mode=0o700)
    for name, data in entries.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(data)
    verify(root, entries)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("host", type=Path, help="Original V6 hosting ZIP")
    p.add_argument("directory", type=Path)
    p.add_argument("--check", action="store_true")
    p.add_argument(
        "--with-notice",
        action="store_true",
        help="Only after rights wording is pinned in review",
    )
    args = p.parse_args()
    try:
        entries = prepare(args.host, args.with_notice)
        if args.check:
            verify(args.directory, entries)
        else:
            stage(args.directory, entries)
    except (ValueError, OSError) as exc:
        p.exit(2, f"STOP {exc}\n")
    print(entries["receipt.json"].decode(), end="")


if __name__ == "__main__":
    main()
