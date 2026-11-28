"""Render parsed blocks to HTML and wrap them in a complete HTML document."""

from __future__ import annotations

import html
from collections.abc import Iterable
from functools import cache
from importlib.resources import files
from string import Template

from md2html.inline import render_inline, strip_tags
from md2html.parser import (
    Block,
    BlockQuote,
    CodeBlock,
    Heading,
    HorizontalRule,
    ListBlock,
    ListItem,
    Paragraph,
)


@cache
def _page_template() -> Template:
    source = files("md2html").joinpath("templates", "page.html").read_text(encoding="utf-8")
    return Template(source)


def render_blocks(blocks: Iterable[Block]) -> str:
    """Render a sequence of blocks to an HTML fragment."""
    return "\n".join(render_block(block) for block in blocks)


def render_block(block: Block) -> str:
    """Render a single block node to HTML."""
    match block:
        case Heading(level=level, text=text):
            return f"<h{level}>{render_inline(text)}</h{level}>"
        case Paragraph(text=text):
            return f"<p>{render_inline(text)}</p>"
        case CodeBlock(code=code, language=language):
            css_class = f' class="language-{html.escape(language)}"' if language else ""
            return f"<pre><code{css_class}>{html.escape(code, quote=False)}</code></pre>"
        case HorizontalRule():
            return "<hr>"
        case BlockQuote(children=children):
            return f"<blockquote>\n{render_blocks(children)}\n</blockquote>"
        case ListBlock(ordered=ordered, items=items, start=start):
            tag = "ol" if ordered else "ul"
            start_attr = f' start="{start}"' if ordered and start != 1 else ""
            body = "\n".join(_render_item(item) for item in items)
            return f"<{tag}{start_attr}>\n{body}\n</{tag}>"
        case _:
            raise TypeError(f"unsupported block type: {type(block).__name__}")


def _render_item(item: ListItem) -> str:
    text = render_inline(item.text)
    if not item.children:
        return f"<li>{text}</li>"
    return f"<li>{text}\n{render_blocks(item.children)}\n</li>"


def extract_title(blocks: Iterable[Block]) -> str | None:
    """Return the plain text of the first non-empty heading, if any."""
    for block in blocks:
        if isinstance(block, Heading) and block.text.strip():
            return html.unescape(strip_tags(render_inline(block.text))).strip()
    return None


def render_document(body: str, *, title: str, css: str | None = None) -> str:
    """Wrap an HTML ``body`` fragment in a full HTML5 page."""
    css_link = f'  <link rel="stylesheet" href="{html.escape(css)}">\n' if css else ""
    return _page_template().substitute(
        title=html.escape(title, quote=False),
        css_link=css_link,
        body=body,
    )
