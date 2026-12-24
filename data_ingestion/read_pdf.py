"""Turn a PDF into passages: small pieces of clean text that know their page."""

import re
from collections import Counter

from pypdf import PdfReader

PASSAGE_SIZE = 1500  # characters, about 250 words
OVERLAP = 200  # repeat a little, so an idea cut in half still appears whole
SHORTEST = 100  # smaller scraps, like a lone page number, aren't worth keeping

# Some PDFs store "fi" as one special character, which would break searches.
LIGATURES = {"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl"}

# Books made from websites leave this note wherever a video or quiz used to be.
MISSING_VIDEO = re.compile(
    r" ?One or more interactive elements has been excluded from this version of the text\. "
    r"You can view them online here: https?://\S+( \S*\?p=\S+)?"
)


def read_pages(path):
    """Return the text of each page as (page number, text)."""
    return [
        (number, page.extract_text() or "")
        for number, page in enumerate(PdfReader(path).pages, start=1)
    ]


def _edge_key(line):
    """Page numbers change on every page, so ignore digits when comparing."""
    return re.sub(r"\d+", "#", line.strip())


def _is_header(line, repeated):
    # "92 | ACTION POTENTIALS" is a header even in a chapter too short to repeat it.
    numbered = re.fullmatch(r"\d+\s*\|.+|.+\|\s*\d+", line.strip())
    return bool(numbered) or _edge_key(line) in repeated


def _drop_long_footer(lines):
    """Drop a footer whose title is so long that it takes two lines, both in capitals."""
    if len(lines) >= 2 and lines[-1].isupper():
        # Left pages: "22 | A LONG TITLE" then "THAT GOES ON".
        # Right pages: "A LONG TITLE" then "THAT GOES ON | 23".
        left = re.match(r"\s*\d+\s*\|", lines[-2])
        right = re.search(r"\|\s*\d+\s*$", lines[-1])
        if lines[-2].isupper() and (left or right):
            return lines[:-2]
    return lines


def remove_headers(pages):
    """Drop lines that keep appearing at the top or bottom of pages, like a chapter title."""
    split = [
        (number, _drop_long_footer([x for x in text.splitlines() if x.strip()]))
        for number, text in pages
    ]
    counts = Counter()
    for _, lines in split:
        counts.update({_edge_key(line) for line in lines[:1] + lines[-1:]})
    repeated = {key for key, count in counts.items() if count >= 3}

    cleaned = []
    for number, lines in split:
        if lines and _is_header(lines[0], repeated):
            lines = lines[1:]
        if lines and _is_header(lines[-1], repeated):
            lines = lines[:-1]
        cleaned.append((number, "\n".join(lines)))
    return cleaned


def tidy(text):
    """Join words split across lines, and turn line breaks into spaces."""
    for joined, letters in LIGATURES.items():
        text = text.replace(joined, letters)
    text = re.sub(r"(?<=[a-z])-\s*\n\s*(?=[a-z])", "", text)
    text = re.sub(r"\s+", " ", text)
    return MISSING_VIDEO.sub("", text).strip()


def join_pages(text, page):
    """Add a page to the text, mending a word that was split across the two."""
    page = tidy(page)
    if not text or not page:
        return text + page
    if re.search(r"[a-z]-$", text) and page[0].islower():
        return text[:-1] + page
    return f"{text} {page}"


def split_passages(pages):
    """Cut (place, text) pairs into passages, ending on a full sentence if possible."""
    text = ""
    starts = []  # where each page begins in the joined text
    for place, page in pages:
        starts.append((len(text), place))
        text = join_pages(text, page)

    passages = []
    start = 0
    while start < len(text):
        end = min(start + PASSAGE_SIZE, len(text))
        if end < len(text):
            halfway = start + PASSAGE_SIZE // 2
            sentence_end = max(text.rfind(mark, halfway, end) for mark in (". ", "? ", "! "))
            if sentence_end != -1:
                end = sentence_end + 1
            elif (space := text.rfind(" ", halfway, end)) != -1:
                end = space
        piece = text[start:end].strip()
        if len(piece) >= SHORTEST:
            place = [name for begin, name in starts if begin <= start][-1]
            passages.append({"place": place, "text": piece})
        if end == len(text):
            break
        # Step back a little for the overlap, then forward to a whole word.
        next_start = text.find(" ", end - OVERLAP, end)
        start = next_start + 1 if next_start != -1 else end
    return passages


def read_book(path):
    pages = remove_headers(read_pages(path))
    return split_passages([(f"PDF page {number}", text) for number, text in pages])
