# profdb

CLI tool to build and maintain a local database of professors. Scrape a professor's webpage or describe them in plain text, and an LLM (via [Ollama](https://ollama.com/)) extracts structured data. Entries are stored as individual JSON files and can be exported to HTML.

## Install

Requires [Ollama](https://ollama.com/download) running locally with a model pulled (default: `qwen3:8b`).

```bash
# install with uv (recommended)
uv tool install git+https://github.com/giuliofrey/profdb.git

# or for local development
uv tool install -e /path/to/profdb
```

## Usage

### Add a professor from their webpage

```bash
profdb add "https://scholar.harvard.edu/maskin/home"
```

The tool fetches the page, extracts structured info via Ollama, shows a preview, and asks whether to save.

Use `--save` to skip the prompt, or `--no-save` for a dry run:

```bash
profdb add "https://example.edu/prof" --save
```

### Add from a text description

```bash
profdb add --from-text "Eric Maskin, Harvard. Works on mechanism design and game theory."
```

### List all entries

```bash
profdb list
```

### Search

```bash
profdb search "auction" --tag "game theory"
```

### Export to HTML

```bash
profdb export
```

Generates an HTML table with name, institution, tags, and homepage links.

### Options

All commands accept `--directory` to point at a different database folder. The `add` command also supports:

| Flag | Description |
|---|---|
| `--model` | Ollama model (default: `qwen3:8b`) |
| `--host` | Custom Ollama host URL |
| `--timeout` | Web request timeout in seconds |

## Data storage

Entries are stored as JSON files in your OS data directory:

| OS | Path |
|---|---|
| macOS | `~/Library/Application Support/profdb/professors/` |
| Linux | `~/.local/share/profdb/professors/` |
| Windows | `%LOCALAPPDATA%\profdb\professors\` |

## Examples

The `examples/` directory contains sample data (Nobel laureates in mechanism design) and an exported HTML table.

[View the example HTML table](https://htmlpreview.github.io/?https://github.com/giuliofrey/profdb/blob/main/examples/professors.html)

## Development

```bash
git clone https://github.com/giuliofrey/profdb.git
cd profdb
uv tool install -e .
pytest
```
