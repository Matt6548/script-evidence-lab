"""Run keyboard, calculation and automated accessibility checks on the private lesson."""

import argparse
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

from .academy import build


def run(file, axe, shots):
    if file.read_bytes() != build():
        raise ValueError("Unexpected lesson")
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or None)
        p = browser.new_page()
        p.on(
            "console",
            lambda m: errors.append(m.text[:180]) if m.type == "error" else None,
        )
        p.on("pageerror", lambda m: errors.append(str(m)))
        p.on(
            "request",
            lambda r: errors.append(r.url) if r.url != file.as_uri() else None,
        )
        p.add_init_script(path=str(axe))
        p.goto(file.as_uri())
        assert not errors, errors
        scans = 0
        for w in (360, 390, 1440):
            p.set_viewport_size({"width": w, "height": 900})
            for lang in ("ru", "uz", "en"):
                p.locator(f"button[lang={lang}]").press("Enter")
                assert p.locator("html").get_attribute("lang") == lang
                p.locator("#tie").press("Space")
                feedback = p.inner_text("#feedback")
                p.locator("#dedication").press("Enter")
                assert feedback and p.inner_text("#feedback") != feedback
                if not p.locator("details").evaluate("d=>d.open"):
                    p.locator("summary").press("Enter")
                for key, counts in [
                    ("all", [70, 42, 8]),
                    ("d", [21, 31, 8]),
                    ("f", [49, 11, 0]),
                ]:
                    p.locator("#" + key).press("Enter")
                    assert [
                        int(x) for x in p.locator(".numbers b").all_text_contents()
                    ] == counts
                    assert [
                        p.locator("#dots ." + s).count()
                        for s in ("good", "bad", "empty")
                    ] == counts
                    assert p.evaluate(
                        "document.documentElement.scrollWidth<=innerWidth"
                    )
                    assert not errors, errors
                    issues = p.evaluate(
                        """async()=>{const r=await axe.run({runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}});return [...r.violations,...r.incomplete].map(x=>[x.id,x.nodes.map(n=>n.target)])}"""
                    )
                    assert not issues, (lang, w, issues)
                    scans += 1
                    if shots and key == "all" and lang == "ru":
                        p.screenshot(
                            path=str(shots / f"lesson-{w}.jpg"), full_page=True
                        )
        print(browser.version, scans, "states and axe scans passed")
        browser.close()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path)
    p.add_argument("axe", type=Path)
    p.add_argument("--shots", type=Path)
    args = p.parse_args()
    run(args.file.resolve(), args.axe, args.shots)
