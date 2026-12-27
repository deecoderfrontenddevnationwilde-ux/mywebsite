import re

import nh3
from markupsafe import Markup, escape


_ALLOWED_TAGS = frozenset(
    {
        "a",
        "b",
        "blockquote",
        "br",
        "code",
        "del",
        "em",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "hr",
        "i",
        "li",
        "ol",
        "p",
        "pre",
        "s",
        "strong",
        "sub",
        "sup",
        "u",
        "ul",
    }
)
_RICH_HTML_TAG = re.compile(
    r"</?(?:a|b|blockquote|br|code|del|em|h[1-6]|hr|i|li|ol|p|pre|s|strong|sub|sup|u|ul)\b[^>]*>",
    re.IGNORECASE,
)
_HTML_TEXT_NODE = re.compile(r"(^|>)([^<>]+)(?=<|$)")
_HEADING_LINE = re.compile(r"^(#{1,6})\s+(.+)$")
_UNORDERED_ITEM = re.compile(r"^\s*(?:[-*+]|\u2022)\s+(.+)$")
_ORDERED_ITEM = re.compile(r"^\s*\d+[.)]\s+(.+)$")


def _format_plain_text(content: str) -> Markup:
    lines = content.split("\n")
    blocks = []
    index = 0

    while index < len(lines):
        if not lines[index].strip():
            index += 1
            continue

        heading = _HEADING_LINE.match(lines[index])
        if heading:
            level = len(heading.group(1))
            blocks.append(
                Markup(f"<h{level}>{escape(heading.group(2))}</h{level}>")
            )
            index += 1
            continue

        list_match = _UNORDERED_ITEM.match(lines[index])
        list_tag = "ul"
        item_pattern = _UNORDERED_ITEM
        if not list_match:
            list_match = _ORDERED_ITEM.match(lines[index])
            list_tag = "ol"
            item_pattern = _ORDERED_ITEM
        if list_match:
            items = []
            while index < len(lines):
                item = item_pattern.match(lines[index])
                if not item:
                    break
                items.append(f"<li>{escape(item.group(1))}</li>")
                index += 1
            blocks.append(Markup(f"<{list_tag}>{''.join(items)}</{list_tag}>"))
            continue

        paragraph_lines = []
        while index < len(lines) and lines[index].strip():
            if _HEADING_LINE.match(lines[index]) or _UNORDERED_ITEM.match(lines[index]) or _ORDERED_ITEM.match(lines[index]):
                break
            paragraph_lines.append(str(escape(lines[index])))
            index += 1
        if paragraph_lines:
            paragraph = "<br>\n".join(paragraph_lines)
            blocks.append(Markup(f"<p>{paragraph}</p>"))

    return Markup("\n").join(blocks)


def _preserve_html_text_breaks(content: str) -> str:
    def replace_text_node(match: re.Match[str]) -> str:
        text = match.group(2)
        if not text.strip():
            return match.group(0)
        return match.group(1) + text.replace("\n", "<br>\n")

    return _HTML_TEXT_NODE.sub(replace_text_node, content)


def format_published_content(content: str | None) -> Markup:
    normalized = (content or "").replace("\r\n", "\n").replace("\r", "\n")
    if not normalized:
        return Markup("")

    if not _RICH_HTML_TAG.search(normalized):
        return _format_plain_text(normalized)

    sanitized = nh3.clean(
        normalized,
        tags=_ALLOWED_TAGS,
        attributes={"a": {"href", "title", "target"}},
        clean_content_tags={"script", "style"},
        link_rel="noopener noreferrer",
        url_schemes={"http", "https", "mailto", "tel"},
    )
    return Markup(_preserve_html_text_breaks(sanitized))
