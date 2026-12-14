"""Disposable NGINX review on loopback only. No CA or key enters the user profile."""

import argparse
import os
import shutil
import socket
import ssl
import subprocess
import time
from contextlib import contextmanager
from http.client import HTTPSConnection
from pathlib import Path
from tempfile import TemporaryDirectory

from .package import ROOT, inventory, pack, verify_tar

HOST = "127.0.0.1"
POLICY = ROOT / "docs/v5/static.conf"
MIME = {
    ".html": "text/html",
    ".js": "application/javascript",
    ".css": "text/css",
    ".txt": "text/plain",
    ".json": "application/json",
    ".svg": "image/svg+xml",
}
HEADERS = {
    "strict-transport-security": "max-age=31536000",
    "x-frame-options": "DENY",
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "permissions-policy": "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
    "cross-origin-resource-policy": "same-origin",
    "cache-control": "no-store",
    "x-robots-tag": "noindex, nofollow",
}
CSP = {
    "default-src 'none'",
    "script-src 'self'",
    "style-src 'self'",
    "img-src 'self'",
    "font-src data:",
    "connect-src 'none'",
    "object-src 'none'",
    "base-uri 'none'",
    "form-action 'none'",
    "frame-src 'none'",
    "frame-ancestors 'none'",
    "worker-src 'none'",
}


def routes():
    return "".join(f"location = /{name} {{ }}\n" for name in sorted(inventory()))


def certificates(tmp):
    def run(*cmd):
        subprocess.run(
            cmd,
            cwd=tmp,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=20,
        )

    run(
        "openssl",
        "req",
        "-x509",
        "-newkey",
        "ec",
        "-pkeyopt",
        "ec_paramgen_curve:prime256v1",
        "-nodes",
        "-days",
        "1",
        "-subj",
        "/CN=Temporary SEL test CA",
        "-addext",
        "basicConstraints=critical,CA:TRUE",
        "-keyout",
        "ca.key",
        "-out",
        "ca.crt",
    )
    run(
        "openssl",
        "req",
        "-new",
        "-newkey",
        "ec",
        "-pkeyopt",
        "ec_paramgen_curve:prime256v1",
        "-nodes",
        "-subj",
        "/CN=localhost",
        "-keyout",
        "test.key",
        "-out",
        "test.csr",
    )
    (tmp / "extensions").write_text(
        "subjectAltName=IP:127.0.0.1\nbasicConstraints=critical,CA:FALSE\nextendedKeyUsage=serverAuth\n"
    )
    run(
        "openssl",
        "x509",
        "-req",
        "-in",
        "test.csr",
        "-CA",
        "ca.crt",
        "-CAkey",
        "ca.key",
        "-CAcreateserial",
        "-days",
        "1",
        "-extfile",
        "extensions",
        "-out",
        "test.crt",
    )


def browser_check(tmp, port):
    from playwright.sync_api import sync_playwright

    from checks.preview_v4 import visit

    # Import only into a one-run NSS database under the temporary browser HOME.
    home = tmp / "browser"
    nss = home / ".pki/nssdb"
    nss.mkdir(parents=True)
    db = "sql:" + str(nss)
    subprocess.run(["certutil", "-N", "-d", db, "--empty-password"], check=True)
    subprocess.run(
        [
            "certutil",
            "-A",
            "-d",
            db,
            "-n",
            "sel-loopback",
            "-t",
            "C,,",
            "-i",
            str(tmp / "ca.crt"),
        ],
        check=True,
    )
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM") or None,
            env={
                **os.environ,
                "HOME": str(home),
                "XDG_CONFIG_HOME": str(home / ".config"),
                "XDG_CACHE_HOME": str(home / ".cache"),
            },
        )
        print("Chromium", browser.version, flush=True)
        visit(browser, "https", f"https://{HOST}:{port}/", [390, 1440])
        browser.close()


@contextmanager
def nginx(tmp):
    with socket.socket() as s:
        s.bind((HOST, 0))
        port = s.getsockname()[1]
    binary = os.getenv("NGINX_BIN", "nginx")
    (tmp / "inventory.conf").write_text(routes(), encoding="ascii")
    shutil.copyfile(POLICY, tmp / "static.conf")
    (tmp / "nginx.conf").write_text(
        f"""worker_processes 1;
error_log stderr error;
pid review.pid;
events {{ worker_connections 128; }}
http {{
    client_body_temp_path body;
    proxy_temp_path proxy;
    fastcgi_temp_path fcgi;
    uwsgi_temp_path uwsgi;
    scgi_temp_path scgi;
    server {{
        listen {HOST}:{port} ssl;
        server_name {HOST};
        ssl_certificate test.crt;
        ssl_certificate_key test.key;
        root public;
        include static.conf;
    }}
}}
""",
        encoding="ascii",
    )
    cmd = [binary, "-p", str(tmp) + "/", "-c", "nginx.conf", "-e", "stderr"]
    subprocess.run([*cmd, "-t"], check=True)
    process = subprocess.Popen([*cmd, "-g", "daemon off;"])
    try:
        context = ssl.create_default_context(cafile=str(tmp / "ca.crt"))
        for _ in range(60):
            if process.poll() is not None:
                raise RuntimeError("NGINX startup failed")
            try:
                connection = HTTPSConnection(HOST, port, context=context, timeout=4)
                connection.connect()
                print("Certificate verified", connection.sock.version(), flush=True)
                connection.close()
                break
            except ConnectionRefusedError:
                time.sleep(0.05)
        else:
            raise RuntimeError("NGINX did not start")
        yield port, context
    finally:
        process.terminate()
        process.wait(timeout=8)


def check_response(response):
    for name, value in HEADERS.items():
        assert response.getheader(name) == value, (name, response.getheader(name))
    directives = response.getheader("Content-Security-Policy", "").split(";")
    assert {d.strip() for d in directives} == CSP and len(directives) == len(CSP)
    for name in (
        "Set-Cookie",
        "Access-Control-Allow-Origin",
        "Report-To",
        "NEL",
        "Location",
    ):
        assert response.getheader(name) is None, name


def transport(port, context, files):
    client = HTTPSConnection(HOST, port, context=context, timeout=5)
    try:
        for name, data in {**files, "": files["index.html"]}.items():
            for method in ("GET", "HEAD"):
                client.request(method, "/" + name)
                response = client.getresponse()
                assert response.status == 200, (method, name, response.status)
                assert (
                    response.headers.get_content_type()
                    == MIME[Path(name or "index.html").suffix]
                ), name
                assert int(response.getheader("Content-Length")) == len(data)
                assert response.read() == (data if method == "GET" else b""), name
                check_response(response)
        excluded = (
            "/login/",
            "/register/",
            "/upload/",
            "/workspace/",
            "/account/",
            "/admin/",
            "/reproduce/km-r0-c11/",
            "/evidence/",
            "/collection/",
            "/notices-backup.txt",
            "/visit/en/",
            "/static.conf",
            "/nginx.conf",
            "/inventory.conf",
        )
        for path in excluded:
            client.request("GET", path)
            response = client.getresponse()
            assert response.status == 404, path
            response.read()
            check_response(response)
        for method in ("POST", "PUT", "DELETE", "OPTIONS"):
            client.request(method, "/ru-museum.html")
            response = client.getresponse()
            assert response.status == 405, method
            response.read()
            check_response(response)
        print(
            "HTTPS: 53 GET + 53 HEAD, 14 exclusions, 4 method refusals, headers OK",
            flush=True,
        )
    finally:
        client.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path)
    parser.add_argument("tar", type=Path)
    parser.add_argument("--browser", action="store_true")
    args = parser.parse_args()
    files = verify_tar(args.tar, pack(args.zip))
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        for name, data in files.items():
            target = tmp / "public" / name
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_bytes(data)
        certificates(tmp)
        with nginx(tmp) as (port, context):
            transport(port, context, files)
            if args.browser:
                browser_check(tmp, port)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    main()
