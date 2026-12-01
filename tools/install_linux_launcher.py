"""Add The Isle Companion to the Linux app launcher (search bar / app menu).

``run.sh`` runs this on every start. It is a no-op when the entry is already
current; see ``core/linux_launcher.py``. Never blocks starting the app.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Runs in run.sh's own short-lived process, so an offscreen Qt platform is safe.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from core.linux_launcher import ensure_launcher


def write_icons(paths: dict[int, Path]) -> None:
    from PySide6.QtGui import QGuiApplication

    from ui.app_icon import render_app_icon

    app = QGuiApplication.instance() or QGuiApplication([])
    for size, path in paths.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if not render_app_icon(size).save(str(path), "PNG"):
            raise OSError(f"could not write {path}")
    del app


def main() -> int:
    try:
        result = ensure_launcher(PROJECT_ROOT, write_icons=write_icons)
    except OSError as exc:
        print(f"Could not add the app launcher entry: {exc}", file=sys.stderr)
        return 0
    if result in {"created", "updated"}:
        print('The Isle Companion is in your app launcher (search for "Isle").')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
