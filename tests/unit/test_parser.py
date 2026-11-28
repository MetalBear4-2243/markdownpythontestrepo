"""Unit tests for the block-level Markdown parser."""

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
    parse,
)


def test_empty_and_whitespace_only() -> None:
    assert parse("") == []
    assert parse("   \n\n\t\n") == []


@pytest.mark.parametrize(
    ("source", "level", "text"),
    [
        ("# One", 1, "One"),
        ("## Two ##", 2, "Two"),
        ("###### Six", 6, "Six"),
        ("Title\n===", 1, "Title"),
        ("Subtitle\n---", 2, "Subtitle"),
    ],
)
def test_headings(source: str, level: int, text: str) -> None:
    assert parse(source) == [Heading(level=level, text=text)]


def test_seven_hashes_is_paragraph() -> None:
    assert parse("####### Not a heading") == [Paragraph(text="####### Not a heading")]


def test_paragraphs_and_crlf() -> None:
    blocks = parse("Line one\r\nLine two\r\n\r\nSecond para")
    assert blocks == [
        Paragraph(text="Line one\nLine two"),
        Paragraph(text="Second para"),
    ]


@pytest.mark.parametrize("rule", ["---", "***", "___", "- - -"])
def test_horizontal_rules(rule: str) -> None:
    assert parse(rule) == [HorizontalRule()]


def test_fenced_code_blocks() -> None:
    blocks = parse("```python\nx = 1\n```\n\n~~~\nplain\n~~~")
    assert blocks == [
        CodeBlock(code="x = 1", language="python"),
        CodeBlock(code="plain", language=None),
    ]


def test_unterminated_code_fence_strips_trailing_blanks() -> None:
    blocks = parse("```js\nconsole.log(1)\n\n")
    assert blocks == [CodeBlock(code="console.log(1)", language="js")]


def test_blockquote_nested() -> None:
    blocks = parse("> # Quoted\n>\n> > Inner")
    assert blocks == [
        BlockQuote(
            children=[
                Heading(level=1, text="Quoted"),
                BlockQuote(children=[Paragraph(text="Inner")]),
            ]
        )
    ]


def test_unordered_and_ordered_lists_with_nesting() -> None:
    md = "- a\n  - a1\n  - a2\n- b\n\n3. three\n4. four"
    blocks = parse(md)
    assert blocks == [
        ListBlock(
            ordered=False,
            items=[
                ListItem(
                    text="a",
                    children=[
                        ListBlock(
                            ordered=False,
                            items=[ListItem(text="a1"), ListItem(text="a2")],
                        )
                    ],
                ),
                ListItem(text="b"),
            ],
        ),
        ListBlock(
            ordered=True,
            start=3,
            items=[ListItem(text="three"), ListItem(text="four")],
        ),
    ]


def test_list_switches_from_unordered_to_ordered_and_lazy_continuation() -> None:
    md = "- item one\n  continues\n1. ordered"
    blocks = parse(md)
    assert blocks == [
        ListBlock(ordered=False, items=[ListItem(text="item one\ncontinues")]),
        ListBlock(ordered=True, start=1, items=[ListItem(text="ordered")]),
    ]


def test_paragraph_breaks_before_block_starter() -> None:
    blocks = parse("Intro line\n# Heading")
    assert blocks == [Paragraph(text="Intro line"), Heading(level=1, text="Heading")]
