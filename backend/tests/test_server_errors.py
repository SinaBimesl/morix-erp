"""Exercise production uvicorn logging, not just TestClient's exception path."""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx


def test_real_server_keeps_exception_secrets_out_of_both_logs(tmp_path: Path) -> None:
    secret = "private-server-error-secret"
    (tmp_path / "security_error_app.py").write_text(
        "from app.main import create_app\n"
        "app = create_app()\n"
        "@app.get('/failure')\n"
        "def failure():\n"
        f"    raise RuntimeError({secret!r})\n"
    )
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join((str(Path(__file__).resolve().parents[1]), str(tmp_path)))
    log_path = tmp_path / "uvicorn.log"
    with socket.socket() as listener, log_path.open("w") as log_file:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        port = listener.getsockname()[1]
        process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "security_error_app:app",
                "--fd",
                str(listener.fileno()),
                "--no-access-log",
                "--log-level",
                "error",
                "--timeout-graceful-shutdown",
                "2",
            ],
            pass_fds=(listener.fileno(),),
            env=env,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            text=True,
        )
        try:
            with httpx.Client(
                base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=0.5
            ) as client:
                deadline = time.monotonic() + 20
                while True:
                    try:
                        if client.get("/health").status_code == 200:
                            break
                    except httpx.TransportError:
                        pass
                    assert process.poll() is None, "uvicorn exited during startup"
                    assert time.monotonic() < deadline, "uvicorn startup timed out"
                response = client.get(
                    "/failure", headers={"X-Request-ID": "server-security"}, timeout=5
                )
                assert response.status_code == 500
                assert response.text == "Internal Server Error"
                assert response.headers["x-request-id"] == "server-security"
        finally:
            process.terminate()
            try:
                process.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate(timeout=5)
    output = log_path.read_text()
    assert secret not in output
    assert "RuntimeError" in output
    assert '"request_id": "server-security"' in output
