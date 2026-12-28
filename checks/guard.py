"""Did people approve what this change does to the agreed files? GitHub runs trunk's copy of this file, so a change can't alter it for itself.
  guard.py show BASE HEAD           the agreed files that differ, by kind, and their fingerprint
  guard.py pull NUMBER              the same for a pull request, and whether the approvals are on the story's issue
  guard.py group BASE HEAD          in the merge queue: every pull request in the group has passed the guard"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tomllib
import urllib.request

KINDS = [                                                        # the first that fits counts
    ("scenarios", ("features/", ".bdd/maps/")),
    ("contracts", ("core/Shop/Words.lean", "core/Shop/Contracts.lean", "governance/eu.toml", "governance/RECORDS.md")),
    ("rules", (".github/", "checks/", "deploy/", "governance/", "Makefile", "architecture.toml", "requirements.txt", "AGENTS.md", ".bdd/config.yaml", ".claude/", "CLAUDE.md", ".gitattributes",
               "core/Boundary.lean", "core/Main.lean", "core/Shop/Gate.lean", "core/lakefile.toml", "core/lean-toolchain", "core/lake-manifest.json", "tests/running.py", "tests/conftest.py", "tests/__init__.py")),
]


def git(*a):
    return subprocess.run(["git", *a], check=True, capture_output=True, text=True).stdout


def kind(status, path):
    for k, starts in KINDS:
        if any(path == s or (s.endswith("/") and path.startswith(s)) for s in starts):
            return k
    return "rules" if path.startswith("tests/") and status != "A" else None     # a build may add tests, but not change or remove one


def agreed(base, head):
    """({kind: [paths]}, fingerprint of exactly these files as they are in `head`)"""
    found, h = {}, hashlib.sha256()
    for line in sorted(git("diff", "--name-status", "--no-renames", f"{base}...{head}").splitlines(), key=lambda x: x.split("\t")[1]):
        status, path = line.split("\t")
        k = kind(status, path)
        if k:
            found.setdefault(k, []).append(path)
            blob = git("rev-parse", f"{head}:{path}").strip() if status != "D" else "gone"
            mode = git("ls-tree", head, "--", path)[:6]
            h.update(f"{path}\0{mode}\0{blob}\n".encode())
    return found, h.hexdigest()[:12]


def missing(found, fingerprint, comments, rules, author=None):
    """What still has to be approved, and by whom. An empty list means go."""
    who, asked = {}, []
    for c in comments:
        m = re.fullmatch(r"/approve(?:\s+(scenarios|contracts|rules))?\s+([0-9a-f]{12})", c["body"].strip())
        login = c["user"]["login"]
        if not m or m[2] != fingerprint or c["user"]["type"] != "User" or c.get("performed_via_github_app") or c["created_at"] != c["updated_at"] or login == author:
            continue
        for k, role in rules["needs"].items():
            if role in rules["people"].get(login, []) and m[1] in (None, k):
                who.setdefault(k, set()).add(login)
    for k in found:
        if not who.get(k):
            asked.append(f"{k}: {rules['needs'][k]} ({', '.join(p for p, r in rules['people'].items() if rules['needs'][k] in r)})")
    if not asked and rules["approval"]["two_people"] and {"scenarios", "contracts"} <= found.keys() and len(who["scenarios"] | who["contracts"]) < 2:
        asked.append("scenarios and contracts: two different people")
    return asked


def api(path):
    r = urllib.request.Request(f"{os.environ.get('GITHUB_API_URL', 'https://api.github.com')}/repos/{os.environ['GITHUB_REPOSITORY']}/{path}",
                               headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(r, timeout=30) as x:
        return json.load(x)


def comments(issue):
    out, page = [], 1
    while True:
        more = api(f"issues/{issue}/comments?per_page=100&page={page}")
        out += more
        if len(more) < 100:
            return out
        page += 1


def pull(number):
    p = api(f"pulls/{number}")
    base, head = p["base"]["sha"], p["head"]["sha"]
    git("fetch", "-q", "origin", f"+refs/pull/{number}/head:refs/remotes/pull/{number}", f"+refs/heads/{p['base']['ref']}:refs/remotes/origin/{p['base']['ref']}")
    found, fingerprint = agreed(f"origin/{p['base']['ref']}", head)
    if not found:
        return print("no agreed file changes, so nothing to approve")
    for k, paths in found.items():
        print(f"{k}: {', '.join(paths)}")
    story = re.fullmatch(r"story/(\d+)", p["head"]["ref"])
    if not story or p["head"]["repo"]["full_name"] != p["base"]["repo"]["full_name"]:
        sys.exit("agreed files change only through a story: a branch story/ISSUE in this repository")
    rules = tomllib.loads(git("show", f"origin/{p['base']['ref']}:governance/people.toml"))
    asked = missing(found, fingerprint, comments(story[1]), rules)
    if asked:
        sys.exit(f"not approved yet. On issue #{story[1]}, somebody has to write  /approve {fingerprint}\n  " + "\n  ".join(asked))
    print(f"{fingerprint} is approved on issue #{story[1]}")


def group(base, head):
    """Nothing gets into the queue without passing `pull`. Here only: is that so for everything in this group?"""
    numbers = {n for c in git("rev-list", f"{base}..{head}").split() for n in [p["number"] for p in api(f"commits/{c}/pulls")]}
    n = re.search(r"/pr-(\d+)-", os.environ.get("GITHUB_REF", ""))
    numbers |= {int(n[1])} if n else set()
    if not numbers:
        sys.exit("a group without a pull request")
    for n in sorted(numbers):
        pull(n)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["show"]:
        f, fp = agreed(a[1], a[2])
        print(json.dumps({"files": f, "fingerprint": fp}))
    elif a[:1] == ["pull"]:
        pull(int(a[1]))
    elif a[:1] == ["group"]:
        group(a[1], a[2])
    else:
        sys.exit(__doc__)
