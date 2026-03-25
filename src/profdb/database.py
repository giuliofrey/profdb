"""Utilities for reading and writing the professor JSON database."""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import List, Optional

from .models import Professor

logger = logging.getLogger(__name__)


class ProfessorDatabase:
    """Directory-based database where each professor is stored in a separate JSON file."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)

    def load(self) -> List[Professor]:
        """Load all professor entries from disk by scanning JSON files."""
        professors = []
        for file_path in sorted(self.directory.glob("*.json")):
            try:
                data = json.loads(file_path.read_text(encoding="utf-8"))
                professors.append(Professor.model_validate(data))
            except (json.JSONDecodeError, ValueError) as exc:
                logger.warning("Skipping malformed file %s: %s", file_path.name, exc)
                continue
        return professors

    def save(self, professor: Professor) -> Path:
        """Persist a single professor entry to disk as {id}.json. Returns the file path."""
        filename = self._safe_filename(professor.id)
        file_path = self.directory / filename
        file_path.write_text(
            json.dumps(professor.model_dump(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        return file_path

    def load_by_id(self, prof_id: str) -> Optional[Professor]:
        """Load a specific professor by id."""
        filename = self._safe_filename(prof_id)
        file_path = self.directory / filename
        if not file_path.exists():
            return None
        data = json.loads(file_path.read_text(encoding="utf-8"))
        return Professor.model_validate(data)

    def delete(self, prof_id: str) -> bool:
        """Delete a professor file by id. Returns True if deleted, False if not found."""
        filename = self._safe_filename(prof_id)
        file_path = self.directory / filename
        if file_path.exists():
            file_path.unlink()
            return True
        return False

    @staticmethod
    def _safe_filename(value: str) -> str:
        """Create a safe filename from a string."""
        safe = re.sub(r"[^\w\-]", "_", value.lower())
        return f"{safe}.json"
