# Usage Guide

[Back to Home](index.md)

## Command-Line Interface

Convert a single Markdown file (creates `notes.html` alongside `notes.md`):

```bash
md2html notes.md
```

Convert an entire directory recursively into `site/`:

```bash
md2html docs/ -o site/
```

Customize page title and add an external stylesheet:

```bash
python -m md2html notes.md --title "My Notes" --css styles.css
```

## Python API

```python
from md2html import convert_text, convert_file, convert_directory

html = convert_text("# Hello\n\nSome **bold** text.")
convert_file("notes.md", "notes.html")
convert_directory("docs", "site")
```

## Docker

Run the published GHCR container against a local folder:

```bash
docker run --rm -v "${PWD}:/data" ghcr.io/metalbear4-2243/md2html:latest /data/notes.md
```
