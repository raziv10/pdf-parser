# src/pdf_reader.py

from pathlib import Path
import fitz  # PyMuPDF


def classify_page(page: fitz.Page, text: str) -> str:

    text = text.strip()
    text_length = len(text)

    page_dict = page.get_text("dict")
    blocks = page_dict.get("blocks", [])

    ## Type 0: text block, Type 1: image block
    text_blocks = [b for b in blocks if b.get("type") == 0]
    image_blocks = [b for b in blocks if b.get("type") == 1]

    has_text_blocks = len(text_blocks) > 0
    has_image_blocks = len(image_blocks) > 0

    if text_length >= 50 and has_text_blocks:
        return "TEXT_EXTRACTED"

    # little text but image content exists.
    if text_length < 50 and has_image_blocks and not has_text_blocks:
        return "NEEDS_OCR"

    # cover page, blank page, or unusual layout.
    if text_length < 50:
        return "LOW_TEXT_REVIEW"

    return "TEXT_EXTRACTED"


def extract_pages_from_pdf(pdf_path: Path) -> list[dict]:
    pages = []

    try:
        doc = fitz.open(pdf_path)

        for page_index, page in enumerate(doc):
            text = page.get_text("text") or ""
            status = classify_page(page, text)
            pages.append(
                {
                    "source_file": pdf_path.name,
                    "page_number": page_index + 1,
                    "text": text.strip(),
                    "text_length": len(text.strip()),
                    "page_status": status,
                    "error_message": "",
                }
            )

        doc.close()

    except Exception as exc:
        pages.append(
            {
                "source_file": pdf_path.name,
                "page_number": None,
                "text": "",
                "text_length": 0,
                "page_status": "FAILED_PARSE",
                "error_message": str(exc),
            }
        )

    return pages