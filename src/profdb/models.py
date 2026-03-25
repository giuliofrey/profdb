"""Data models for the professor database."""

import re
import unicodedata
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


def _to_latin(text: str) -> str:
    """Transliterate Unicode to closest Latin equivalent (e.g. umlauts, accents)."""
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


_TITLES_RE = re.compile(
    r"\b(Prof\.?|Professor|Dr\.?|PhD|Ph\.D\.?|Mr\.?|Mrs\.?|Ms\.?|Sir|Dame)\b",
    re.IGNORECASE,
)


def _strip_titles(name: str) -> str:
    """Remove academic/honorific titles from a name."""
    return _TITLES_RE.sub("", name).strip()


def _strip_middle_names(name: str) -> str:
    """Keep only first and last name."""
    parts = name.split()
    if len(parts) <= 2:
        return name
    return f"{parts[0]} {parts[-1]}"


def _clean_name(name: str) -> str:
    name = _to_latin(name)
    name = _strip_titles(name)
    name = _strip_middle_names(name)
    # Collapse extra whitespace
    return " ".join(name.split())


class Professor(BaseModel):
    """Represents a professor entry in the database."""

    id: str = Field(..., description="Unique identifier, e.g. slug or email username")
    name: str = Field(..., description="Full name of the professor (first last, no titles)")
    institution: str = Field(..., description="Current institution affiliation")
    research_summary: str = Field(..., description="Short natural-language summary of research")
    tags: List[str] = Field(default_factory=list, description="Topical tags for quick filtering")
    homepage: Optional[str] = Field(default=None, description="Optional homepage URL")
    email: Optional[str] = Field(default=None, description="Optional contact email address")

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        return _clean_name(v)

    @field_validator("id")
    @classmethod
    def latin_id(cls, v: str) -> str:
        return _to_latin(v)

    @field_validator("institution", "research_summary")
    @classmethod
    def latin_text(cls, v: str) -> str:
        return _to_latin(v)

    @field_validator("tags")
    @classmethod
    def latin_tags(cls, v: List[str]) -> List[str]:
        return [_to_latin(t) for t in v]
