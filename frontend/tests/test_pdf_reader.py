import pytest
from app.core.pdf_reader import MAX_PDF_BYTES, PdfReadError, read_pdf_text
from pypdf import PdfWriter


def make_pdf_with_text(text: str) -> bytes:
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 100] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        None,
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    stream = f"BT /F1 12 Tf 10 50 Td ({text}) Tj ET".encode()
    objects[3] = b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream"
    body = b"%PDF-1.4\n"
    offsets = []
    for number, content in enumerate(objects, start=1):
        offsets.append(len(body))
        body += b"%d 0 obj\n" % number + content + b"\nendobj\n"
    xref = len(body)
    body += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    body += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    body += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % (
        len(objects) + 1,
        xref,
    )
    return body


def test_text_is_read_from_a_pdf():
    assert "Land up to 5 acres" in read_pdf_text(make_pdf_with_text("Land up to 5 acres"))


def test_a_file_that_is_not_a_pdf_is_refused():
    with pytest.raises(PdfReadError, match="not a readable PDF"):
        read_pdf_text(b"just some words")


def test_a_pdf_without_text_is_refused():
    import io

    writer = PdfWriter()
    writer.add_blank_page(100, 100)
    buffer = io.BytesIO()
    writer.write(buffer)
    with pytest.raises(PdfReadError, match="No text"):
        read_pdf_text(buffer.getvalue())


def test_a_huge_file_is_refused_before_reading():
    with pytest.raises(PdfReadError, match="5 MB"):
        read_pdf_text(b"0" * (MAX_PDF_BYTES + 1))
