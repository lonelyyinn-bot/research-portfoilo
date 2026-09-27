"""Small, conservative minifiers for the generated HTML, CSS and JavaScript.

They only remove what cannot change rendering: line breaks and indentation
between tags (kept as one space between two inline elements, so text never
runs together), CSS comments and spacing, and JavaScript comments and
indentation (line breaks are kept, so automatic semicolons are unaffected).
"""

import re

_BETWEEN_TAGS = re.compile(r">\s*\n\s*<")
_TAG_NAME = re.compile(r"</?\s*([!a-zA-Z][a-zA-Z0-9-]*)")
_CSS_COMMENT = re.compile(r"/\*.*?\*/", re.S)
_BLOCK = {
    "!doctype", "html", "head", "body", "meta", "link", "title", "script", "style", "header", "footer",
    "main", "nav", "section", "article", "aside", "div", "p", "ul", "ol", "li", "dl", "dt", "dd",
    "table", "caption", "thead", "tbody", "tfoot", "tr", "th", "td", "h1", "h2", "h3", "h4", "h5", "h6",
    "br", "hr", "form", "figure", "figcaption", "blockquote", "pre",
}


def _name(tag):
    match = _TAG_NAME.match(tag)
    return match.group(1).lower() if match else ""


def html(text):
    out = []
    last = 0
    for match in _BETWEEN_TAGS.finditer(text):
        before = text[text.rfind("<", 0, match.start()):match.start() + 1]
        after = text[match.end() - 1:text.find(">", match.end()) + 1]
        joiner = "" if (_name(before) in _BLOCK or _name(after) in _BLOCK) else " "
        out.append(text[last:match.start()])
        out.append(">" + joiner + "<")
        last = match.end()
    out.append(text[last:])
    return "".join(out).strip() + "\n"


def css(text):
    text = _CSS_COMMENT.sub("", text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s*([{};,])\s*", r"\1", text)
    text = re.sub(r":\s+", ":", text)
    text = text.replace(";}", "}")
    return text.strip() + "\n"


def js(text):
    text = re.sub(r"\A\s*/\*.*?\*/", "", text, flags=re.S)   # leading description comment
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("//"):
            continue
        lines.append(stripped)
    return "\n".join(lines) + "\n"
