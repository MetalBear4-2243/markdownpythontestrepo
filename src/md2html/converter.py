"""High-level conversion API: Markdown text, files, and directories to HTML."""

from __future__ import annotations

from pathlib import Path

from md2html.parser import parse
from md2html.renderer import extract_title, render_blocks, render_document

MARKDOWN_SUFFIXES = frozenset({".md", ".markdown"})


def is_markdown_file(path: Path) -> bool:
    """Return True if ``path`` has a Markdown file extension."""
    return path.suffix.lower() in MARKDOWN_SUFFIXES


def convert_text(
    markdown: str,
    *,
    title: str | None = None,
    css: str | None = None,
    default_title: str = "Document",
) -> str:
    """Convert Markdown source text into a complete HTML document."""
    blocks = parse(markdown)
    page_title = title or extract_title(blocks) or default_title
    return render_document(render_blocks(blocks), title=page_title, css=css)


def convert_file(
    source: str | Path,
    destination: str | Path | None = None,
    *,
    title: str | None = None,
    css: str | None = None,
) -> Path:
    """Convert one Markdown file and return the path of the HTML file written."""
    source = Path(source)
    if not source.is_file():
        raise FileNotFoundError(f"input file not found: {source}")
    if not is_markdown_file(source):
        raise ValueError(f"not a Markdown file (expected .md or .markdown): {source}")

    target = Path(destination) if destination is not None else source.with_suffix(".html")
    markdown = source.read_text(encoding="utf-8-sig")
    document = convert_text(markdown, title=title, css=css, default_title=source.stem)

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(document, encoding="utf-8", newline="\n")
    return target


def convert_directory(
    source_dir: str | Path,
    output_dir: str | Path | None = None,
    *,
    css: str | None = None,
) -> list[Path]:
    """Convert every Markdown file under ``source_dir`` recursively."""
    source_dir = Path(source_dir)
    if not source_dir.is_dir():
        raise NotADirectoryError(f"input directory not found: {source_dir}")
    output_root = Path(output_dir) if output_dir is not None else source_dir

    sources = sorted(
        path for path in source_dir.rglob("*") if path.is_file() and is_markdown_file(path)
    )
    return [
        convert_file(path, output_root / path.relative_to(source_dir).with_suffix(".html"), css=css)
        for path in sources
    ]
