"""Inline Markdown formatting: code spans, escapes, images, links, emphasis, and line breaks."""

from __future__ import annotations

import html
import re

_TOKEN = "\x00{}\x00"
_TOKEN_RE = re.compile(r"\x00(\d+)\x00")
_TAG_RE = re.compile(r"<[^>]+>")

_CODE_SPAN_RE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.DOTALL)
_ESCAPE_RE = re.compile(r"\\([\\`*_{}\[\]()#+\-.!>~|])")
_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(\s*([^)\s]+)\s*\)")
_LINK_RE = re.compile(r"\[([^\]]+)\]\(\s*([^)\s]+)\s*\)")
_BOLD_ITALIC_RE = re.compile(r"\*\*\*(?=\S)(.+?)(?<=\S)\*\*\*", re.DOTALL)
_BOLD_STAR_RE = re.compile(r"\*\*(?=\S)(.+?)(?<=\S)\*\*", re.DOTALL)
_BOLD_UNDERSCORE_RE = re.compile(r"(?<!\w)__(?=\S)(.+?)(?<=\S)__(?!\w)", re.DOTALL)
_ITALIC_STAR_RE = re.compile(r"\*(?=\S)(.+?)(?<=\S)\*", re.DOTALL)
_ITALIC_UNDERSCORE_RE = re.compile(r"(?<!\w)_(?=\S)(.+?)(?<=\S)_(?!\w)", re.DOTALL)
_STRIKE_RE = re.compile(r"~~(?=\S)(.+?)(?<=\S)~~", re.DOTALL)
_HARD_BREAK_RE = re.compile(r"(?: {2,}|\\)\n")

_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
_MARKDOWN_LINK_RE = re.compile(
    r"^(?P<path>[^?#]+)\.(?:md|markdown)(?P<rest>[?#].*)?$", re.IGNORECASE
)
_UNSAFE_SCHEMES = ("javascript:", "vbscript:", "file:", "data:")
_CONTROL_AND_SPACE_RE = re.compile(r"[\x00-\x20]")


def safe_url(url: str, *, allow_data_images: bool = False) -> str:
    """Return ``url`` unless it uses a dangerous scheme, in which case return ``"#"``."""
    compact = _CONTROL_AND_SPACE_RE.sub("", url).lower()
    if allow_data_images and compact.startswith("data:image/"):
        return url
    if compact.startswith(_UNSAFE_SCHEMES):
        return "#"
    return url


def rewrite_markdown_link(url: str) -> str:
    """Point relative ``.md``/``.markdown`` links to their generated ``.html`` target."""
    if _SCHEME_RE.match(url) or url.startswith("//"):
        return url
    match = _MARKDOWN_LINK_RE.match(url)
    if match is None:
        return url
    return f"{match['path']}.html{match['rest'] or ''}"


def strip_tags(fragment: str) -> str:
    """Remove HTML tags from ``fragment``."""
    return _TAG_RE.sub("", fragment)


def _strip_code(content: str) -> str:
    content = content.replace("\n", " ")
    if len(content) > 2 and content.startswith(" ") and content.endswith(" ") and content.strip():
        return content[1:-1]
    return content


def render_inline(text: str) -> str:
    """Convert inline Markdown in ``text`` to an HTML fragment."""
    tokens: list[str] = []

    def stash(fragment: str) -> str:
        tokens.append(fragment)
        return _TOKEN.format(len(tokens) - 1)

    def restore(value: str) -> str:
        return _TOKEN_RE.sub(lambda match: tokens[int(match.group(1))], value)

    def image(match: re.Match[str]) -> str:
        alt = html.unescape(strip_tags(restore(match.group(1))))
        src = safe_url(html.unescape(match.group(2)), allow_data_images=True)
        return stash(f'<img src="{html.escape(src)}" alt="{html.escape(alt)}">')

    def link(match: re.Match[str]) -> str:
        href = safe_url(rewrite_markdown_link(html.unescape(match.group(2))))
        return stash(f'<a href="{html.escape(href)}">') + match.group(1) + stash("</a>")

    # Reserve NUL for internal placeholder tokens.
    text = text.replace("\x00", "\ufffd")

    text = _CODE_SPAN_RE.sub(
        lambda m: stash(f"<code>{html.escape(_strip_code(m.group(2)), quote=False)}</code>"),
        text,
    )
    text = _ESCAPE_RE.sub(lambda m: stash(html.escape(m.group(1), quote=False)), text)
    text = html.escape(text, quote=False)

    text = _IMAGE_RE.sub(image, text)
    text = _LINK_RE.sub(link, text)

    text = _BOLD_ITALIC_RE.sub(r"<strong><em>\1</em></strong>", text)
    text = _BOLD_STAR_RE.sub(r"<strong>\1</strong>", text)
    text = _BOLD_UNDERSCORE_RE.sub(r"<strong>\1</strong>", text)
    text = _ITALIC_STAR_RE.sub(r"<em>\1</em>", text)
    text = _ITALIC_UNDERSCORE_RE.sub(r"<em>\1</em>", text)
    text = _STRIKE_RE.sub(r"<del>\1</del>", text)

    text = _HARD_BREAK_RE.sub("<br>\n", text)
    return restore(text)
