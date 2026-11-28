"""Unit tests for HTML block and document rendering."""

from __future__ import annotations

import pytest

from md2html.parser import (
    BlockQuote,
    CodeBlock,
    Heading,
    HorizontalRule,
    ListBlock,
    ListItem,
    Paragraph,
)
from md2html.renderer import extract_title, render_block, render_blocks, render_document


def test_render_individual_blocks() -> None:
    assert render_block(Heading(level=2, text="*Hi*")) == "<h2><em>Hi</em></h2>"
    assert render_block(Paragraph(text="Hello")) == "<p>Hello</p>"
    assert render_block(HorizontalRule()) == "<hr>"
    assert (
        render_block(CodeBlock(code="<tag>", language="html"))
        == '<pre><code class="language-html">&lt;tag&gt;</code></pre>'
    )
    assert render_block(CodeBlock(code="x = 1")) == "<pre><code>x = 1</code></pre>"
    assert (
        render_block(BlockQuote(children=[Paragraph(text="Quote")]))
        == "<blockquote>\n<p>Quote</p>\n</blockquote>"
    )


def test_render_lists() -> None:
    ul = ListBlock(
        ordered=False,
        items=[
            ListItem(text="one", children=[Paragraph(text="sub")]),
            ListItem(text="two"),
        ],
    )
    assert render_block(ul) == "<ul>\n<li>one\n<p>sub</p>\n</li>\n<li>two</li>\n</ul>"

    ol = ListBlock(ordered=True, start=5, items=[ListItem(text="five")])
    assert render_block(ol) == '<ol start="5">\n<li>five</li>\n</ol>'


def test_render_unknown_block_raises() -> None:
    with pytest.raises(TypeError, match="unsupported block type"):
        render_block("not-a-block")  # type: ignore[arg-type]


def test_render_blocks_joins_output() -> None:
    html_out = render_blocks([Heading(level=1, text="A"), Paragraph(text="B")])
    assert html_out == "<h1>A</h1>\n<p>B</p>"


def test_extract_title() -> None:
    assert extract_title([Paragraph(text="x"), Heading(level=1, text="**My** Title")]) == "My Title"
    assert extract_title([Heading(level=1, text="   "), Paragraph(text="only")]) is None


def test_render_document_escapes_title_and_optional_css() -> None:
    without_css = render_document("<p>Hi</p>", title="A & B")
    assert "<title>A &amp; B</title>" in without_css
    assert 'rel="stylesheet"' not in without_css
    assert "<main>\n<p>Hi</p>\n</main>" in without_css

    with_css = render_document("<p>Hi</p>", title="Page", css='theme.css"x')
    assert '<link rel="stylesheet" href="theme.css&quot;x">' in with_css
