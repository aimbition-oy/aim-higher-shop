"""The shell keeps to architecture.toml: who imports what, who prints, who writes, who starts programs."""
import ast
import sys
import tomllib
from pathlib import Path

RULES = tomllib.loads(Path("architecture.toml").read_text())
NEVER = {"open", "exec", "eval", "compile", "__import__", "getattr", "setattr", "globals", "vars", "input", "breakpoint"}


def look(name, source):
    bad, allowed = [], set(RULES["shell"].get(name, []))
    for n in ast.walk(ast.parse(source)):
        names = []
        if isinstance(n, ast.Import):
            names = [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            names = [f"shell.{a.name}" for a in n.names] if n.level and not n.module else [f"shell.{n.module}" if n.level else n.module]
        bad += [f"shell/{name}.py:{n.lineno} may not import {x}" for x in names if x not in allowed]
        if isinstance(n, ast.Call):
            f = n.func.id if isinstance(n.func, ast.Name) else n.func.attr if isinstance(n.func, ast.Attribute) else ""
            if isinstance(n.func, ast.Name) and f in NEVER:
                bad.append(f"shell/{name}.py:{n.lineno} may not call {f}")
            if f in RULES["only"] and name not in RULES["only"][f]:
                bad.append(f"shell/{name}.py:{n.lineno} may not call {f}: only {', '.join(RULES['only'][f])} may")
    return bad


if __name__ == "__main__":
    files = {p.stem: p.read_text() for p in Path("shell").rglob("*.py") if p.name != "__init__.py"}
    bad = [x for n, s in files.items() for x in (look(n, s) if n in RULES["shell"] else [f"shell/{n}.py isn't in architecture.toml"])]
    if Path("shell/__init__.py").read_text().strip():
        bad.append("shell/__init__.py stays empty")
    print("\n".join(bad) or f"boundaries: {len(files)} files keep to architecture.toml")
    sys.exit(bool(bad))
