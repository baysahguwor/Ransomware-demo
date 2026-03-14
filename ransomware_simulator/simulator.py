from __future__ import annotations

import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable

from database import EventDatabase
from encryption_simulator import FakeEncryptionEngine
from file_generator import DemoFileGenerator
from recovery_engine import RecoveryEngine

EventCallback = Callable[[str, str], None]
TextCallback = Callable[[str], None]
ProgressCallback = Callable[[int, int], None]
SummaryCallback = Callable[[dict], None]


class RansomwareSimulator:
    """Coordinates a safe and reversible ransomware behavior simulation."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir.resolve()
        self.demo_dir = (self.base_dir / "demo_victim_files").resolve()
        self.db_path = (self.base_dir / "database" / "events.db").resolve()

        self.demo_dir.mkdir(parents=True, exist_ok=True)
        self.db = EventDatabase(self.db_path)
        self.generator = DemoFileGenerator(self.demo_dir)
        self.engine = FakeEncryptionEngine(self.demo_dir)
        self.recovery = RecoveryEngine(self.demo_dir)

        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._pause_event.set()
        self._attack_thread: threading.Thread | None = None

        self.deadline: datetime | None = None

    def is_running(self) -> bool:
        return self._attack_thread is not None and self._attack_thread.is_alive()

    def _pause_wait(self) -> None:
        while not self._stop_event.is_set():
            if self._pause_event.is_set():
                return
            time.sleep(0.05)

    def pause(self) -> None:
        self._pause_event.clear()

    def resume(self) -> None:
        self._pause_event.set()

    def reset_demo(self) -> int:
        self.stop()
        self.db.clear()
        files = self.generator.generate_files()
        return len(files)

    def stop(self) -> None:
        self._stop_event.set()
        self._pause_event.set()
        if self._attack_thread and self._attack_thread.is_alive():
            self._attack_thread.join(timeout=2.0)
        self._attack_thread = None
        self._stop_event.clear()

    def generate_new_victim_files(self) -> int:
        files = self.generator.generate_files()
        self.db.log_event("VICTIM_FILES_GENERATED", f"Generated {len(files)} demo files")
        return len(files)

    def start_attack(
        self,
        on_status: TextCallback,
        on_feed: TextCallback,
        on_progress: ProgressCallback,
        on_event: EventCallback,
        on_complete: SummaryCallback,
    ) -> bool:
        if self.is_running():
            return False

        self._stop_event.clear()
        self._pause_event.set()

        def worker() -> None:
            found_files = self.engine.discover_files()
            total = len(found_files)
            encrypted = 0
            self.deadline = datetime.now() + timedelta(hours=72)

            self.db.log_event("ATTACK_STARTED", "Ransomware attack simulation started")
            on_event("ATTACK_STARTED", "Simulation started")
            on_status("Scanning victim files...")
            time.sleep(0.5)
            on_feed("Scanning network for other victims... none reachable")
            on_event("NETWORK_SCAN", "No additional victims found on simulated network")
            on_status(f"Found {total} files")

            for file_path in found_files:
                if self._stop_event.is_set():
                    on_status("Simulation stopped")
                    return

                self._pause_wait()

                on_feed(f"Encrypting file: {file_path.name}")
                self.db.log_event("FILE_DISCOVERED", f"Discovered {file_path.name}")
                on_event("FILE_DISCOVERED", f"Discovered {file_path.name}")

                on_status("Generating encryption key...")
                key = self.engine.generate_fake_key()
                on_feed(f"Generated fake AES-256 key: {key}")
                on_event("FAKE_KEY_GENERATED", f"Generated key {key}")
                time.sleep(self.engine.random_delay_ms() / 1000)

                on_status("Locking file...")
                locked = self.engine.encrypt_file(file_path)
                encrypted += 1
                self.db.log_event("FILE_ENCRYPTED", f"Encrypted {locked.name}")
                on_event("FILE_ENCRYPTED", f"Encrypted {locked.name}")
                on_progress(encrypted, total)
                on_status("Encrypting file...")
                time.sleep(self.engine.random_delay_ms() / 1000)

            self._create_ransom_note()
            self.db.log_event("RANSOM_NOTE_CREATED", "Created READ_ME_NOW.txt")
            on_event("RANSOM_NOTE_CREATED", "Ransom note dropped in victim directory")
            on_feed("Bitcoin payment monitor: waiting for transaction confirmation...")
            on_event("PAYMENT_MONITOR", "Payment status pending")

            summary = {
                "files_found": total,
                "files_encrypted": encrypted,
                "deadline": self.deadline.isoformat() if self.deadline else None,
            }
            on_complete(summary)

        self._attack_thread = threading.Thread(target=worker, daemon=True)
        self._attack_thread.start()
        return True

    def decrypt_all(
        self,
        on_status: TextCallback,
        on_feed: TextCallback,
        on_progress: ProgressCallback,
        on_event: EventCallback,
    ) -> int:
        self.db.log_event("RECOVERY_STARTED", "Recovery mode started")
        on_event("RECOVERY_STARTED", "Recovery mode started")
        on_status("Restoring files...")

        count_holder = {"count": 0}

        def on_restored(path: Path, idx: int, total: int) -> None:
            count_holder["count"] = total
            on_feed(f"Restored: {path.name}")
            on_progress(idx, total if total > 0 else 1)
            self.db.log_event("FILE_RESTORED", f"Restored {path.name}")

        total_restored = self.recovery.recover_all(on_file_restored=on_restored, pause_wait=self._pause_wait)

        self.db.log_event("RECOVERY_COMPLETED", f"Recovery complete. Restored {total_restored} files")
        on_event("RECOVERY_COMPLETED", f"Recovered {total_restored} files")
        on_status("Recovery complete")
        return total_restored

    def _create_ransom_note(self) -> None:
        note = self.demo_dir / "READ_ME_NOW.txt"
        text = (
            "Your files have been encrypted.\n\n"
            "To recover your files send 1 Bitcoin to:\n\n"
            "1ABCDXYZFakeBitcoinAddress\n\n"
            "Contact: hacker@darkmail.com\n\n"
            "Failure to pay within 72 hours will result in permanent deletion.\n"
        )
        note.write_text(text, encoding="utf-8")
