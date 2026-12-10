import json
import os
import signal
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

NOTES = ["alpha", "beta", "gamma"]
GREETING = os.environ.get("GREETING", "notes service")

# A counter only goes up: how many requests were served.
REQUESTS = Counter("http_requests_total", "Requests served, by method, route and status code.",
                   ["method", "route", "code"])
# A histogram sorts each duration into buckets, so a percentile can be computed later,
# even across many Pods. An average would hide one slow request in a hundred.
DURATION = Histogram("http_request_duration_seconds", "Time to answer a request, in seconds.",
                     ["method", "route"])
# The route label must come from a small, fixed set: every different label value is a new
# time series forever. Anything else (/favicon.ico, /notes/42, a scanner's /wp-admin)
# becomes "unmatched".
ROUTES = {"/healthz", "/", "/notes", "/metrics"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        start = time.perf_counter()
        if self.path == "/healthz":
            code, body, ctype = 200, b"ok", "text/plain"
        elif self.path == "/":
            code, body, ctype = 200, GREETING.encode(), "text/plain"
        elif self.path == "/notes":
            code, body, ctype = 200, str(len(NOTES)).encode(), "text/plain"
        elif self.path == "/metrics":
            code, body, ctype = 200, generate_latest(), CONTENT_TYPE_LATEST
        else:
            code, body, ctype = 404, b"not found", "text/plain"
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        seconds = time.perf_counter() - start
        route = self.path if self.path in ROUTES else "unmatched"
        REQUESTS.labels("GET", route, str(code)).inc()
        DURATION.labels("GET", route).observe(seconds)
        print(json.dumps({"level": "info", "msg": "request", "method": "GET", "route": route,
                          "status": code, "duration_s": round(seconds, 4)}), flush=True)

    def log_message(self, *a):
        pass


def make_server(port):
    return HTTPServer(("0.0.0.0", port), Handler)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda signum, frame: sys.exit(0))
    make_server(int(os.environ.get("PORT", "8080"))).serve_forever()
