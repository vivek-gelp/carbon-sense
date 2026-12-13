import sys

from services.research.three_month_check import table

if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: python -m services.research.three_month_check out/2026-09 out/2026-10 out/2026-11")
    print(table(sys.argv[1:]))
