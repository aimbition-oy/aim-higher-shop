"""The proved core as a running program. Every decision comes from it; the shell only carries things in and out."""
import json
import os
import subprocess
import threading
from pathlib import Path

PROGRAM = os.environ.get("SHOP_CORE") or str(Path(__file__).resolve().parent.parent / "core/.lake/build/bin/core")


class Core:
    def __init__(self, program=PROGRAM):
        self.program, self.lock, self.p = program, threading.Lock(), None

    def step(self, world, caller, day, want):
        """(new world, answer, log lines)"""
        with self.lock:
            if self.p is None or self.p.poll() is not None:
                self.p = subprocess.Popen([self.program], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1, env={})
            self.p.stdin.write(json.dumps({"world": world, "caller": caller, "ask": {"day": day, "want": want}}) + "\n")
            r = json.loads(self.p.stdout.readline())
        if "error" in r:
            raise ValueError("not a request the core knows")
        return r["world"], r["answer"], r["log"]

    def close(self):
        if self.p:
            self.p.stdin.close()
            self.p.wait(5)
