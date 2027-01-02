import os
import sys
from pathlib import Path


def main() -> int:
    if "--samotest" in sys.argv:
        if izpis := os.environ.get("PREVAJALNIK_IZPIS"):       # program z oknom v sistemu Windows nima izpisa
            sys.stdout = sys.stderr = open(izpis, "w", encoding="utf-8", buffering=1)
        from prevajalnik.samotest import samotest
        return samotest()
    from prevajalnik.gui import zazeni
    return zazeni([Path(a) for a in sys.argv[1:] if not a.startswith("-")])


if __name__ == "__main__":
    sys.exit(main())
