"""Wrapper around the Ollama API for professor lookups."""

from __future__ import annotations

import json
from typing import Optional

import ollama
from pydantic import ValidationError

from .models import Professor

_NAME_RULES = """IMPORTANT name rules:
- Use only Latin/ASCII characters (transliterate if needed, e.g. "Müller" -> "Mueller", "谭宸浩" -> "Chenhao Tan")
- Do NOT include titles (Prof., Dr., PhD, etc.)
- Use only first name and last name (drop middle names)"""

PROMPT_TEMPLATE = f"""You are a helpful research assistant. Given an input description about a professor, create a structured database entry.
Return a JSON object with the following fields:
- id: short lowercase identifier, e.g. "firstname-lastname"
- name: First and last name only
- institution: Current university or organization
- research_summary: 2-4 sentence summary of their research
- tags: 3-7 keyword tags for their research areas
- homepage: URL if known, otherwise null
- email: email if known, otherwise null

{_NAME_RULES}

Return ONLY valid JSON with double quotes, no commentary."""

WEB_PROMPT_TEMPLATE = f"""You are a helpful research assistant. Given the text content extracted from a professor's webpage, create a structured database entry.

Extract the following:
- id: short lowercase identifier, e.g. "firstname-lastname"
- name: First and last name only
- institution: Current university or organization
- research_summary: 2-4 sentence summary of their research interests and focus areas
- tags: 3-7 keyword tags describing their research areas
- homepage: The URL provided by the user (if available)
- email: Their email address if mentioned in the content

{_NAME_RULES}

Return ONLY valid JSON with double quotes, no commentary."""


class OllamaGenerationError(RuntimeError):
    """Raised when the Ollama response cannot be parsed into the schema."""


class OllamaGenerator:
    """Generate structured professor entries using an Ollama model."""

    def __init__(self, model: str = "qwen3:8b", host: Optional[str] = None) -> None:
        self.model = model
        self._client = ollama.Client(host=host) if host else None

    def generate_professor(self, description: str) -> Professor:
        """Generate a Professor entry given a free-form description."""
        messages = [
            {"role": "system", "content": PROMPT_TEMPLATE},
            {"role": "user", "content": description},
        ]

        response = self._chat(messages)
        try:
            payload = json.loads(response["message"]["content"])
        except (KeyError, json.JSONDecodeError) as exc:  # pragma: no cover - defensive
            raise OllamaGenerationError("Failed to parse Ollama response as JSON") from exc

        try:
            return Professor.model_validate(payload)
        except ValidationError as exc:  # pragma: no cover - defensive
            raise OllamaGenerationError("Ollama response did not match professor schema") from exc

    def generate_from_webpage(self, webpage_text: str, url: Optional[str] = None) -> Professor:
        """Generate a Professor entry from scraped webpage content."""
        user_content = f"Professor's homepage URL: {url}\n\n{webpage_text}" if url else webpage_text

        messages = [
            {"role": "system", "content": WEB_PROMPT_TEMPLATE},
            {"role": "user", "content": user_content},
        ]

        response = self._chat(messages)
        try:
            payload = json.loads(response["message"]["content"])
        except (KeyError, json.JSONDecodeError) as exc:  # pragma: no cover - defensive
            raise OllamaGenerationError("Failed to parse Ollama response as JSON") from exc

        # Override homepage with the provided URL if available
        if url and not payload.get("homepage"):
            payload["homepage"] = url

        try:
            return Professor.model_validate(payload)
        except ValidationError as exc:  # pragma: no cover - defensive
            raise OllamaGenerationError("Ollama response did not match professor schema") from exc

    def _chat(self, messages: list[dict[str, str]]) -> dict:
        opts = {"num_ctx": 8192}
        if self._client is not None:
            return self._client.chat(model=self.model, messages=messages, format="json", options=opts)
        return ollama.chat(model=self.model, messages=messages, format="json", options=opts)
