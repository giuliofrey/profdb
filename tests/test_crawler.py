"""Tests for web crawling functionality."""

from unittest.mock import Mock, patch

import pytest

from profdb.crawler import WebCrawler, WebCrawlerError


def test_extract_text_success():
    """Test successful text extraction from HTML."""
    html_content = """
    <html>
        <head><title>Professor Page</title></head>
        <body>
            <h1>Dr. Jane Smith</h1>
            <p>Research interests include machine learning and AI.</p>
            <script>console.log('test');</script>
        </body>
    </html>
    """

    crawler = WebCrawler()

    with patch.object(crawler.session, "get") as mock_get:
        mock_response = Mock()
        mock_response.content = html_content.encode("utf-8")
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        text = crawler.extract_text("https://example.com/prof")

        assert "Dr. Jane Smith" in text
        assert "machine learning" in text
        assert "console.log" not in text  # Script should be removed


def test_extract_text_with_max_length():
    """Test text truncation."""
    html_content = "<html><body><p>" + ("A" * 10000) + "</p></body></html>"

    crawler = WebCrawler()

    with patch.object(crawler.session, "get") as mock_get:
        mock_response = Mock()
        mock_response.content = html_content.encode("utf-8")
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        text = crawler.extract_text("https://example.com/prof", max_length=100)

        assert len(text) <= 130  # max_length + truncation message
        assert "truncated" in text


def test_extract_text_request_error():
    """Test handling of network errors."""
    import requests

    crawler = WebCrawler()

    with patch.object(crawler.session, "get", side_effect=requests.RequestException("Network error")):
        with pytest.raises(WebCrawlerError, match="Failed to fetch URL"):
            crawler.extract_text("https://example.com/prof")


def test_extract_text_rejects_non_http_scheme():
    """Test that non-http(s) schemes are rejected."""
    crawler = WebCrawler()

    with pytest.raises(WebCrawlerError, match="Unsupported URL scheme"):
        crawler.extract_text("file:///etc/passwd")

    with pytest.raises(WebCrawlerError, match="Unsupported URL scheme"):
        crawler.extract_text("ftp://example.com/data")
