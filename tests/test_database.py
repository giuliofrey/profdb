from pathlib import Path
import json

from profdb.database import ProfessorDatabase
from profdb.models import Professor


def test_load_sample_database(tmp_path: Path) -> None:
    """Test loading professors from individual JSON files."""
    prof1 = {
        "id": "john-smith",
        "name": "John Smith",
        "institution": "Test University",
        "research_summary": "Studies testing methodologies.",
        "tags": ["testing", "software"],
        "homepage": None,
        "email": None,
    }
    prof2 = {
        "id": "jane-jones",
        "name": "Jane Jones",
        "institution": "Example College",
        "research_summary": "Researches example generation.",
        "tags": ["examples"],
        "homepage": None,
        "email": None,
    }

    (tmp_path / "john-smith.json").write_text(json.dumps(prof1, indent=2), encoding="utf-8")
    (tmp_path / "jane-jones.json").write_text(json.dumps(prof2, indent=2), encoding="utf-8")

    db = ProfessorDatabase(tmp_path)
    professors = db.load()

    assert len(professors) == 2
    assert all(prof.tags for prof in professors)
    assert any(prof.name == "John Smith" for prof in professors)


def test_save_and_load_professor(tmp_path: Path) -> None:
    """Test saving and loading a single professor."""
    db = ProfessorDatabase(tmp_path)

    professor = Professor(
        id="john-doe",
        name="John Doe",
        institution="Test Institute",
        research_summary="Studies nothing in particular.",
        tags=["test", "example"],
    )

    saved_path = db.save(professor)

    # Verify file was created with id-based name
    assert saved_path.exists()
    assert saved_path.name == "john-doe.json"

    # Load it back
    loaded = db.load_by_id("john-doe")
    assert loaded is not None
    assert loaded.name == "John Doe"
    assert loaded.institution == "Test Institute"


def test_delete_professor(tmp_path: Path) -> None:
    """Test deleting a professor file."""
    db = ProfessorDatabase(tmp_path)

    professor = Professor(
        id="to-remove",
        name="Remove Me",
        institution="Temporary",
        research_summary="To be deleted.",
        tags=[],
    )

    db.save(professor)
    assert db.load_by_id("to-remove") is not None

    result = db.delete("to-remove")
    assert result is True
    assert db.load_by_id("to-remove") is None

    # Deleting again should return False
    result = db.delete("to-remove")
    assert result is False
