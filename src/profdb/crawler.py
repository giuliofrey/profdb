"""Web scraping utilities for extracting professor information from URLs."""

from __future__ import annotations

from typing import Optional

import requests
from bs4 import BeautifulSoup


class WebCrawlerError(RuntimeError):
    """Raised when web crawling fails."""


class WebCrawler:
    """Extract text content from professor websites."""

    def __init__(self, timeout: int = 10) -> None:
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (compatible; ProfDatabase/1.0; +https://github.com/giuliofrey/profdb)"
        })

    def extract_text(self, url: str, max_length: Optional[int] = 5000) -> str:
        """
        Fetch and extract readable text from a URL.

        Args:
            url: The URL to fetch (must be http or https)
            max_length: Maximum number of characters to return (to avoid token limits)

        Returns:
            Extracted text content suitable for LLM processing

        Raises:
            WebCrawlerError: If the URL cannot be fetched or parsed
        """
        parsed_scheme = url.split("://", 1)[0].lower() if "://" in url else ""
        if parsed_scheme not in ("http", "https"):
            raise WebCrawlerError(f"Unsupported URL scheme: {parsed_scheme!r}. Only http and https are allowed.")

        try:
            response = self.session.get(url, timeout=self.timeout, allow_redirects=True)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise WebCrawlerError(f"Failed to fetch URL {url}: {exc}") from exc

        try:
            soup = BeautifulSoup(response.content, "html.parser")

            # Remove script and style elements
            for script in soup(["script", "style", "nav", "header", "footer"]):
                script.decompose()

            # Extract text
            text = soup.get_text(separator="\n", strip=True)

            # Clean up whitespace
            lines = (line.strip() for line in text.splitlines())
            text = "\n".join(line for line in lines if line)

            # Truncate if needed
            if max_length and len(text) > max_length:
                text = text[:max_length] + "\n[... content truncated ...]"

            return text

        except Exception as exc:
            raise WebCrawlerError(f"Failed to parse HTML from {url}: {exc}") from exc
