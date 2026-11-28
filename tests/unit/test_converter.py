"""Unit tests for file and directory conversion helpers."""

from __future__ import annotations

from pathlib import Path

import pytest

from md2html.converter import convert_directory, convert_file, convert_text, is_markdown_file


def test_is_markdown_file() -> None:
    assert is_markdown_file(Path("doc.md"))
    assert is_markdown_file(Path("doc.MARKDOWN"))
    assert not is_markdown_file(Path("doc.txt"))


def test_convert_text_title_precedence() -> None:
    assert "<title>Explicit</title>" in convert_text("# Heading", title="Explicit")
    assert "<title>Heading</title>" in convert_text("# Heading")
    assert "<title>Fallback</title>" in convert_text("Plain text", default_title="Fallback")


def test_convert_file_errors(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        convert_file(tmp_path / "missing.md")

    text_file = tmp_path / "notes.txt"
    text_file.write_text("hello", encoding="utf-8")
    with pytest.raises(ValueError, match="not a Markdown file"):
        convert_file(text_file)


def test_convert_file_handles_utf8_bom(tmp_path: Path) -> None:
    src = tmp_path / "bom.md"
    src.write_bytes(b"\xef\xbb\xbf# BOM Title\n")
    out = convert_file(src)
    content = out.read_text(encoding="utf-8")
    assert "<title>BOM Title</title>" in content
    assert "\ufeff" not in content


def test_convert_directory_errors_and_ignores_non_markdown(tmp_path: Path) -> None:
    with pytest.raises(NotADirectoryError):
        convert_directory(tmp_path / "nope")

    (tmp_path / "keep.md").write_text("# Keep", encoding="utf-8")
    (tmp_path / "skip.txt").write_text("skip", encoding="utf-8")
    written = convert_directory(tmp_path)
    assert written == [tmp_path / "keep.html"]
