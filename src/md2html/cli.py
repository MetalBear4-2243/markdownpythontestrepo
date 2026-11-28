"""Command-line interface for md2html."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from md2html import __version__
from md2html.converter import convert_directory, convert_file

EXIT_OK = 0
EXIT_FAILURE = 1

_HTML_SUFFIXES = frozenset({".html", ".htm"})


def build_parser() -> argparse.ArgumentParser:
    """Build and return the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="md2html",
        description="Convert Markdown files into standalone HTML pages.",
    )
    parser.add_argument("input", help="a Markdown file, or a directory of Markdown files")
    parser.add_argument(
        "-o",
        "--output",
        help="output .html file (single-file mode) or output directory",
    )
    parser.add_argument(
        "-t",
        "--title",
        help="page title (single-file mode only; default: first heading, else file name)",
    )
    parser.add_argument("--css", metavar="URL", help="stylesheet URL to link from every page")
    parser.add_argument(
        "-q", "--quiet", action="store_true", help="do not print the generated file paths"
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _single_destination(source: Path, output: str | None) -> Path | None:
    """Determine destination file path for a single Markdown input."""
    if output is None:
        return None
    target = Path(output)
    if target.suffix.lower() in _HTML_SUFFIXES:
        return target
    return target / source.with_suffix(".html").name


def _error(message: str) -> None:
    print(f"md2html: error: {message}", file=sys.stderr)


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    source = Path(args.input)

    try:
        if source.is_dir():
            if args.title is not None:
                parser.error("--title can only be used with a single input file")
            outputs = convert_directory(source, args.output, css=args.css)
            if not outputs:
                _error(f"no Markdown files found in {source}")
                return EXIT_FAILURE
        else:
            destination = _single_destination(source, args.output)
            outputs = [convert_file(source, destination, title=args.title, css=args.css)]
    except (FileNotFoundError, NotADirectoryError, ValueError) as exc:
        _error(str(exc))
        return EXIT_FAILURE
    except OSError as exc:
        _error(f"could not write output: {exc}")
        return EXIT_FAILURE

    if not args.quiet:
        for path in outputs:
            print(path)
    return EXIT_OK
