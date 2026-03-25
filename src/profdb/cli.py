"""Command line interface for querying the professor database."""

from __future__ import annotations

import html
import json
import subprocess
import time
from pathlib import Path
from typing import Optional

import typer
from platformdirs import user_data_dir

from .crawler import WebCrawler, WebCrawlerError
from .database import ProfessorDatabase
from .ollama_client import OllamaGenerationError, OllamaGenerator

app = typer.Typer(add_completion=False)

_DATA_DIR = Path(user_data_dir("profdb"))
DEFAULT_DB_DIR = _DATA_DIR / "professors"


def _load_db(directory: Path) -> ProfessorDatabase:
    return ProfessorDatabase(directory)


def _ensure_ollama_running() -> None:
    """Start Ollama server if it's not running."""
    try:
        import ollama

        ollama.list()
    except Exception:
        typer.secho("Ollama is not running. Starting 'ollama serve'...", fg=typer.colors.YELLOW)
        try:
            subprocess.Popen(
                ["ollama", "serve"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            time.sleep(2)
            typer.secho("Ollama server started.", fg=typer.colors.GREEN)
        except FileNotFoundError:
            typer.secho(
                "Error: 'ollama' command not found. Please install Ollama from https://ollama.com/download",
                fg=typer.colors.RED,
                err=True,
            )
            raise typer.Exit(code=1)
        except Exception as exc:
            typer.secho(
                f"Failed to start Ollama: {exc}. Please start it manually with 'ollama serve'",
                fg=typer.colors.RED,
                err=True,
            )
            raise typer.Exit(code=1)


def _safe_url(url: Optional[str]) -> Optional[str]:
    """Return the URL only if it uses a safe scheme, otherwise None."""
    if url and url.lower().startswith(("http://", "https://")):
        return url
    return None


@app.command("list")
def list_professors(
    directory: Path = typer.Option(DEFAULT_DB_DIR, help="Directory containing professor JSON files"),
) -> None:
    """List all professors in the database."""
    db = _load_db(directory)
    professors = db.load()
    typer.echo(json.dumps([prof.model_dump() for prof in professors], indent=2, ensure_ascii=False))


@app.command()
def search(
    term: str = typer.Argument(..., help="Search across name, institution, and summary."),
    tag: Optional[str] = typer.Option(None, help="Filter results to a specific tag."),
    directory: Path = typer.Option(DEFAULT_DB_DIR, help="Directory containing professor JSON files"),
) -> None:
    """Search the database using a term and optional tag filter."""
    db = _load_db(directory)
    professors = db.load()
    term_lower = term.lower()

    def matches(prof) -> bool:
        haystack = " ".join([prof.name, prof.institution, prof.research_summary]).lower()
        if term_lower not in haystack:
            return False
        if tag and tag.lower() not in (t.lower() for t in prof.tags):
            return False
        return True

    results = [prof.model_dump() for prof in professors if matches(prof)]
    typer.echo(json.dumps(results, indent=2, ensure_ascii=False))


@app.command()
def add(
    url: str = typer.Argument(..., help="URL of the professor's webpage to scrape."),
    from_text: bool = typer.Option(False, "--from-text", help="Treat the argument as a text description instead of a URL."),
    model: str = typer.Option("qwen3:8b", help="Ollama model to use for generation."),
    host: Optional[str] = typer.Option(None, help="Custom Ollama host, e.g. http://localhost:11434"),
    save: Optional[bool] = typer.Option(None, help="Save without prompting (--save) or discard (--no-save)."),
    directory: Path = typer.Option(DEFAULT_DB_DIR, help="Directory containing professor JSON files"),
    timeout: int = typer.Option(10, help="Timeout in seconds for web requests."),
) -> None:
    """Add a professor by scraping a webpage URL, or from a text description with --from-text."""
    _ensure_ollama_running()
    generator = OllamaGenerator(model=model, host=host)

    if from_text:
        try:
            professor = generator.generate_professor(url)
        except OllamaGenerationError as exc:
            typer.secho(str(exc), fg=typer.colors.RED, err=True)
            raise typer.Exit(code=1) from exc
    else:
        crawler = WebCrawler(timeout=timeout)
        typer.secho(f"Fetching content from {url}...", fg=typer.colors.BLUE)

        try:
            webpage_text = crawler.extract_text(url)
        except WebCrawlerError as exc:
            typer.secho(str(exc), fg=typer.colors.RED, err=True)
            raise typer.Exit(code=1) from exc

        typer.secho(f"Extracted {len(webpage_text)} characters. Generating professor entry...", fg=typer.colors.BLUE)

        try:
            professor = generator.generate_from_webpage(webpage_text, url=url)
        except OllamaGenerationError as exc:
            typer.secho(str(exc), fg=typer.colors.RED, err=True)
            raise typer.Exit(code=1) from exc

    # Display the result
    typer.echo()
    typer.secho(f"  Name:        {professor.name}", fg=typer.colors.BRIGHT_WHITE, bold=True)
    typer.secho(f"  Institution: {professor.institution}")
    typer.secho(f"  Tags:        {', '.join(professor.tags)}")
    if professor.homepage:
        typer.secho(f"  Homepage:    {professor.homepage}")
    if professor.email:
        typer.secho(f"  Email:       {professor.email}")
    typer.echo()
    typer.secho(f"  {professor.research_summary}", fg=typer.colors.BRIGHT_BLACK)
    typer.echo()

    # Decide whether to save
    if save is None:
        save = typer.confirm("Save to database?")

    if not save:
        typer.secho("Discarded.", fg=typer.colors.YELLOW)
        return

    db = _load_db(directory)
    existing = db.load_by_id(professor.id)
    if existing:
        typer.secho(
            f"Professor '{professor.name}' (id={professor.id}) already exists; entry not saved.",
            fg=typer.colors.YELLOW,
        )
        return

    saved_path = db.save(professor)
    typer.secho(f"Saved to {saved_path}", fg=typer.colors.GREEN)


@app.command()
def delete(
    prof_id: str = typer.Argument(..., help="ID of the professor to delete (e.g. 'eric-maskin')."),
    directory: Path = typer.Option(DEFAULT_DB_DIR, help="Directory containing professor JSON files"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt."),
) -> None:
    """Delete a professor entry by ID."""
    db = _load_db(directory)
    existing = db.load_by_id(prof_id)
    if not existing:
        typer.secho(f"No professor found with id '{prof_id}'.", fg=typer.colors.RED)
        raise typer.Exit(code=1)

    typer.secho(f"  {existing.name} — {existing.institution}")
    if not yes and not typer.confirm("Delete this entry?"):
        typer.secho("Cancelled.", fg=typer.colors.YELLOW)
        return

    db.delete(prof_id)
    typer.secho(f"Deleted '{prof_id}'.", fg=typer.colors.GREEN)


@app.command()
def export(
    directory: Path = typer.Option(DEFAULT_DB_DIR, help="Directory containing professor JSON files"),
    output: Path = typer.Option(_DATA_DIR / "professors.html", help="Output HTML file path"),
) -> None:
    """Export the database as an HTML table."""
    db = _load_db(directory)
    professors = db.load()

    if not professors:
        typer.secho("No professors found in database.", fg=typer.colors.YELLOW)
        return

    # Generate HTML
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Professor Database</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            max-width: 1200px;
            margin: 40px auto;
            padding: 0 20px;
            background-color: #f5f5f5;
        }
        h1 {
            color: #333;
            border-bottom: 3px solid #007bff;
            padding-bottom: 10px;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            background-color: white;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            margin-top: 20px;
        }
        th {
            background-color: #007bff;
            color: white;
            padding: 12px;
            text-align: left;
            font-weight: 600;
        }
        td {
            padding: 12px;
            border-bottom: 1px solid #e0e0e0;
        }
        tr:hover {
            background-color: #f8f9fa;
        }
        .tags {
            display: flex;
            gap: 6px;
            flex-wrap: wrap;
        }
        .tag {
            background-color: #e9ecef;
            color: #495057;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 0.85em;
        }
        a {
            color: #007bff;
            text-decoration: none;
        }
        a:hover {
            text-decoration: underline;
        }
        .no-link {
            color: #6c757d;
            font-style: italic;
        }
    </style>
</head>
<body>
    <h1>Professor Database</h1>
    <table>
        <thead>
            <tr>
                <th>Name</th>
                <th>Institution</th>
                <th>Tags</th>
                <th>Homepage</th>
            </tr>
        </thead>
        <tbody>
"""

    for prof in sorted(professors, key=lambda p: p.name):
        tags_html = ""
        if prof.tags:
            tags_html = '<div class="tags">' + "".join(
                f'<span class="tag">{html.escape(tag)}</span>' for tag in prof.tags[:3]
            ) + "</div>"

        safe_homepage = _safe_url(prof.homepage)
        homepage_html = (
            f'<a href="{html.escape(safe_homepage)}" target="_blank">Visit</a>'
            if safe_homepage
            else '<span class="no-link">N/A</span>'
        )

        html_content += f"""            <tr>
                <td><strong>{html.escape(prof.name)}</strong></td>
                <td>{html.escape(prof.institution)}</td>
                <td>{tags_html}</td>
                <td>{homepage_html}</td>
            </tr>
"""

    html_content += """        </tbody>
    </table>
</body>
</html>
"""

    output.write_text(html_content, encoding="utf-8")
    typer.secho(f"HTML visualization saved to {output}", fg=typer.colors.GREEN)


if __name__ == "__main__":  # pragma: no cover
    app()
