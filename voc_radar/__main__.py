"""Allow running via `python3 -m voc_radar`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
