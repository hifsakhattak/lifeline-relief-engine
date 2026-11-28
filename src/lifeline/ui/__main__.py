"""Local web server for the LIFELINE interface.

    python -m lifeline.ui [--port 8765] [--data DIR] [--no-browser]

Endpoints (all GET, all JSON except the page and the plots):
    /                       the interface (static/index.html)
    /api/info               dataset version, seed and preset cases
    /api/case?id=65-48      summary of one case
    /api/module?id=&m=A..F[&target=0..2][&wave=none|0..3|all]
    /api/campaign?id=       seven-day campaign, primary and baseline
    /api/experiments        fitted slopes from results/fits.csv and the plot list
    /plots/<name>.png       a plot from results/plots
"""
import argparse
import json
import os
import sys
import threading
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from ..data import MasterData, default_data_dir
from . import api

LOCK = threading.Lock()                # the dataset reader is shared by all requests
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
PLOTS = os.path.join(api.RESULTS, "plots")


def make_handler(data):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):          # keep the terminal quiet
            pass

        def _send(self, code, body, ctype):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code, obj):
            self._send(code, json.dumps(obj).encode("utf-8"), "application/json; charset=utf-8")

        def do_GET(self):
            url = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            try:
                if url.path in ("/", "/index.html"):
                    with open(os.path.join(STATIC, "index.html"), "rb") as fh:
                        return self._send(200, fh.read(), "text/html; charset=utf-8")
                if url.path.startswith("/plots/"):
                    name = os.path.basename(url.path)
                    path = os.path.join(PLOTS, name)
                    if not name.endswith(".png") or not os.path.isfile(path):
                        return self._json(404, {"error": f"No plot named {name}."})
                    with open(path, "rb") as fh:
                        return self._send(200, fh.read(), "image/png")
                routes = {
                    "/api/info": lambda: api.info(data),
                    "/api/case": lambda: api.case_summary(data, q.get("id")),
                    "/api/module": lambda: api.module(data, q.get("id"), q.get("m"), q.get("target", 0),
                                                      q.get("wave")),
                    "/api/campaign": lambda: api.run_campaign(data, q.get("id")),
                    "/api/experiments": api.experiments,
                }
                if url.path not in routes:
                    return self._json(404, {"error": f"Unknown address {url.path}."})
                with LOCK:
                    result = routes[url.path]()
                return self._json(200, result)
            except api.ApiError as exc:
                return self._json(400, {"error": str(exc)})
            except (ValueError, TypeError) as exc:
                return self._json(400, {"error": f"Bad request: {exc}"})
            except Exception as exc:                      # report, never crash the server
                traceback.print_exc()
                return self._json(500, {"error": f"Internal error: {exc.__class__.__name__}: {exc}"})
    return Handler


def serve(data_dir=None, port=8765, open_browser=True):
    data = MasterData(data_dir or default_data_dir())
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(data))
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    print(f"LIFELINE interface running at {url}  (press Ctrl+C to stop)")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    return srv


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lifeline.ui")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--data", default=None, help="folder with the master dataset CSV files")
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args(argv)
    try:
        srv = serve(a.data, a.port, not a.no_browser)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"Error: cannot use port {a.port} ({exc}); try --port 8766", file=sys.stderr)
        return 2
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
