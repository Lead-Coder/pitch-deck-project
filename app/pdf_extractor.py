import pymupdf


def extract_slides(pdf_bytes: bytes) -> list[dict[str, int | str]]:
    """Return one extracted text record per PDF page (treated as a slide)."""
    document = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    return [
        {"slide_number": number, "text": page.get_text("text").strip()}
        for number, page in enumerate(document, start=1)
    ]

