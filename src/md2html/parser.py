"""Block-level Markdown parser."""

from __future__ import annotations

import re
import textwrap
from dataclasses import dataclass, field


@dataclass
class Heading:
    """ATX or Setext heading block."""

    level: int
    text: str


@dataclass
class Paragraph:
    """Paragraph text block."""

    text: str


@dataclass
class CodeBlock:
    """Fenced code block with optional language identifier."""

    code: str
    language: str | None = None


@dataclass
class HorizontalRule:
    """Horizontal rule divider block."""


@dataclass
class BlockQuote:
    """Quoted block containing nested child blocks."""

    children: list[Block] = field(default_factory=list)


@dataclass
class ListItem:
    """Single item inside an ordered or unordered list."""

    text: str
    children: list[Block] = field(default_factory=list)


@dataclass
class ListBlock:
    """Ordered or unordered list block."""

    ordered: bool
    items: list[ListItem] = field(default_factory=list)
    start: int = 1


Block = Heading | Paragraph | CodeBlock | HorizontalRule | BlockQuote | ListBlock

_HEADING_RE = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*$")
_CLOSING_HASHES_RE = re.compile(r"(?:^|[ \t]+)#+$")
_SETEXT_RE = re.compile(r"^ {0,3}(=+|-+)[ \t]*$")
_HR_RE = re.compile(r"^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$")
_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t]*([^\s`]*)[^`]*$")
_QUOTE_RE = re.compile(r"^ {0,3}> ?(.*)$")
_LIST_RE = re.compile(
    r"^(?P<indent> *)(?:(?P<bullet>[-*+])|(?P<number>\d{1,9})[.)])(?:[ \t]+(?P<text>.*))?$"
)

_NESTED_INDENT = 2


def parse(text: str) -> list[Block]:
    """Parse Markdown ``text`` into a list of block nodes."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").expandtabs(4)
    return _BlockParser(normalized.split("\n")).parse()


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _starts_block(line: str) -> bool:
    """Return True if ``line`` begins a non-paragraph block."""
    return any(
        pattern.match(line) for pattern in (_FENCE_RE, _HEADING_RE, _HR_RE, _QUOTE_RE, _LIST_RE)
    )


def _is_ordered(match: re.Match[str]) -> bool:
    return match["number"] is not None


class _BlockParser:
    """Line-oriented state machine that consumes lines and emits blocks."""

    def __init__(self, lines: list[str]) -> None:
        self.lines = lines
        self.pos = 0

    def parse(self) -> list[Block]:
        blocks: list[Block] = []
        while self.pos < len(self.lines):
            line = self.lines[self.pos]
            if not line.strip():
                self.pos += 1
            elif fence := _FENCE_RE.match(line):
                blocks.append(self._parse_fence(fence))
            elif heading := _HEADING_RE.match(line):
                blocks.append(self._parse_heading(heading))
            elif _HR_RE.match(line):
                self.pos += 1
                blocks.append(HorizontalRule())
            elif _QUOTE_RE.match(line):
                blocks.append(self._parse_quote())
            elif item := _LIST_RE.match(line):
                blocks.append(self._parse_list(item))
            else:
                blocks.append(self._parse_paragraph())
        return blocks

    def _next_nonblank(self) -> int | None:
        for index in range(self.pos + 1, len(self.lines)):
            if self.lines[index].strip():
                return index
        return None

    def _parse_heading(self, match: re.Match[str]) -> Heading:
        self.pos += 1
        text = _CLOSING_HASHES_RE.sub("", match.group(2) or "").strip()
        return Heading(level=len(match.group(1)), text=text)

    def _parse_fence(self, match: re.Match[str]) -> CodeBlock:
        fence = match.group(1)
        language = match.group(2) or None
        closing = re.compile(rf"^ {{0,3}}{re.escape(fence[0])}{{{len(fence)},}}[ \t]*$")
        self.pos += 1
        code_lines: list[str] = []
        terminated = False
        while self.pos < len(self.lines):
            line = self.lines[self.pos]
            self.pos += 1
            if closing.match(line):
                terminated = True
                break
            code_lines.append(line)
        if not terminated:
            while code_lines and not code_lines[-1].strip():
                code_lines.pop()
        return CodeBlock(code="\n".join(code_lines), language=language)

    def _parse_quote(self) -> BlockQuote:
        inner: list[str] = []
        while self.pos < len(self.lines):
            match = _QUOTE_RE.match(self.lines[self.pos])
            if match is None:
                break
            inner.append(match.group(1))
            self.pos += 1
        return BlockQuote(children=_BlockParser(inner).parse())

    def _parse_paragraph(self) -> Paragraph | Heading:
        lines = [self.lines[self.pos].lstrip()]
        self.pos += 1
        while self.pos < len(self.lines):
            line = self.lines[self.pos]
            if not line.strip():
                break
            if setext := _SETEXT_RE.match(line):
                self.pos += 1
                level = 1 if setext.group(1).startswith("=") else 2
                return Heading(level=level, text=" ".join(part.strip() for part in lines))
            if _starts_block(line):
                break
            lines.append(line.lstrip())
            self.pos += 1
        return Paragraph(text="\n".join(lines).rstrip())

    def _parse_list(self, first: re.Match[str]) -> ListBlock:
        base = len(first["indent"])
        ordered = _is_ordered(first)
        start = int(first["number"]) if ordered else 1
        items: list[tuple[list[str], list[str]]] = []

        while self.pos < len(self.lines):
            line = self.lines[self.pos]
            item = _LIST_RE.match(line)

            if item and _indent(line) < base + _NESTED_INDENT and not _HR_RE.match(line):
                if _is_ordered(item) != ordered:
                    break
                items.append(([item["text"] or ""], []))
                self.pos += 1
                continue

            text_lines, nested_lines = items[-1]

            if not line.strip():
                following_index = self._next_nonblank()
                if following_index is None:
                    break
                following = self.lines[following_index]
                following_item = _LIST_RE.match(following)
                continues = _indent(following) >= base + _NESTED_INDENT or (
                    following_item is not None
                    and _is_ordered(following_item) == ordered
                    and not _HR_RE.match(following)
                )
                if not continues:
                    break
                nested_lines.append("")
                self.pos += 1
                continue

            if _indent(line) >= base + _NESTED_INDENT:
                if not nested_lines and not _starts_block(line.lstrip()):
                    text_lines.append(line.strip())
                else:
                    nested_lines.append(line)
                self.pos += 1
                continue

            if not nested_lines and not _starts_block(line):
                text_lines.append(line.strip())
                self.pos += 1
                continue

            break

        return ListBlock(
            ordered=ordered,
            items=[
                ListItem(
                    text="\n".join(text_lines).strip(),
                    children=_BlockParser(textwrap.dedent("\n".join(nested)).split("\n")).parse()
                    if nested
                    else [],
                )
                for text_lines, nested in items
            ],
            start=start,
        )
