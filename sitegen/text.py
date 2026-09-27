"""Text helpers: folding, slugs, ordinals, number formatting and rich text."""

import hashlib
import re
import unicodedata
from decimal import ROUND_HALF_UP, Decimal

from markupsafe import Markup, escape

# Letters that NFKD does not decompose into ASCII.
_TRANSLIT = str.maketrans({
    "ß": "ss", "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE", "ø": "o", "Ø": "O",
    "ł": "l", "Ł": "L", "đ": "d", "Đ": "D", "ð": "d", "Ð": "D", "þ": "th",
    "Þ": "Th", "ı": "i",
})
_APOSTROPHES = re.compile(r"['’‘`´ʼ]")


def clean(value):
    """Normalize a workbook string: NFC Unicode, single spaces, no padding."""
    return " ".join(unicodedata.normalize("NFC", value).split())


def strip_accents(text):
    text = unicodedata.normalize("NFKD", text.translate(_TRANSLIT))
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def fold(text):
    """Comparison key ignoring case, accents, punctuation and spacing."""
    text = strip_accents(text).casefold().replace("&", " and ")
    text = _APOSTROPHES.sub("", text)
    text = re.sub(r"[^\w]+", " ", text)
    return " ".join(text.split())


def slugify(text):
    """Deterministic ASCII slug; falls back to a hash for non-Latin text."""
    slug = strip_accents(text).lower().replace("&", " and ")
    slug = _APOSTROPHES.sub("", slug)
    slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-")
    if not slug:
        slug = "x-" + hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]
    return slug


def sort_key(text):
    return (fold(text), text)


def ordinal(n):
    n = int(n)
    if 10 <= n % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


_NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six",
                 "seven", "eight", "nine", "ten"]


def count_word(n):
    return _NUMBER_WORDS[n] if 0 <= n < len(_NUMBER_WORDS) else str(n)


def plural(n, singular, plural_form=None):
    return singular if n == 1 else (plural_form or singular + "s")


def format_points(value):
    """Format like the workbook's '0.##' number format (max. two decimals).

    Uses half-up rounding of the shortest decimal representation, which is
    what Excel displays (944.9999999999999 -> 945, 2.1875 -> 2.19). The
    trailing decimal point Excel shows for whole numbers is omitted.
    """
    if value is None:
        return ""
    quantized = Decimal(repr(float(value))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    text = format(quantized, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def join_words(items, conjunction="and"):
    items = list(items)
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + f" {conjunction} " + items[-1]


def year_range(years):
    years = sorted(set(years))
    if not years:
        return ""
    if years[0] == years[-1]:
        return str(years[0])
    return f"{years[0]}–{years[-1]}"


class Rich:
    """A sentence made of plain text and links, renderable as HTML or text.

    Keeping both forms in one object guarantees that meta descriptions and
    JSON-LD say exactly what the visible copy says.
    """

    def __init__(self, *parts):
        self.parts = []
        for part in parts:
            self.add(part)

    def add(self, part):
        if isinstance(part, Rich):
            self.parts.extend(part.parts)
        elif isinstance(part, tuple):
            self.parts.append(part)
        elif part:
            self.parts.append((str(part), None))
        return self

    def link(self, text, href):
        self.parts.append((str(text), href))
        return self

    def __add__(self, other):
        return Rich(self, other)

    @property
    def text(self):
        return "".join(text for text, _ in self.parts)

    @property
    def html(self):
        out = []
        for text, href in self.parts:
            if href:
                out.append(Markup('<a href="{}">{}</a>').format(href, text))
            else:
                out.append(escape(text))
        return Markup("").join(out)

    def __html__(self):
        return self.html

    def __str__(self):
        return self.text

    def __bool__(self):
        return bool(self.parts)


def join_rich(items, conjunction="and"):
    items = [item for item in items if item]
    result = Rich()
    for index, item in enumerate(items):
        if index:
            result.add(f" {conjunction} " if index == len(items) - 1 else ", ")
        result.add(item)
    return result


def year_spans(years):
    """'2010, 2012, 2014–2026': every year, with runs of consecutive years joined."""
    years = sorted(set(years))
    spans = []
    for year in years:
        if spans and year == spans[-1][1] + 1:
            spans[-1][1] = year
        else:
            spans.append([year, year])
    return ", ".join(str(a) if a == b else f"{a}–{b}" for a, b in spans)
