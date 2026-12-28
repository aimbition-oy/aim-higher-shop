"""The test environment. It deploys dist/ the way a server would run it, over data that the version on trunk left behind, and runs every scenario against it.
OLD_RELEASE is the dist/ of trunk. Without it, the shop starts empty."""
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def deploy(release, data, log, port, secret):
    subprocess.run(["sha256sum", "--quiet", "-c", "SHA256SUMS"], cwd=release, check=True)
    p = subprocess.Popen([sys.executable, "-m", "shell.server"], cwd=release, stdout=log.open("a"), stderr=subprocess.STDOUT, env={
        "PATH": os.environ["PATH"], "SHOP_SECRET": secret, "SHOP_DATA": str(data), "SHOP_PORT": str(port), "SHOP_CORE": str(Path(release).resolve() / "core"), "SHOP_TEST_DAY": "1", "PYTHONDONTWRITEBYTECODE": "1"})
    for _ in range(100):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1).close()
            return p
        except OSError:
            time.sleep(.1)
    p.kill()
    sys.exit(f"it doesn't start: {log.read_text()[-800:]}")


def main():
    old, new = os.environ.get("OLD_RELEASE"), ROOT / "dist"
    with tempfile.TemporaryDirectory() as t, socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port, secret, data, log = s.getsockname()[1], secrets.token_hex(32), Path(t, "shop.db"), Path(t, "log")
        s.close()
        env = {**os.environ, "SHOP_URL": f"http://127.0.0.1:{port}", "SHOP_LOG": str(log), "SHOP_SECRET": secret}
        os.environ.update(env)
        sys.path.insert(0, str(ROOT))
        from tests.running import DETAILS, Running
        log.touch()
        if old:
            p, shop = deploy(old, data, log, port, secret), Running()
            shop.call("Anna", "PUT", "/me", DETAILS["Anna"])
            n = shop.call("Anna", "POST", "/orders", {"total_cents": 8490})[1]["order"]
            before = shop.call("Anna", "GET", "/me")
            p.terminate(), p.wait(5)
        p = deploy(new, data, log, port, secret)
        try:
            if old:
                after = Running().call("Anna", "GET", "/me")
                if after != before:
                    sys.exit(f"Anna's order {n} isn't the same after the upgrade")
                print(f"upgrade: {Path(old, 'VERSION').read_text()[:12]} to {(new / 'VERSION').read_text()[:12]}, and Anna's data is still there")
            r = subprocess.run([sys.executable, "-m", "behave", "-q", "--no-capture", "--no-snippets", "-f", "progress", "features"], cwd=ROOT, env=env)
        finally:
            p.terminate(), p.wait(5)
    print("test environment: " + ("every scenario passed on the deployed release" if r.returncode == 0 else "a scenario failed on the deployed release"))
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
