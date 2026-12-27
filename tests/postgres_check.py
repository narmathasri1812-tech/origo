"""Test migrations and API behavior on a fresh loopback-only PostgreSQL cluster."""
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

import psycopg

root = Path(__file__).resolve().parents[1]
binary = Path(os.environ["PG_BIN"]).resolve()
work = root / "test-results"
work.mkdir(exist_ok=True)


def run(*args, **kwargs):
    subprocess.run(args, cwd=root / "backend", check=True, **kwargs)


def browser(env):
    env.update(FRONTEND_ORIGIN="http://localhost:5184", PROJECTPATH_URL="http://localhost:5184",
               VITE_PROXY_TARGET="http://127.0.0.1:8014", VITE_API_BASE_URL="/api/v1",
               GITHUB_TOKEN="", LLM_API_KEY="")
    services = []
    try:
        services.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app",
            "--port", "8014", "--log-level", "warning"], env=env, cwd=root / "backend"))
        services.append(subprocess.Popen(["node", "node_modules/vite/bin/vite.js", "--host",
            "localhost", "--port", "5184", "--strictPort"], cwd=root / "frontend", env={
                **os.environ, "VITE_PROXY_TARGET": env["VITE_PROXY_TARGET"], "VITE_API_BASE_URL": "/api/v1"}))
        for _ in range(50):
            if any(service.poll() is not None for service in services):
                raise RuntimeError("Test service exited. Check ports 8014 and 5184.")
            try:
                with urlopen(env["PROJECTPATH_URL"] + "/api/v1/health", timeout=1) as response:
                    if b"connected" in response.read():
                        break
            except OSError:
                time.sleep(.25)
        else:
            raise RuntimeError("Test services did not become ready.")
        run(sys.executable, root / "tests" / "browser_smoke.py", env=env)
    finally:
        for service in reversed(services):
            service.terminate()
            service.wait(timeout=10)


def check():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    password = secrets.token_hex(24)
    with tempfile.TemporaryDirectory(dir=work) as temp:
        data = Path(temp) / "data"
        password_file = Path(temp) / "password"
        password_file.write_text(password, encoding="ascii")
        run(binary / "initdb.exe", "-D", data, "-U", "postgres", "-A", "scram-sha-256",
            "--encoding=UTF8", "--locale=C", "--pwfile", password_file)
        password_file.unlink()
        control = (binary / "pg_ctl.exe", "-D", data, "-w")
        run(*control, "-o", f"-h 127.0.0.1 -p {port}", "-l", Path(temp) / "server.log", "start")
        try:
            with psycopg.connect(host="127.0.0.1", port=port, user="postgres", password=password,
                                 dbname="postgres", autocommit=True) as connection:
                connection.execute("CREATE DATABASE projectpath_test_quality")
            url = f"postgresql+psycopg://postgres:{password}@127.0.0.1:{port}/projectpath_test_quality"
            env = dict(os.environ, DATABASE_URL=url, TEST_POSTGRES_URL=url, MOCK_AI="true",
                       COOKIE_SECURE="false", FRONTEND_ORIGIN="http://localhost:5173")
            for args in (("upgrade", "head"), ("check",), ("downgrade", "base"), ("upgrade", "head")):
                run(sys.executable, "-m", "alembic", *args, env=env)
            run(sys.executable, "-m", "pytest", "-q", "--tb=short",
                "--basetemp=" + str(Path(temp) / "pytest"), env=env)
            if "--browser" in sys.argv:
                browser(env)
        finally:
            run(*control, "-m", "fast", "stop")


if __name__ == "__main__":
    check()
