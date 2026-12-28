"""Plants bugs in the core, one at a time, and sees who notices: a proof, a scenario, or nobody. It only reports.
Nobody noticing means a rule is missing, or the change doesn't matter."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CORE = Path("core/Shop/Core.lean")
SWAPS = [(r"= p then", "≠ p then"), (r"≤", "<"), (r"\.delivered = none", ".delivered ≠ none"), (r"\.isNone", ".isSome"), (r" \+ 1", ""), (r"\.filter \(·\.buyer = p\)", ""),
         (r"\.filter \(·\.1 ≠ p\)", ""), (r"some day", "none"), (r"\.refused \.unknown", ".refused .notForYou"), (r"o\.number = n", "o.number ≠ n"), (r"d\.address", "d.email"),
         (r"\.label d\.name", ".label d.email"), (r", some w\.next⟩", ", none⟩")]


def bugs(text):
    code = text.index("def store")
    for a, b in SWAPS:
        for m in re.finditer(a, text[code:]):
            yield text.count("\n", 0, code + m.start()) + 1, m[0], b, text[:code + m.start()] + b + text[code + m.end():]


if __name__ == "__main__":
    found, survived = {"a proof": 0, "a scenario": 0}, []
    with tempfile.TemporaryDirectory() as t:
        shutil.copytree("core", f"{t}/core", symlinks=True)
        for line, a, b, text in bugs(CORE.read_text()):
            Path(t, "core/Shop/Core.lean").write_text(text)
            if subprocess.run(["lake", "build", "Shop"], cwd=f"{t}/core", capture_output=True).returncode:
                found["a proof"] += 1
                continue
            subprocess.run(["lake", "build", "core"], cwd=f"{t}/core", capture_output=True, check=True)
            r = subprocess.run([sys.executable, "-m", "behave", "-q", "--stop", "features"], capture_output=True, env={**os.environ, "SHOP_CORE": f"{t}/core/.lake/build/bin/core"})
            if r.returncode:
                found["a scenario"] += 1
            else:
                survived.append(f"  Core.lean:{line}: `{a.strip()}` → `{b.strip() or 'nothing'}`")
    print(f"planted bugs: {sum(found.values())} of {sum(found.values()) + len(survived)} caught ({found['a proof']} by a proof, {found['a scenario']} by a scenario)")
    print("\n".join(survived))
