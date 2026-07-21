from pathlib import Path
import pandas as pd

from pdf_reader import extract_pages_from_pdf
from extractor import extract_metrics_from_page


INPUT_DIR = Path("data/sample_pdfs")
OUTPUT_DIR = Path("outputs")


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)

    pdf_files = sorted(INPUT_DIR.glob("*.pdf"))

    all_pages = []
    extracted_metrics = []
    review_items = []

    for pdf_file in pdf_files:
        print(f"Processing: {pdf_file.name}")

        pages = extract_pages_from_pdf(pdf_file)
        all_pages.extend(pages)

        for page in pages:
            page_status = page["page_status"]

            # Only run metric extraction on pages where text extraction worked.
            if page_status == "TEXT_EXTRACTED":
                metrics = extract_metrics_from_page(
                    text=page["text"],
                    source_file=page["source_file"],
                    page_number=page["page_number"],
                    extraction_method=page["extraction_method"],
                )

                extracted_metrics.extend(metrics)

                # If the page has text but no target metrics, send it to review.
                if not metrics:
                    review_items.append(
                        {
                            "source_file": page["source_file"],
                            "page_number": page["page_number"],
                            "reason": "NO_METRICS_FOUND",
                            "suggested_action": "Review page or expand metric synonyms",
                        }
                    )

            else:
                # Pages that need OCR, failed parsing, or have low text should not disappear silently.
                review_items.append(
                    {
                        "source_file": page["source_file"],
                        "page_number": page["page_number"],
                        "reason": page_status,
                        "suggested_action": "Review manually or add OCR fallback",
                    }
                )

    manifest_rows = []

    for page in all_pages:
        manifest_rows.append(
            {
                "source_file": page["source_file"],
                "page_number": page["page_number"],
                "page_status": page["page_status"],
                "text_length": page["text_length"],
                "extraction_method": page["extraction_method"],
                "error_message": page["error_message"],
            }
        )

    pd.DataFrame(manifest_rows).to_csv(
        OUTPUT_DIR / "processing_manifest.csv",
        index=False,
    )

    pd.DataFrame(extracted_metrics).to_csv(
        OUTPUT_DIR / "extracted_metrics.csv",
        index=False,
    )

    pd.DataFrame(review_items).to_csv(
        OUTPUT_DIR / "review_queue.csv",
        index=False,
    )

    print(f"Processed {len(pdf_files)} PDFs")
    print(f"Wrote {OUTPUT_DIR / 'processing_manifest.csv'}")
    print(f"Wrote {OUTPUT_DIR / 'extracted_metrics.csv'}")
    print(f"Wrote {OUTPUT_DIR / 'review_queue.csv'}")


if __name__ == "__main__":
    main()