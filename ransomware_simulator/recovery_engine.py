from __future__ import annotations

import time
from pathlib import Path
from typing import Callable

from encryption_simulator import FakeEncryptionEngine


class RecoveryEngine:
    """Restores renamed files from .locked back to original names."""

    def __init__(self, demo_dir: Path) -> None:
        self.engine = FakeEncryptionEngine(demo_dir)

    def recover_all(
        self,
        on_file_restored: Callable[[Path, int, int], None] | None = None,
        pause_wait: Callable[[], None] | None = None,
    ) -> int:
        locked_files = self.engine.discover_locked_files()
        total = len(locked_files)

        for idx, file_path in enumerate(locked_files, start=1):
            if pause_wait is not None:
                pause_wait()
            restored = self.engine.decrypt_file(file_path)
            if on_file_restored is not None:
                on_file_restored(restored, idx, total)
            time.sleep(0.08)

        return total
