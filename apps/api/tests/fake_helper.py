"""Loopback MJPEG helper used by tests. Not a Xiaomi client."""

from __future__ import annotations

import argparse
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

JPEG = bytes.fromhex("ffd8ffe000104a46494600010100000100010000ffd9")
PART = b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + JPEG + b"\r\n"


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        body = PART
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            while True:
                self.wfile.write(body)
                self.wfile.flush()
                time.sleep(0.05)
        except Exception:
            return

    def log_message(self, fmt, *args):
        return


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--did")
    parser.add_argument("--quality", default="low")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--auth", default="")
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    for _ in range(50):
        try:
            with socket.create_connection(("127.0.0.1", args.port), timeout=0.2):
                break
        except OSError:
            time.sleep(0.02)
    print(f"STREAM http://127.0.0.1:{args.port}/stream.mjpeg", flush=True)
    print(f"AUDIO http://127.0.0.1:{args.port}/audio.mp3", flush=True)
    threading.Event().wait()


if __name__ == "__main__":
    main()
