"""Read a PDF and remember which page every piece of text came from."""

import re
from dataclasses import dataclass

import pdfplumber

PAGE_FOOTER = re.compile(r"^\s*Page \d+( of \d+)?\s*$", re.IGNORECASE)


class UnreadablePDF(Exception):
    """The file is not a PDF, or it has no selectable text (for example, a scan)."""


@dataclass
class Document:
    pages: list[str]

    @property
    def text(self) -> str:
        return "\n".join(self.pages)


def read_pdf(file) -> Document:
    try:
        with pdfplumber.open(file) as pdf:
            raw = [page.extract_text() or "" for page in pdf.pages]
    except Exception as error:
        raise UnreadablePDF("This file could not be opened as a PDF.") from error
    pages = ["\n".join(l for l in t.splitlines() if not PAGE_FOOTER.match(l)) for t in raw]
    if len("".join(pages).strip()) < 100:
        raise UnreadablePDF("This PDF has no selectable text. Scanned contracts are not supported yet.")
    return Document(pages)
