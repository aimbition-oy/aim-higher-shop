"""The core is proved: no tricks in it, Lean accepts every proof, and they rest on Lean's own axioms alone."""
import re
import subprocess
import sys
import tomllib
from pathlib import Path

R = tomllib.loads(Path("architecture.toml").read_text())["core"]
THEOREMS = ["template", "shop", "always_sound", "never_learns", "log_never_tells"]


def bare(text):
    """Lean without comments and strings."""
    text = re.sub(r"/-.*?-/", " ", text, flags=re.S)
    return re.sub(r'"(\\.|[^"\\])*"', '""', re.sub(r"--.*", "", text))


def tricks(name, text):
    words = set(re.findall(r"#?[A-Za-z_][\w!?]*", bare(text)))
    return [f"core/{name}: `{w}` isn't allowed" for w in R["forbidden"] if w in words]


if __name__ == "__main__":
    core = Path("core")
    bad = [t for p in sorted(core.rglob("*.lean")) if ".lake" not in p.parts and str(p.relative_to(core)) not in R["free"] for t in tricks(p.relative_to(core), p.read_text())]
    if bad:
        sys.exit("\n".join(bad))
    b = subprocess.run(["lake", "build", "Shop", "core"], cwd=core, capture_output=True, text=True)
    if b.returncode:
        sys.exit("\n".join(x for x in (b.stdout + b.stderr).splitlines() if not x.startswith(("✔", "trace:", "ℹ")))[:4000])
    ask = "import Shop.Gate\n" + "".join(f"#print axioms Shop.Gate.{t}\n" for t in THEOREMS)
    a = subprocess.run(["lake", "env", "lean", "--stdin"], cwd=core, input=ask, capture_output=True, text=True)
    used = set(re.findall(r"[\w.]+", " ".join(re.findall(r"depends on axioms: \[(.*?)\]", a.stdout, re.S))))
    told = len(re.findall(r"depends on axioms|does not depend on any axioms", a.stdout))
    if a.returncode or told != len(THEOREMS) or used - set(R["axioms"]):
        sys.exit(f"the proofs rest on more than Lean's own axioms, or a theorem is missing: {sorted(used - set(R['axioms']))}\n{a.stdout}{a.stderr}")
    promises = re.findall(r"^  (\w+) : ", (core / "Shop/Contracts.lean").read_text().split("structure Promises")[1], re.M)
    print(f"proofs: the 5 of the template and {len(promises)} of the shop hold, resting on {', '.join(sorted(used))}")
