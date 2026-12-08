"""PyInstaller entry for the macOS sidecar.

The frozen binary cannot use ``python -m mijia_desktop``. Build it with
``./scripts/build-api-binary.sh``; do not commit the output.
"""

from __future__ import annotations

import multiprocessing


def main() -> None:
    multiprocessing.freeze_support()
    from mijia_desktop.main import main as serve

    serve()


if __name__ == "__main__":
    main()
