from __future__ import annotations

import random
import secrets
from pathlib import Path

LOCKED_EXTENSION = ".locked"


class FakeEncryptionEngine:
    """Simulates ransomware encryption by renaming files only."""

    def __init__(self, demo_dir: Path) -> None:
        self.demo_dir = demo_dir.resolve()

    def _is_inside_demo(self, path: Path) -> bool:
        resolved = path.resolve()
        return self.demo_dir == resolved or self.demo_dir in resolved.parents

    def discover_files(self) -> list[Path]:
        files: list[Path] = []
        for item in self.demo_dir.rglob("*"):
            if item.is_file() and item.name != "READ_ME_NOW.txt" and not item.name.endswith(LOCKED_EXTENSION):
                if self._is_inside_demo(item):
                    files.append(item)
        return sorted(files, key=lambda p: str(p.relative_to(self.demo_dir)).lower())

    def discover_locked_files(self) -> list[Path]:
        files: list[Path] = []
        for item in self.demo_dir.rglob("*"):
            if item.is_file() and item.name.endswith(LOCKED_EXTENSION):
                if self._is_inside_demo(item):
                    files.append(item)
        return sorted(files, key=lambda p: str(p.relative_to(self.demo_dir)).lower())

    def generate_fake_key(self) -> str:
        # Visually realistic key value for demo display.
        return secrets.token_hex(16).upper()

    def encrypt_file(self, file_path: Path) -> Path:
        if not self._is_inside_demo(file_path):
            raise ValueError("Refusing to modify file outside demo directory")
        if file_path.name.endswith(LOCKED_EXTENSION):
            return file_path

        new_path = file_path.with_name(file_path.name + LOCKED_EXTENSION)
        return file_path.rename(new_path)

    def decrypt_file(self, locked_path: Path) -> Path:
        if not self._is_inside_demo(locked_path):
            raise ValueError("Refusing to modify file outside demo directory")
        if not locked_path.name.endswith(LOCKED_EXTENSION):
            return locked_path

        restored_name = locked_path.name[: -len(LOCKED_EXTENSION)]
        restored_path = locked_path.with_name(restored_name)
        return locked_path.rename(restored_path)

    def random_delay_ms(self) -> int:
        return random.randint(100, 300)
