"""Check that a quote really appears in the contract, and find its page.

This is the guard against invented clauses: the model must copy its evidence,
and plain code, not the model, decides whether the copy is genuine.
"""

import re

from .pdf_text import Document

SWAPS = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-"})


def normalise(text: str) -> str:
    """Ignore differences in case, spacing, line breaks and quote style. Words must match exactly."""
    return re.sub(r"\s+", " ", text.translate(SWAPS)).strip().lower()


def find_page(quote: str | None, document: Document) -> int | None:
    """Return the 1-based page where the quote starts, or None if it is not in the contract."""
    wanted = normalise(quote or "")
    if len(wanted) < 4:
        return None
    pages = [normalise(page) for page in document.pages]
    position = " ".join(pages).find(wanted)
    if position == -1:
        return None
    for number, page in enumerate(pages, start=1):
        if position < len(page) + 1:
            return number
        position -= len(page) + 1
    return None
