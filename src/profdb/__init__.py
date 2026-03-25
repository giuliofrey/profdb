"""Professor database package."""

from .database import ProfessorDatabase
from .models import Professor
from .ollama_client import OllamaGenerationError, OllamaGenerator
from .crawler import WebCrawler, WebCrawlerError

__all__ = [
    "Professor",
    "ProfessorDatabase",
    "OllamaGenerator",
    "OllamaGenerationError",
    "WebCrawler",
    "WebCrawlerError",
]