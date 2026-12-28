"""Starts a real shop on a free port, with its own data, and talks to it. SHOP_URL and SHOP_LOG point at one that runs already."""
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from shell import who  # noqa: E402

PEOPLE = {"Anna": 1, "Ben": 2}
DETAILS = {"Anna": {"name": "Anna Virtanen", "email": "anna@example.com", "address": "Kotikatu 1, Oulu"},
           "Ben": {"name": "Ben Berg", "email": "ben@example.com", "address": "Storgatan 2, Vasa"}}


class Running:
    def __init__(self, data=None, root=ROOT):
        self.secret, self.p = os.environ.get("SHOP_SECRET") or secrets.token_hex(32), None
        self.url, self.log_file = os.environ.get("SHOP_URL"), Path(os.environ.get("SHOP_LOG", "/nonexistent"))
        if not self.url:
            self.dir = tempfile.TemporaryDirectory()
            self.data, self.log_file = Path(data or f"{self.dir.name}/shop.db"), Path(self.dir.name, "log")
            with socket.socket() as s:
                s.bind(("127.0.0.1", 0))
                port = s.getsockname()[1]
            self.url = f"http://127.0.0.1:{port}"
            self.p = subprocess.Popen([sys.executable, "-m", "shell.server"], cwd=root, stdout=self.log_file.open("w"), stderr=subprocess.STDOUT, env={
                "PATH": os.environ["PATH"], "SHOP_SECRET": self.secret, "SHOP_DATA": str(self.data), "SHOP_PORT": str(port), "SHOP_TEST_DAY": "1",
                **({"SHOP_CORE": os.environ["SHOP_CORE"]} if "SHOP_CORE" in os.environ else {})})
        for _ in range(100):
            try:
                urllib.request.urlopen(self.url + "/health", timeout=1).close()
                return
            except OSError:
                time.sleep(.05)
        raise RuntimeError(f"the shop doesn't start: {self.log()[-500:]}")

    def call(self, caller, method, path, body=None, day=10, token=None):
        """(status, answer). The caller is a name, a customer number, or warehouse."""
        t = token or who.sign(who.WAREHOUSE if caller == "warehouse" else who.customer(PEOPLE.get(caller, caller)), self.secret)
        r = urllib.request.Request(self.url + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                   headers={"Authorization": f"Bearer {t}", "X-Test-Day": str(day)})
        try:
            with urllib.request.urlopen(r, timeout=10) as x:
                return x.status, json.load(x)
        except urllib.error.HTTPError as e:
            return e.code, json.load(e)

    def log(self):
        return self.log_file.read_text() if self.log_file.exists() else ""

    def stop_only(self):
        self.p.terminate()
        self.p.wait(5)

    def stop(self):
        if self.p:
            self.stop_only()
            self.dir.cleanup()
