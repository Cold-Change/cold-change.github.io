"""Serve the generated app locally for review and verification."""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class PreviewServer(ThreadingHTTPServer):
    request_queue_size = 128


class PreviewHandler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default=8770, type=int)
    args = parser.parse_args()
    output = Path(__file__).resolve().parent.parent / "_site" / "stat117"
    if not (output / "index.html").is_file():
        parser.error("Build the app with app/build.py first")
    with PreviewServer(("127.0.0.1", args.port), partial(PreviewHandler, directory=output)) as server:
        print(f"STAT 117 local preview at http://127.0.0.1:{args.port}/", flush=True)
        server.serve_forever()
