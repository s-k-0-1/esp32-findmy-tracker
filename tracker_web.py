"""Local web page with a live map of your tags.
Run:  .venv\\Scripts\\python tracker_web.py      then open http://localhost:8780
Listens on this PC only (127.0.0.1), because it can decrypt your tags' locations.
Every refresh saves new reports to history.db, and the map is drawn from that history.
"""
import base64, configparser, csv, hmac, io, json, os, secrets, sys
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
import history
from findmy_client import get_locations, list_tags

HOST, PORT = "127.0.0.1", int(os.environ.get("TRACKER_PORT", "8780"))
PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web", "index.html")
LOGIN_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web-login.ini")


def load_login():
    """Page username/password from web-login.ini; created with a random password on first run."""
    cfg = configparser.ConfigParser(interpolation=None)
    if not os.path.exists(LOGIN_FILE):
        alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789"
        cfg["login"] = {"user": "me", "password": "".join(secrets.choice(alphabet) for _ in range(16))}
        with open(LOGIN_FILE, "w") as f:
            cfg.write(f)
        print(f"Created {LOGIN_FILE} with a new page password")
    cfg.read(LOGIN_FILE)
    return cfg.get("login", "user"), cfg.get("login", "password")


USER, PASSWORD = load_login()
EXPECTED_AUTH = "Basic " + base64.b64encode(f"{USER}:{PASSWORD}".encode()).decode()


def parse_days(q):
    """'all' -> None, otherwise 1..3650 days."""
    raw = q.get("days", ["1"])[0]
    if raw == "all":
        return None
    return max(1, min(3650, int(raw)))


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not hmac.compare_digest(self.headers.get("Authorization", ""), EXPECTED_AUTH):
            return self._send(401, "Login required", "text/plain; charset=utf-8",
                              {"WWW-Authenticate": 'Basic realm="My Tags", charset="UTF-8"'})
        url = urlparse(self.path)
        q = parse_qs(url.query)
        try:
            if url.path in ("/", "/index.html"):
                with open(PAGE, "rb") as f:
                    return self._send(200, f.read(), "text/html; charset=utf-8")
            if url.path == "/api/tags":
                return self._send(200, json.dumps(list_tags()))
            if url.path == "/api/locations":
                tag = q.get("tag", ["s3pro"])[0]
                if tag not in list_tags():
                    raise ValueError(f"unknown tag '{tag}'")
                days = parse_days(q)
                warning, new = None, 0
                try:  # Apple keeps ~7 days; always pull those and store anything new
                    new = history.save(tag, get_locations(tag, 7))
                except Exception as e:
                    warning = f"Could not reach the Find My server, showing saved history only ({e})"
                body = {"tag": tag, "days": days, "new": new, "warning": warning,
                        "points": history.load(tag, days)}
                return self._send(200, json.dumps(body))
            if url.path == "/api/export.csv":
                tag = q.get("tag", ["s3pro"])[0]
                if tag not in list_tags():
                    raise ValueError(f"unknown tag '{tag}'")
                days = parse_days(q)
                buf = io.StringIO()
                w = csv.writer(buf)
                w.writerow(["time_local", "unix_time", "latitude", "longitude", "accuracy_m"])
                for p in reversed(history.load(tag, days)):
                    w.writerow([datetime.fromtimestamp(p["time"]).strftime("%Y-%m-%d %H:%M:%S"),
                                p["time"], p["lat"], p["lon"], p["accuracy"]])
                name = f"{tag}-history-{datetime.now():%Y%m%d}.csv"
                return self._send(200, buf.getvalue(), "text/csv; charset=utf-8",
                                  {"Content-Disposition": f'attachment; filename="{name}"'})
            self._send(404, json.dumps({"error": "not found"}))
        except ValueError as e:
            self._send(400, json.dumps({"error": str(e)}))

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.log_date_time_string(), fmt % args))


if __name__ == "__main__":
    print(f"Tracker page: http://localhost:{PORT}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
