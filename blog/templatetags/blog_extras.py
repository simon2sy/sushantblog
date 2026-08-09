import re

from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter(is_safe=True)
def rich_text(value):
    """Render post content with lightweight markup.

    Supports (escaped first, so only these markers become HTML):
      **bold**        -> <strong>
      *italic*        -> <em>
      __underline__   -> <u>
      ~~strikethrough~~ -> <del>
      https://...     -> clickable link (new tab)
      blank line      -> paragraph break
      single newline  -> line break
    """
    if not value:
        return ""
    text = escape(str(value))

    # Links (auto-link bare http/https URLs).
    text = re.sub(
        r"(?<![\"'=])(https?://[^\s)<]+)",
        r'<a href="\1" target="_blank" rel="noopener noreferrer">\1</a>',
        text,
    )

    # Bold **text**
    text = re.sub(r"\*\*(?P<t>[^*\n]+)\*\*", r"<strong>\g<t></strong>", text)

    # Italic *text* (avoid matching part of **bold**)
    text = re.sub(r"(?<!\*)\*(?P<t>[^*\n]+)\*(?!\*)", r"<em>\g<t></em>", text)

    # Strikethrough ~~text~~
    text = re.sub(r"~~(?P<t>[^~\n]+)~~", r"<del>\g<t></del>", text)

    # Underline __text__
    text = re.sub(r"__(?P<t>[^_\n]+)__", r"<u>\g<t></u>", text)

    # Paragraphs (blank line) and line breaks.
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    html = "".join(f"<p>{re.sub(chr(10), '<br>', p)}</p>" for p in paragraphs)
    return mark_safe(html)