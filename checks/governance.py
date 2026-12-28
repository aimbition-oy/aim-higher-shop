"""Every rule in features/ has a contract or a reason, and every law in governance/eu.toml points at something real."""
import re
import sys
import tomllib
from pathlib import Path


def listed(x):
    c = x.get("contract", [])
    return [c] if isinstance(c, str) else c


if __name__ == "__main__":
    g = tomllib.loads(Path("governance/eu.toml").read_text())
    rules = {r.strip() for f in Path("features").rglob("*.feature") for r in re.findall(r"^\s*Rule:(.*)$", f.read_text(), re.M)}
    contracts = set(re.findall(r"^  (\w+) : ", Path("core/Shop/Contracts.lean").read_text().split("structure Promises")[1], re.M))
    contracts |= set(re.findall(r"^  (\w+) : ", Path("core/Boundary.lean").read_text().split("structure Kept")[1].split("/-! ##")[0], re.M)) | {"template"}
    lines, bad = g.get("law", []) + g.get("rule", []), []
    for x in lines:
        name = x.get("article") or x["rule"]
        if "rule" in x and x["rule"] not in rules:
            bad.append(f"{name}: there is no rule \"{x['rule']}\" in features/")
        bad += [f"{name}: there is no contract `{c}`" for c in listed(x) if c not in contracts]
        if "file" in x and not Path(x["file"]).is_file():
            bad.append(f"{name}: there is no file {x['file']}")
        if not {"contract", "file", "not_proved"} & x.keys():
            bad.append(f"{name}: say which contract proves it, or `not_proved` with the reason")
    bad += [f"the rule \"{r}\" is in features/, but governance/eu.toml doesn't say what proves it" for r in sorted(rules - {x.get("rule") for x in lines})]
    used = {c for x in lines for c in listed(x)}
    own = set(re.findall(r"^  (\w+) : ", Path("core/Shop/Contracts.lean").read_text().split("structure Promises")[1], re.M))
    print("\n".join(bad) or f"governance: {len(g['law'])} articles, {len(rules)} rules, {len(contracts) - 1} contracts, all connected")
    if not bad and own - used:
        print(f"  also proved: {', '.join(sorted(own - used))}")
    sys.exit(bool(bad))
