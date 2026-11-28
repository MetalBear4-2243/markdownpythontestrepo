"""End-to-end integration tests for md2html."""

from __future__ import annotations

import shutil
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest

from md2html.converter import convert_directory, convert_file

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
VOID_ELEMENTS = frozenset({"meta", "link", "hr", "br", "img"})


class _StructureValidator(HTMLParser):
    """Verify balanced HTML tags and record every tag name seen."""

    def __init__(self) -> None:
        super().__init__()
        self.stack: list[str] = []
        self.seen: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.seen.add(tag)
        if tag not in VOID_ELEMENTS:
            self.stack.append(tag)

    def handle_endtag(self, tag: str) -> None:
        assert self.stack and self.stack[-1] == tag, f"unexpected </{tag}>; stack={self.stack}"
        self.stack.pop()


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "md2html", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


@pytest.mark.integration
def test_single_file_matches_expected_fixture(tmp_path: Path) -> None:
    source = tmp_path / "simple.md"
    shutil.copyfile(FIXTURES / "simple.md", source)

    output = convert_file(source)
    expected = (FIXTURES / "simple.expected.html").read_text(encoding="utf-8")
    assert output.read_text(encoding="utf-8") == expected


@pytest.mark.integration
def test_directory_conversion_mirrors_subfolders(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    nested = docs / "guides" / "deep"
    nested.mkdir(parents=True)
    (docs / "index.md").write_text("# Home", encoding="utf-8")
    (nested / "intro.markdown").write_text("# Intro", encoding="utf-8")
    (docs / "notes.txt").write_text("ignore me", encoding="utf-8")

    site = tmp_path / "site"
    written = convert_directory(docs, site)

    assert set(written) == {site / "index.html", site / "guides" / "deep" / "intro.html"}
    assert not (site / "notes.html").exists()
    assert "<h1>Intro</h1>" in (site / "guides" / "deep" / "intro.html").read_text(encoding="utf-8")


@pytest.mark.integration
def test_cli_subprocess_single_file_succeeds(tmp_path: Path) -> None:
    source = tmp_path / "readme.md"
    source.write_text("# Subprocess Test\n\nHello **CLI**.", encoding="utf-8")

    result = _run_cli(str(source))
    output = tmp_path / "readme.html"

    assert result.returncode == 0
    assert str(output) in result.stdout
    assert output.is_file()
    assert "<strong>CLI</strong>" in output.read_text(encoding="utf-8")


@pytest.mark.integration
def test_cli_creates_missing_output_directory(tmp_path: Path) -> None:
    source = tmp_path / "post.md"
    source.write_text("# Post", encoding="utf-8")
    target_dir = tmp_path / "nested" / "build" / "html"
    assert not target_dir.exists()

    result = _run_cli(str(source), "-o", str(target_dir))
    assert result.returncode == 0
    assert (target_dir / "post.html").is_file()


@pytest.mark.integration
def test_full_features_fixture_produces_valid_balanced_html(tmp_path: Path) -> None:
    source = tmp_path / "full_features.md"
    shutil.copyfile(FIXTURES / "full_features.md", source)
    output = convert_file(source)

    validator = _StructureValidator()
    validator.feed(output.read_text(encoding="utf-8"))
    validator.close()

    assert validator.stack == []
    expected_tags = {
        "html",
        "head",
        "body",
        "main",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "p",
        "strong",
        "em",
        "del",
        "code",
        "pre",
        "blockquote",
        "ul",
        "ol",
        "li",
        "a",
        "img",
        "hr",
        "br",
    }
    assert expected_tags.issubset(validator.seen)


@pytest.mark.integration
def test_cli_subprocess_missing_input_reports_error(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist.md"
    result = _run_cli(str(missing))

    assert result.returncode == 1
    assert "md2html: error:" in result.stderr
    assert "does_not_exist.md" in result.stderr


@pytest.mark.integration
def test_unicode_round_trip_through_cli(tmp_path: Path) -> None:
    source = tmp_path / "unicode.md"
    sample = "# Café 🚀\n\n日本語テスト — naïve résumé 🎉"
    source.write_text(sample, encoding="utf-8")

    result = _run_cli(str(source))
    assert result.returncode == 0

    rendered = (tmp_path / "unicode.html").read_text(encoding="utf-8")
    assert "<title>Café 🚀</title>" in rendered
    assert "日本語テスト — naïve résumé 🎉" in rendered
