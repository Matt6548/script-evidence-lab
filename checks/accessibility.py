"""Supplementary scan of the V4 export using separately installed axe-core."""

import argparse
import os
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import django
from playwright.sync_api import sync_playwright

from preview.export import ROUTES, build


def run(archive, axe):
    if archive.read_bytes() != build():
        raise ValueError("archive does not match a fresh build")
    with TemporaryDirectory() as temp, sync_playwright() as p:
        with ZipFile(archive) as z:
            z.extractall(temp)
        b = p.chromium.launch(executable_path=os.getenv("CHROMIUM") or None)
        page = b.new_page()
        page.set_default_timeout(5000)
        page.add_init_script(path=str(axe))
        violations = Counter()
        incomplete = Counter()
        scans = 0
        for width in (360, 1440):
            page.set_viewport_size({"width": width, "height": 900})
            for name in ROUTES.values():
                page.goto((Path(temp) / name).as_uri())
                page.evaluate("document.fonts.ready")
                if page.locator("[data-image]").count():
                    page.wait_for_selector("#photo-status", state="hidden")
                if page.locator("#show").count():
                    page.locator("#show").click()
                if page.locator(".options").count():
                    page.locator(".options button").last.click()
                page.evaluate(
                    "document.querySelectorAll('details').forEach(el=>el.open=true)"
                )
                results = page.evaluate("""async ()=>{
                    const r=await axe.run({runOnly: {type:"tag",values:["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa"]}});
                    return {v:r.violations.map(x=>[x.id,x.nodes.map(n=>n.target).join(",")]),i:r.incomplete.map(x=>x.id)};
                }""")
                scans += 1
                for rule, node in results["v"]:
                    violations[(rule, node)] += 1
                incomplete.update(results["i"])
        print("axe-core", page.evaluate("axe.version"), scans, "scans")
        print("Manual checks", dict(incomplete))
        b.close()
        if violations:
            raise SystemExit(str(violations))
        print("No automated violations reported")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("axe", type=Path)
    args = parser.parse_args()
    os.environ["LAB_MODE"] = "visitor"
    os.environ["DJANGO_SETTINGS_MODULE"] = "platformlab.settings"
    django.setup()
    run(args.archive, args.axe)
