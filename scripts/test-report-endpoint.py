#!/usr/bin/env python3
"""Exercise the actual PHP endpoint against a temporary private store."""
import argparse
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    php = shutil.which("php")
    if not php:
        parser.exit(2, "PHP CLI není dostupné. Vyžadováno PHP 8.2+.\n")
    root = args.root.resolve()
    subprocess.run([php, "-l", str(root / "api/reports.php")], check=True)
    with tempfile.TemporaryDirectory(prefix="nsesss-report-test-") as private:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        env = dict(os.environ, NSESSS_REPORT_DIR=private)
        server = subprocess.Popen([php, "-S", f"127.0.0.1:{port}", "-t", str(root)],
                                  env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        url = f"http://127.0.0.1:{port}/api/reports.php"

        def request(data=None, headers=None):
            req = Request(url, data=data, headers=headers or {})
            try:
                with urlopen(req, timeout=3) as response:
                    return response.status, response.read()
            except HTTPError as exc:
                return exc.code, exc.read()

        try:
            for _ in range(60):
                if server.poll() is not None:
                    raise RuntimeError("PHP server se nespustil.")
                try:
                    status, _ = request()
                    break
                except (URLError, OSError):
                    time.sleep(.1)
            else:
                raise RuntimeError("PHP server neodpovídá.")
            assert status == 405, status
            headers = {"Content-Type": "application/json", "X-NSESSS-Report": "1"}
            assert request(b"{}", headers)[0] == 422
            assert request(b"{}", {**headers, "Origin": "https://example.invalid"})[0] == 403
            payload = {"type": "suggestion", "edition": "", "affected": "",
                       "title": "Test", "description": "Lokální test", "email": ""}
            status, body = request(json.dumps(payload).encode(), headers)
            assert status == 201, (status, body)
            report_id = json.loads(body)["id"]
            stored = json.loads((Path(private) / (report_id + ".json")).read_text())
            assert stored["title"] == payload["title"] and stored["status"] == "new"
            assert request(json.dumps({**payload, "title": "x" * 151}).encode(), headers)[0] == 422
            print("OK: PHP, validace, ochrana původu a soukromé uložení hlášení.")
        finally:
            server.terminate()
            server.wait(timeout=5)


if __name__ == "__main__":
    main()
