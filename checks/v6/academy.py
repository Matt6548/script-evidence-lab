"""Make a standalone companion. Never added to the hosting manifest."""

import argparse
import base64
import hashlib
import json
from pathlib import Path

from checks.v5.package import ROOT, sha

HERE = Path(__file__).with_name("lesson")


def build():
    raw = (ROOT / "preview/recorded.json").read_bytes()
    if sha(raw) != "d985ad4d31dba65b48a44784f20684691f2b506acbf9169896f9f6900af6f00f":
        raise ValueError("Re-review V3 counts and translations")
    data = json.loads(raw)["text"]
    records = {
        key: {
            field: data[group]["tfidf"][field] for field in ["n", "answered", "wrong"]
        }
        for key, group in [("all", "all"), ("d", "dedication"), ("f", "funerary")]
    }
    template = (HERE / "template.html").read_text(encoding="utf8")
    script = (
        (HERE / "app.js")
        .read_text(encoding="utf8")
        .replace("__DATA__", json.dumps(records))
    )
    css = (HERE / "style.css").read_text(encoding="utf8")

    def digest(s):
        return base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()

    return (
        template.replace("@CODE@", digest(script))
        .replace("@STYLE@", digest(css))
        .replace("@CSS@", css)
        .replace("@JS@", script)
        .encode()
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    data = build()
    with args.output.open("xb") as f:
        f.write(data)
    print(len(data), sha(data))
