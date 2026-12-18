"""Repeatable Linux rehearsal. All requests target loopback. No provider login."""

import argparse
import json
import os
import shutil
import signal
import socket
import subprocess
import time
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory

from checks.v6.verify import BASE, browser, transport

from .release import prepare, stage, verify


def launch_args(binary, home, loopback):
    env = {
        "HOME": str(home),
        "PATH": os.environ["PATH"],
        "WRANGLER_SEND_METRICS": "false",
        "CLOUDFLARE_CF_FETCH_ENABLED": "false",
        "WRANGLER_HIDE_BANNER": "true",
        "CI": "true",
    }
    if loopback:
        shim = Path(__file__).resolve().parents[1] / "v6/loopback.cjs"
        env["NODE_OPTIONS"] = f'--require="{shim}"'
    binary = str(binary.absolute())
    dry = [
        binary,
        "deploy",
        "--dry-run",
        "--config",
        "assets.json",
        "--outdir",
        "../dry",
    ]
    dev = [
        binary,
        "dev",
        "--local",
        "--config",
        "assets.json",
        "--ip",
        "127.0.0.1",
        "--port",
        "8788",
        "--no-show-interactive-dev-session",
    ]
    return env, dry, dev


@contextmanager
def emulator(binary, work, loopback):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 8788))
    home = work.parent / "home"
    home.mkdir()
    env, dry, dev = launch_args(binary, home, loopback)
    subprocess.run(dry, cwd=work, env=env, timeout=60, check=True)
    with (work.parent / "server.log").open("w+") as log:
        child = subprocess.Popen(
            dev, cwd=work, env=env, stdout=log, stderr=log, start_new_session=True
        )
        try:
            for _ in range(120):
                if child.poll() is not None:
                    log.seek(0)
                    raise RuntimeError(log.read()[-800:])
                try:
                    with socket.create_connection(("127.0.0.1", 8788), timeout=1):
                        break
                except ConnectionRefusedError:
                    time.sleep(0.25)
            else:
                raise RuntimeError("Local emulator did not start")
            yield
            if child.poll() is not None:
                raise RuntimeError("Local emulator terminated")
        finally:
            if child.poll() is None:
                os.killpg(child.pid, signal.SIGTERM)
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    child.wait()


def guest_checks():
    from playwright.sync_api import sync_playwright

    client = HTTPConnection("127.0.0.1", 8788, timeout=10)
    try:
        for name in ("index", "ru", "uz"):
            client.request("GET", f"/{name}.html?sample=1")
            res = client.getresponse()
            expected = "/" if name == "index" else "/" + name
            assert (
                res.status == 307
                and res.getheader("Location") == expected + "?sample=1"
            )
            res.read()
    finally:
        client.close()
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or None)
        page = b.new_page()
        page.set_default_timeout(6000)
        blocked = []

        def allow(route):
            request = route.request
            if request.url.startswith(BASE + "/") and request.method == "GET":
                return route.continue_()
            blocked.append(request.url)
            route.abort()

        page.route("**/*", allow)
        for w in (360, 390, 1440):
            page.set_viewport_size({"width": w, "height": 900})
            for lang, entry in [("en", "index"), ("ru", "ru"), ("uz", "uz")]:
                page.goto(BASE + "/" + entry + ".html?sample=1")
                page.wait_for_selector("#photo-status", state="hidden")
                page.keyboard.press("Tab")
                assert page.locator(".skip:focus-visible").count() == 1
                assert page.locator(".skip").evaluate("""el=>{
                     let r=el.getBoundingClientRect();
                     return r.top>=0 && r.left>=0 && r.right<=innerWidth && r.bottom<=innerHeight;
                }""")
                page.keyboard.press("Enter")
                page.wait_for_url("**?sample=1#content")
                page.keyboard.press("Tab")
                assert page.locator(".lead .btn:focus-visible").count() == 1
                page.keyboard.press("Enter")
                page.wait_for_url(BASE + "/" + lang + "-museum")
                page.wait_for_selector("#photo-status", state="hidden")
                assert not page.context.cookies() and not blocked
        b.close()
    print(
        "3 query-preserving redirects, 9 keyboard-only guest paths passed", flush=True
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("host", type=Path)
    p.add_argument("wrangler", type=Path)
    p.add_argument("axe", type=Path)
    p.add_argument(
        "--loopback-shim",
        action="store_true",
        help="Only for environments denying Node interface enumeration",
    )
    p.add_argument("--with-notice", action="store_true")
    p.add_argument(
        "--quick", action="store_true", help="Transport and guest checks only"
    )
    args = p.parse_args()
    entries = prepare(args.host, args.with_notice)
    public = {
        name[7:]: data
        for name, data in entries.items()
        if name.startswith("public/") and name != "public/_headers"
    }
    print(
        "Candidate",
        json.loads(entries["receipt.json"])["candidate"]["sha256"],
        flush=True,
    )
    with TemporaryDirectory() as temp:
        root = Path(temp)
        stage(root / "verified", entries)
        work = root / "run"
        work.mkdir()
        shutil.copytree(root / "verified/public", work / "public")
        shutil.copyfile(root / "verified/assets.json", work / "assets.json")
        with emulator(args.wrangler, work, args.loopback_shim):
            reserved = transport(public, 307)
            if reserved:
                raise RuntimeError(reserved)
            guest_checks()
            if not args.quick:
                browser(public, args.axe.resolve(), None)
        verify(root / "verified", entries)
    print("Rehearsal complete. No deployment. HOLD.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    main()
