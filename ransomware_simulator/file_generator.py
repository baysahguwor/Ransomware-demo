from __future__ import annotations

import random
from pathlib import Path


SAMPLE_BASE_NAMES = [
    "resume",
    "family_photo",
    "bank_statement",
    "tax_document",
    "notes",
    "vacation_plan",
    "work_report",
    "invoice",
    "insurance_claim",
    "project_outline",
    "meeting_minutes",
    "password_backup",
    "medical_record",
    "portfolio",
    "budget_2026",
]

EXTENSIONS = [".docx", ".jpg", ".pdf", ".xlsx", ".txt", ".png", ".csv"]
DEMO_SUBFOLDERS = ["Documents", "Pictures", "Finance", "Work", "Personal"]


class DemoFileGenerator:
    """Creates and resets realistic-looking victim files inside demo folder only."""

    def __init__(self, demo_dir: Path) -> None:
        self.demo_dir = demo_dir
        self.demo_dir.mkdir(parents=True, exist_ok=True)

    def _safe_path(self, target: Path) -> Path:
        base = self.demo_dir.resolve()
        resolved = target.resolve()
        if base != resolved and base not in resolved.parents:
            raise ValueError("Refusing to write outside demo directory")
        return resolved

    def purge_demo_files(self) -> None:
        paths = sorted(self.demo_dir.rglob("*"), key=lambda p: len(p.parts), reverse=True)
        for item in paths:
            safe_item = self._safe_path(item)
            if safe_item.is_file():
                safe_item.unlink(missing_ok=True)
            elif safe_item.is_dir():
                safe_item.rmdir()

    def generate_files(self, min_count: int = 30, max_count: int = 50) -> list[Path]:
        self.demo_dir.mkdir(parents=True, exist_ok=True)
        self.purge_demo_files()

        for folder in DEMO_SUBFOLDERS:
            self._safe_path(self.demo_dir / folder).mkdir(parents=True, exist_ok=True)

        count = random.randint(min_count, max_count)
        created: list[Path] = []

        for i in range(count):
            base_name = random.choice(SAMPLE_BASE_NAMES)
            ext = random.choice(EXTENSIONS)
            name = f"{base_name}_{i + 1}{ext}"
            folder = random.choice(DEMO_SUBFOLDERS)
            path = self._safe_path(self.demo_dir / folder / name)
            content = self._fake_content_for(ext, i)
            path.write_bytes(content)
            created.append(path)

        return created

    def _fake_content_for(self, ext: str, idx: int) -> bytes:
        if ext in {".jpg", ".png"}:
            return f"FAKE_IMAGE_DATA_{idx}\n".encode("utf-8") * 50
        if ext in {".xlsx", ".csv"}:
            rows = ["date,amount,category", "2026-01-15,4200,salary", "2026-01-16,120,groceries"]
            return ("\n".join(rows) + "\n").encode("utf-8")
        if ext in {".pdf", ".docx"}:
            return (
                f"CONFIDENTIAL DOCUMENT {idx}\n"
                "This is generated demo content for cybersecurity training only.\n"
            ).encode("utf-8")
        return (
            f"Personal Note #{idx}\n"
            "Remember to keep secure backups and enable endpoint protection.\n"
        ).encode("utf-8")
