"""Prueba independiente en Chrome con un perfil temporal, sin API ni credenciales."""
import os
import subprocess
import tempfile
from pathlib import Path
from threading import Thread

from flask import Flask, send_file
from werkzeug.serving import make_server

HERE = Path(__file__).resolve().parent
app = Flask(__name__, static_folder=str(HERE.parent / "frontend"), static_url_path="")


@app.get("/")
def index():
    return ('<!doctype html><meta charset="utf-8"><main></main>'
            '<article><details><summary>Fuente</summary></details></article>'
            '<output></output><script type="module" src="/check.js"></script>'), {
                "Content-Security-Policy": "default-src 'self'; object-src 'none'"
            }


@app.get("/check.js")
def check():
    return send_file(HERE / "markdown_browser.js", mimetype="text/javascript")


if __name__ == "__main__":
    chrome = os.getenv("CHROME_BIN", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    with make_server("127.0.0.1", 0, app) as server, tempfile.TemporaryDirectory(
            ignore_cleanup_errors=True) as profile:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            result = subprocess.run(
                [chrome, "--headless=new", "--no-first-run", "--disable-background-networking",
                 "--disable-sync", f"--user-data-dir={profile}", "--dump-dom",
                 f"http://127.0.0.1:{server.server_port}/"],
                capture_output=True, timeout=45, encoding="utf-8", errors="replace", check=True,
            )
            print(result.stdout.split("<output>")[-1].split("</output>")[0][:400])
            if 'data-result="ok"' not in result.stdout:
                raise RuntimeError("Falló la prueba de Markdown en Chrome")
        finally:
            server.shutdown()
