"""Run from backend with python tests/browser_interview.py after building the UI."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

from flask import send_from_directory
from werkzeug.serving import make_server

backend = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend))
os.environ["PYTHON_DOTENV_DISABLED"] = "1"
for key in ("TURN_URLS", "TURN_SHARED_SECRET"):
    os.environ.pop(key, None)
from test_interview import fixture


def main():
    dist = backend.parent / "frontend" / "dist"
    if not (dist / "index.html").exists():
        raise SystemExit("Build frontend first, with VITE_API_BASE_URL=/api")
    with TemporaryDirectory() as tmp:
        app, _, tokens = fixture("sqlite:///" + str(Path(tmp) / "test.db"))

        @app.get("/<path:path>")
        def ui(path):
            return send_from_directory(dist, path if path.startswith("assets/") else "index.html")

        server = make_server("127.0.0.1", 0, app, threaded=True)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            data = {"origin": f"http://127.0.0.1:{server.server_port}", "tokens": tokens[:2]}
            subprocess.run(["node", Path(__file__).with_suffix(".cjs")],
                           input=json.dumps(data), text=True, check=True, timeout=90)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == "__main__":
    main()
