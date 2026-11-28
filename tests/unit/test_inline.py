"""Unit tests for inline Markdown formatting."""

from __future__ import annotations

import pytest

from md2html.inline import render_inline, rewrite_markdown_link, safe_url, strip_tags


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("**bold**", "<strong>bold</strong>"),
        ("__bold__", "<strong>bold</strong>"),
        ("*italic*", "<em>italic</em>"),
        ("_italic_", "<em>italic</em>"),
        ("***both***", "<strong><em>both</em></strong>"),
        ("~~gone~~", "<del>gone</del>"),
        ("foo_bar_baz", "foo_bar_baz"),
        ("`a *b* c`", "<code>a *b* c</code>"),
        ("`` `tick` ``", "<code>`tick`</code>"),
        ("`a < b & c`", "<code>a &lt; b &amp; c</code>"),
        (r"\*literal\*", "*literal*"),
        ("5 < 10 & 10 > 5", "5 &lt; 10 &amp; 10 &gt; 5"),
        ("line1  \nline2", "line1<br>\nline2"),
        ("line1\\\nline2", "line1<br>\nline2"),
        ("unmatched *star", "unmatched *star"),
        ("stray ** markers", "stray ** markers"),
    ],
)
def test_render_inline_formatting(source: str, expected: str) -> None:
    assert render_inline(source) == expected


def test_render_inline_links_and_images() -> None:
    assert (
        render_inline("[Home](https://example.com)")
        == '<a href="https://example.com">Home</a>'
    )
    assert render_inline("[Guide](guide.md#top)") == '<a href="guide.html#top">Guide</a>'
    assert (
        render_inline("![Alt `code`](pic.png)")
        == '<img src="pic.png" alt="Alt code">'
    )
    assert (
        render_inline("![Alt *text*](pic.png)")
        == '<img src="pic.png" alt="Alt *text*">'
    )


def test_render_inline_replaces_nul_bytes() -> None:
    assert render_inline("a\x00b") == "a\ufffdb"


@pytest.mark.parametrize(
    ("url", "allow_data", "expected"),
    [
        ("https://example.com/a", False, "https://example.com/a"),
        ("docs/page.html", False, "docs/page.html"),
        ("javascript:alert(1)", False, "#"),
        ("java\tscript:alert(1)", False, "#"),
        ("vbscript:msgbox(1)", False, "#"),
        ("file:///etc/passwd", False, "#"),
        ("data:text/html,<script>", False, "#"),
        ("data:image/png;base64,AAAA", False, "#"),
        ("data:image/png;base64,AAAA", True, "data:image/png;base64,AAAA"),
    ],
)
def test_safe_url(url: str, allow_data: bool, expected: str) -> None:
    assert safe_url(url, allow_data_images=allow_data) == expected


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("notes.md", "notes.html"),
        ("dir/notes.MARKDOWN?x=1#sec", "dir/notes.html?x=1#sec"),
        ("https://example.com/readme.md", "https://example.com/readme.md"),
        ("//cdn.example.com/doc.md", "//cdn.example.com/doc.md"),
        ("image.png", "image.png"),
    ],
)
def test_rewrite_markdown_link(url: str, expected: str) -> None:
    assert rewrite_markdown_link(url) == expected


def test_strip_tags() -> None:
    assert strip_tags("<strong>Hello</strong> <em>world</em>") == "Hello world"
