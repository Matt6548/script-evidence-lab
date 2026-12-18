"""Verify a separately received V7 ZIP against the #24 inventory and V7 pins."""

import argparse
import json
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from checks.v5.package import ROOT, pinned, sha
from checks.v6.pages import REVIEW, encode, record

from .release import CONFIG, CONFIG_SHA, CREDITS, REVIEW_SHA, ZIP_SHA

RECEIPT = ROOT / "docs/v7/candidate.json"
RECEIPT_SHA = "6fd90cbebb8174584ac995fd3a701cc5d8e486ffcf2523fbc5e4407fbf3bc5c4"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def audit(host, target):
    receipt = RECEIPT.read_bytes()
    require(sha(receipt) == RECEIPT_SHA, "Receipt digest")
    pins = json.loads(receipt)
    original = pinned(host, 1694076, ZIP_SHA)
    review = json.loads(pinned(REVIEW, 9109, REVIEW_SHA))
    old = review["public"] | review["provider_only"]
    data = pinned(target, pins["candidate"]["bytes"], pins["candidate"]["sha256"])
    require(pins["configuration"] == record(pinned(CONFIG, 292, CONFIG_SHA)), "Config")
    expected = old | {
        "notices.txt": pins["notice"],
        "manifest.json": pins["public_manifest"],
    }
    with ZipFile(BytesIO(original)) as before, ZipFile(BytesIO(data)) as after:
        require(sorted(after.namelist()) == sorted(expected), "File list")
        require(
            after.testzip() is None
            and all(i.external_attr >> 16 == 0o100644 for i in after.infolist()),
            "CRC or file type",
        )
        actual = {name: record(after.read(name)) for name in after.namelist()}
        require(actual == expected, "Unexpected member")
        notice = after.read("notices.txt")
        credits = before.read("notices.txt").partition(CREDITS)
        require(
            credits[1] and notice.endswith(credits[1] + credits[2]), "Credits changed"
        )
        require(
            b"Internal review only" not in notice
            and "без общей лицензии на код".encode() in notice,
            "Scope",
        )
        manifest = json.loads(after.read("manifest.json"))
        require(
            manifest["review"] == "HOLD" and manifest["parent_zip_sha256"] == ZIP_SHA,
            "Review or parent",
        )
        require(
            manifest["files"]
            == {
                k: v
                for k, v in expected.items()
                if k not in {"manifest.json", "_headers"}
            },
            "Public pins",
        )
        require(
            manifest["links"] == json.loads(before.read("manifest.json"))["links"],
            "Citations",
        )
    return {
        "baseline": pins["baseline"],
        "archive": record(data),
        "configuration": pins["configuration"],
        "public": {k: v for k, v in actual.items() if k != "_headers"},
        "provider_only": review["provider_only"],
        "changed": sorted(k for k in actual if actual[k] != old[k]),
        "deployment": "HOLD",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("host", type=Path)
    p.add_argument("target", type=Path)
    args = p.parse_args()
    import sys

    sys.stdout.buffer.write(encode(audit(args.host, args.target)))
