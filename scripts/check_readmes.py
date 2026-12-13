"""Every unit folder has a README with the eight headings. Exit 1 otherwise."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADINGS = ["Purpose", "Inputs", "Outputs", "How to run and test", "Depends on", "How it fails", "Data freshness", "Owner and status"]
PARENTS = ["data/sources", "layers", "features", "apps", "shared", "services/jobs", "services/research"]
EXTRA = ["data/registry", "api"]
SKIP = {"samples", "data", "__pycache__"}      # sample and built-data folders carry a short note, not the eight headings


def units() -> list[Path]:
    found = [p for parent in PARENTS if (ROOT / parent).exists() for p in sorted((ROOT / parent).iterdir())
             if p.is_dir() and not p.name.startswith(("_", ".")) and p.name not in SKIP]
    return found + [ROOT / e for e in EXTRA]


def problems() -> list[str]:
    out = []
    for u in units():
        readme = u / "README.md"
        if not readme.exists():
            out.append(f"{u.relative_to(ROOT)}: no README.md")
            continue
        have = {line[3:].strip() for line in readme.read_text().splitlines() if line.startswith("## ")}
        out += [f"{u.relative_to(ROOT)}: README lacks '## {h}'" for h in HEADINGS if h not in have]
    return out


if __name__ == "__main__":
    bad = problems()
    print("\n".join(bad) if bad else f"{len(units())} folder READMEs complete")
    sys.exit(1 if bad else 0)
