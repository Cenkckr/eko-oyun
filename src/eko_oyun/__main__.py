"""python -m eko_oyun giriş noktası."""

import sys

from eko_oyun.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
