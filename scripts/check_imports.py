"""Dependencies run one way (shared < data < layers < features < services, apps) and a folder is imported only
through its entry (`data.sources.energy_charts`, `layers.tracing`, ...), never a module inside it. Exit 1 otherwise."""
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TIER = {"shared": 0, "data": 1, "layers": 2, "features": 3, "services": 4, "apps": 4}
DEPTH = {"shared": 2, "data": 3, "layers": 2, "features": 2, "services": 3, "apps": 2}   # parts in a unit's entry path


def unit_depth(parts):
    if parts[:2] == ["data", "registry"]:
        return 2
    return DEPTH[parts[0]]


def problems() -> list[str]:
    out = []
    for top in TIER:
        for f in sorted((ROOT / top).rglob("*.py")):
            rel = f.relative_to(ROOT)
            own = list(rel.parts[:-1])
            is_test = f.name.startswith("test_")
            for node in ast.walk(ast.parse(f.read_text())):
                mods = [node.module] if isinstance(node, ast.ImportFrom) and node.module and node.level == 0 else \
                       [a.name for a in node.names] if isinstance(node, ast.Import) else []
                for m in mods:
                    parts = m.split(".")
                    if parts[0] not in TIER:
                        continue
                    if TIER[parts[0]] > TIER[top] and not is_test:
                        out.append(f"{rel}: imports {m} (a higher tier)")
                    if parts[0] == top and top in ("features",) and parts[:2] != own[:2] and not is_test:
                        out.append(f"{rel}: feature imports another feature ({m})")
                    d = unit_depth(parts)
                    if len(parts) > d and parts[:d] != own[:d]:
                        out.append(f"{rel}: imports {m}, inside another folder; use its entry {'.'.join(parts[:d])}")
    return out


if __name__ == "__main__":
    bad = problems()
    print("\n".join(bad) if bad else "imports follow the tier order and use entry files only")
    sys.exit(1 if bad else 0)
