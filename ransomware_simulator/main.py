from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from ui.dashboard import DashboardWindow


def main() -> int:
    app = QApplication(sys.argv)
    base_dir = Path(__file__).resolve().parent
    window = DashboardWindow(base_dir)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
