"""Rehearse the built SPA, Ubuntu Nginx template and real API on private ports.

Uses a disposable *_test PostgreSQL 17 target supplied in POSTGRES_* values.
No system configuration, trust store, owner asset or production volume is changed.
"""

import json
import os
import shutil
import socket
import ssl
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

root = Path(__file__).resolve().parents[2]
if not os.environ.get("POSTGRES_DB", "").endswith("_test"):
    raise SystemExit("Release rehearsal requires a disposable *_test database.")
version = subprocess.check_output(
    [
        str(root / "backend/.venv/bin/python"),
        "-c",
        "from app.core.db import get_engine; "
        "c=get_engine().connect(); "
        "print(c.exec_driver_sql('SHOW server_version_num').scalar_one()); c.close()",
    ],
    cwd=root / "backend",
    text=True,
)
if int(version.strip()) // 10000 != 17:
    raise SystemExit("Release rehearsal requires PostgreSQL 17.")
nginx = os.environ.get("MORIX_NGINX_BIN") or shutil.which("nginx")
if not nginx:
    raise SystemExit("Nginx is unavailable. Set MORIX_NGINX_BIN to an installed build.")
mime = Path(nginx).resolve().parent.parent / "conf/mime.types"
if not mime.exists():
    mime = Path("/etc/nginx/mime.types")
for port in (18000, 18088, 18488):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", port))
with tempfile.TemporaryDirectory(prefix="morix-web-release-") as name:
    work = Path(name)
    (work / "logs").mkdir()
    cert = work / "cert.pem"
    key = work / "key.pem"
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-keyout",
            str(key),
            "-out",
            str(cert),
            "-days",
            "1",
            "-subj",
            "/CN=localhost",
            "-addext",
            "subjectAltName=DNS:localhost,IP:127.0.0.1",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    template = (root / "deploy/ubuntu/nginx.frontend.conf").read_text()
    template = template.replace("listen 80;", "listen 127.0.0.1:18088;").replace(
        "listen 443 ssl;", "listen 127.0.0.1:18488 ssl;"
    )
    template = template.replace("erp.example.com", "localhost")
    template = template.replace("/etc/letsencrypt/live/localhost/fullchain.pem", str(cert)).replace(
        "/etc/letsencrypt/live/localhost/privkey.pem", str(key)
    )
    template = template.replace("/var/www/morix-erp/current", str(root / "frontend/dist")).replace(
        "127.0.0.1:8000", "127.0.0.1:18000"
    )
    conf = work / "nginx.conf"
    conf.write_text(
        f"pid {work}/nginx.pid;\nerror_log {work}/nginx.log;\n"
        f"events {{worker_connections 128;}}\nhttp {{ include {mime}; access_log off; "
        f"client_body_temp_path {work}/client; proxy_temp_path {work}/proxy;\n" + template + "\n}"
    )
    subprocess.run([nginx, "-p", name, "-c", str(conf), "-t"], check=True)
    processes = []
    try:
        with (work / "backend.log").open("w") as log:
            processes.append(
                subprocess.Popen(
                    [
                        str(root / "backend/.venv/bin/python"),
                        "-m",
                        "uvicorn",
                        "app.main:app",
                        "--host",
                        "127.0.0.1",
                        "--port",
                        "18000",
                        "--no-access-log",
                    ],
                    cwd=root / "backend",
                    stdout=log,
                    stderr=log,
                )
            )
            processes.append(
                subprocess.Popen([nginx, "-p", name, "-c", str(conf), "-g", "daemon off;"])
            )
            context = ssl.create_default_context(cafile=str(cert))
            base = "https://localhost:18488"

            def fetch(path):
                return urllib.request.urlopen(base + path, context=context, timeout=5)

            for _attempt in range(100):
                try:
                    with fetch("/health/db") as response:
                        assert response.status == 200
                    break
                except (OSError, urllib.error.HTTPError):
                    if any(p.poll() is not None for p in processes):
                        raise RuntimeError("A rehearsal process exited.") from None
                    time.sleep(0.1)
            else:
                raise RuntimeError("Rehearsal readiness timed out.")
            for path in ("/", "/modules/repairs/deep-link"):
                with fetch(path) as response:
                    assert b'<html lang="fa" dir="rtl">' in response.read()
                    assert "script-src 'self'" in response.headers["Content-Security-Policy"]
            for path in ("/assets/missing.js", "/brand/missing.ttf"):
                try:
                    fetch(path)
                except urllib.error.HTTPError as error:
                    assert error.code == 404
                else:
                    raise AssertionError("Missing static asset returned success.")
            with fetch("/brand/font") as response:
                assert response.read() == (root / "frontend/dist/brand/font").read_bytes()
            with fetch("/openapi.json") as response:
                assert json.load(response) == json.loads(
                    (root / "docs/openapi.v1.json").read_text()
                )
            try:
                fetch("/api/v1/customers")
            except urllib.error.HTTPError as error:
                assert error.code == 401 and error.headers["X-Request-ID"]
            else:
                raise AssertionError("Protected API accepted an unauthenticated request.")
            print(
                "TLS verification, SPA fallback, missing-asset 404, font bytes, "
                "API 401 and OpenAPI parity passed.",
                flush=True,
            )
            environment = {**os.environ, "MORIX_WEB_URL": base, "MORIX_E2E_SELF_SIGNED": "1"}
            subprocess.run(
                [
                    "npm",
                    "run",
                    "--prefix",
                    "frontend",
                    "test:e2e",
                    "--",
                    "smoke.spec.ts",
                    "--reporter=list",
                    "--output=/tmp/morix-release-playwright-results",
                ],
                cwd=root,
                env=environment,
                check=True,
            )
    finally:
        for process in reversed(processes):
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
