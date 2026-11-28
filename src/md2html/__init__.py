"""md2html: convert Markdown files into standalone HTML pages."""

from __future__ import annotations

__version__ = "1.0.0"

from md2html.converter import convert_directory, convert_file, convert_text  # noqa: E402

__all__ = ["__version__", "convert_directory", "convert_file", "convert_text"]
