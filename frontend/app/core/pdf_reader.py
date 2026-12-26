"""Reads the text of an uploaded scheme PDF (SCH-1)."""

from __future__ import annotations

import io

from khetsetu_shared.contracts.scheme import MAX_SOURCE_TEXT_LENGTH
from pypdf import PdfReader
from pypdf.errors import PyPdfError

MAX_PDF_BYTES = 5 * 1024 * 1024
MAX_PDF_PAGES = 30
PAGE_SEPARATOR = "\n"


class PdfReadError(Exception):
    """The file is too big, not a readable PDF, or has no text."""


def read_pdf_text(data: bytes) -> str:
    """Return the text of the first pages of a PDF, cut to the length a scheme allows.

    Raises:
        PdfReadError: If the file cannot be used.

    """
    if len(data) > MAX_PDF_BYTES:
        raise PdfReadError("The PDF is larger than 5 MB")
    try:
        reader = PdfReader(io.BytesIO(data))
        pages = reader.pages[:MAX_PDF_PAGES]
        text = PAGE_SEPARATOR.join(page.extract_text() or "" for page in pages).strip()
    except (PyPdfError, ValueError, OSError) as error:
        raise PdfReadError("This file is not a readable PDF") from error
    if not text:
        raise PdfReadError("No text was found in the PDF; paste the text instead")
    return text[:MAX_SOURCE_TEXT_LENGTH]
