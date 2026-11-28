"""Unit tests for the CLI module."""

from __future__ import annotations

from pathlib import Path

import pytest

from md2html import __version__
from md2html.cli import EXIT_FAILURE, EXIT_OK, main


def test_cli_single_file_default_and_quiet(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src = tmp_path / "note.md"
    src.write_text("# Note", encoding="utf-8")

    code = main([str(src)])
    assert code == EXIT_OK
    expected = tmp_path / "note.html"
    assert expected.is_file()
    assert str(expected) in capsys.readouterr().out

    code_quiet = main([str(src), "--quiet"])
    assert code_quiet == EXIT_OK
    assert capsys.readouterr().out == ""


def test_cli_single_file_output_options(tmp_path: Path) -> None:
    src = tmp_path / "page.md"
    src.write_text("Body", encoding="utf-8")

    explicit = tmp_path / "custom.html"
    assert main([str(src), "-o", str(explicit), "-t", "Custom", "--css", "a.css"]) == EXIT_OK
    html = explicit.read_text(encoding="utf-8")
    assert "<title>Custom</title>" in html
    assert '<link rel="stylesheet" href="a.css">' in html

    out_dir = tmp_path / "out_dir"
    assert main([str(src), "-o", str(out_dir)]) == EXIT_OK
    assert (out_dir / "page.html").is_file()


def test_cli_directory_mode_and_errors(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    assert main([str(empty_dir)]) == EXIT_FAILURE
    assert "no Markdown files found" in capsys.readouterr().err

    (empty_dir / "a.md").write_text("# A", encoding="utf-8")
    with pytest.raises(SystemExit) as exc_info:
        main([str(empty_dir), "--title", "NotAllowed"])
    assert exc_info.value.code == 2

    out_dir = tmp_path / "site"
    assert main([str(empty_dir), "-o", str(out_dir)]) == EXIT_OK
    assert (out_dir / "a.html").is_file()


def test_cli_missing_invalid_and_os_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main([str(tmp_path / "missing.md")]) == EXIT_FAILURE
    assert "input file not found" in capsys.readouterr().err

    txt = tmp_path / "plain.txt"
    txt.write_text("hi", encoding="utf-8")
    assert main([str(txt)]) == EXIT_FAILURE
    assert "not a Markdown file" in capsys.readouterr().err

    md = tmp_path / "ok.md"
    md.write_text("# Ok", encoding="utf-8")

    def boom(*args: object, **kwargs: object) -> Path:
        raise OSError("disk full")

    monkeypatch.setattr("md2html.cli.convert_file", boom)
    assert main([str(md)]) == EXIT_FAILURE
    assert "could not write output: disk full" in capsys.readouterr().err


@pytest.mark.parametrize("flag", ["--help", "--version"])
def test_cli_help_and_version(flag: str, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main([flag])
    assert exc_info.value.code == 0
    out = capsys.readouterr().out
    if flag == "--version":
        assert __version__ in out
    else:
        assert "Convert Markdown files" in out
