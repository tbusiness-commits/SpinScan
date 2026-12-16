"""Entry point: `python -m spinscan` starts the app."""

import sys


def main() -> int:
    from spinscan.app import run

    return run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
