"""Start the complete Group 8 application; no package installation is needed."""
import sys


if __name__ == "__main__":
    if sys.version_info < (3, 10):
        raise SystemExit("RefillDesk needs Python 3.10 or newer.")
    from refilldesk.__main__ import main

    main(sys.argv[1:] or ["web"])
