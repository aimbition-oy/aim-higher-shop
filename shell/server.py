"""The shop over HTTP. It turns a request into a question for the core and the core's answer into a response. It decides nothing.
Settings: SHOP_SECRET (needed), SHOP_DATA (a file), SHOP_PORT, SHOP_HOST, and SHOP_TEST_DAY=1 to let tests set the day."""
import datetime
import json
import os
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import log, who
from .core import Core
from .store import Store

STATUS = {"unknown": 404, "noAddress": 409, "notForYou": 403, "noSuchWay": 400}
WAYS = ("invoice", "card", "mobilePay")                          # the core's words for how to pay
FIRST_DAY = datetime.date(2026, 1, 1)
ROUTES = [                                                      # method, path, what to ask the core
    ("PUT", r"/me", lambda n, b: {"register": {"details": {k: text(b[k]) for k in ("name", "email", "address")}}}),
    ("GET", r"/me", lambda n, b: "myData"),
    ("PUT", r"/me/way", lambda n, b: {"choose": {"way": way(b["way"])}}),
    ("DELETE", r"/me/way", lambda n, b: "unchoose"),
    ("POST", r"/orders", lambda n, b: {"order": {"total": amount(b["total_cents"])}}),
    ("GET", r"/orders/(\d{1,12})", lambda n, b: {"see": {"order": n}}),
    ("GET", r"/warehouse/orders/(\d{1,12})/label", lambda n, b: {"label": {"order": n}}),
    ("POST", r"/warehouse/orders/(\d{1,12})/delivered", lambda n, b: {"delivered": {"order": n}}),
]


def text(x):
    if not isinstance(x, str) or not 0 < len(x) <= 300:
        raise ValueError
    return x


def amount(x):
    if type(x) is not int or not 0 < x <= 10**9:
        raise ValueError
    return x


def way(x):
    """One of the three words, or None for anything else: what was sent goes no further."""
    return x if x in WAYS else None


class Shop:
    def __init__(self, data, secret, test_day=False):
        self.store, self.core, self.secret, self.test_day, self.lock = Store(data), Core(), secret, test_day, threading.Lock()

    def ask(self, caller, day, want):
        with self.lock:
            old = self.store.load()
            new, answer, lines = self.core.step(old, caller, day, want)
            if new != {"ways": [], **old}:
                self.store.save(old, new)
            log.write(lines)
        return answer


def handler(shop):
    class Handler(BaseHTTPRequestHandler):
        timeout, server_version, sys_version = 10, "shop", ""

        def answer(self):
            try:
                status, body = self.work()
            except (ValueError, KeyError, TypeError, AttributeError):
                status, body = 400, {"error": "that request makes no sense"}
            except Exception as e:                              # noqa: BLE001  nothing about it may reach the caller or the log
                log.fault(e)
                status, body = 500, {"error": "something broke on our side"}
            out = json.dumps(body).encode()
            self.send_response(status)
            for k, v in (("Content-Type", "application/json"), ("Content-Length", str(len(out))), ("Cache-Control", "no-store"),
                         ("X-Content-Type-Options", "nosniff"), ("Content-Security-Policy", "default-src 'none'")):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(out)

        def work(self):
            if self.path == "/health":
                return 200, {"ok": True}
            size = int(self.headers.get("Content-Length") or 0)
            if not 0 <= size <= 10_000:
                return 413, {"error": "too big"}
            raw = self.rfile.read(size)
            caller = who.read(self.headers.get("Authorization"), shop.secret)
            if caller is None:
                return 401, {"error": "sign in first"}
            for method, path, want in ROUTES:
                m = re.fullmatch(path, self.path)
                if m and method == self.command:
                    day = (datetime.date.today() - FIRST_DAY).days
                    if shop.test_day and "X-Test-Day" in self.headers:
                        day = int(self.headers["X-Test-Day"])
                    a = shop.ask(caller, day, want(int(m[1]) if m.groups() else None, json.loads(raw or b"{}")))
                    if a == "done":
                        return 200, {"done": True}
                    (kind, value), = a.items()
                    if kind == "myData" and value.get("way") is None:
                        value.pop("way", None)                  # nothing chosen: the same answer as before there were ways to pay
                    return (STATUS[value["why"]], {"refused": value["why"]}) if kind == "refused" else (201 if kind == "placed" else 200, value)
            return 404, {"refused": "unknown"}

        do_GET = do_PUT = do_POST = do_DELETE = answer

        def log_message(self, *a):
            """Python's own access log would write down who asked for what. The core's lines are the log."""

    return Handler


def main():
    secret = os.environ["SHOP_SECRET"]
    if len(secret) < 32:
        raise SystemExit("SHOP_SECRET has to be at least 32 characters")
    shop = Shop(os.environ.get("SHOP_DATA", "shop.db"), secret, os.environ.get("SHOP_TEST_DAY") == "1")
    ThreadingHTTPServer((os.environ.get("SHOP_HOST", "127.0.0.1"), int(os.environ.get("SHOP_PORT", "8000"))), handler(shop)).serve_forever()


if __name__ == "__main__":
    main()
