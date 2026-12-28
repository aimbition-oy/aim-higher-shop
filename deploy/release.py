"""Puts what gets deployed into dist/: the proved core, the shell, which commit it is, and a checksum of every file."""
import hashlib
import os
import shutil
import subprocess
from pathlib import Path

dist = Path("dist")
shutil.rmtree(dist, ignore_errors=True)
(dist / "shell").mkdir(parents=True)
shutil.copy("core/.lake/build/bin/core", dist / "core")
subprocess.run(["strip", dist / "core"], check=True)
for f in sorted(Path("shell").glob("*.py")):
    shutil.copy(f, dist / "shell")
(dist / "VERSION").write_text((os.environ.get("GITHUB_SHA") or subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip() or "unknown") + "\n")
(dist / "SHA256SUMS").write_text("".join(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(dist)}\n" for f in sorted(dist.rglob("*")) if f.is_file()))
print(f"release: {sum(f.stat().st_size for f in dist.rglob('*') if f.is_file()) // 2**20} MB in dist/")
