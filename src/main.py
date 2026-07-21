from datetime import date
from pathlib import Path

import pandas as pd

from pdf_reader import extract_pages_from_pdf
from extractor import extract_metrics_from_page


PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_DIR = PROJECT_ROOT / "data" / "landing"
OUTPUT_DIR = PROJECT_ROOT / "outputs"


def write_csv_if_rows(rows: list, output_path: Path) -> None:
    """
    Write a CSV only when there are rows.
    This avoids creating empty files when nothing was processed.
    """
    if not rows:
        return

    output_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(output_path, index=False)
    print(f"Wrote {output_path}")


def main() -> None:
    files = sorted(INPUT_DIR.glob("*.pdf"))

    if not files:
        print(f"No PDFs found in: {INPUT_DIR}")
        return

    run_date = date.today().isoformat()
    run_output_dir = OUTPUT_DIR / f"run_date={run_date}"

    processing_records = []
    metric_records = []
    review_records = []

    for pdf_file in files:
        print(f"Processing: {pdf_file.name}")

        pages = extract_pages_from_pdf(pdf_file)

        for page in pages:
            processing_records.append(
                {
                    "source_file": page["source_file"],
                    "page_number": page["page_number"],
                    "page_status": page["page_status"],
                    "text_length": page["text_length"],
                    "error_message": page["error_message"]
                }
            )

            if page["page_status"] == "TEXT_EXTRACTED":
                metrics = extract_metrics_from_page(
                    text=page["text"],
                    source_file=page["source_file"],
                    page_number=page["page_number"]
                )

                metric_records.extend(metrics)

                if not metrics:
                    review_records.append(
                        {
                            "source_file": page["source_file"],
                            "page_number": page["page_number"],
                            "reason": "NO_METRICS_FOUND",
                            "suggested_action": "Review page or expand metric synonyms",
                        }
                    )

            else:
                review_records.append(
                    {
                        "source_file": page["source_file"],
                        "page_number": page["page_number"],
                        "reason": page["page_status"],
                        "suggested_action": "Review manually or add OCR fallback",
                    }
                )

    write_csv_if_rows(
        processing_records,
        run_output_dir / "processed_records.csv",
    )

    write_csv_if_rows(
        metric_records,
        run_output_dir / "metrics_extracted.csv",
    )

    write_csv_if_rows(
        review_records,
        run_output_dir / "review_queue.csv",
    )

    print(f"Processed {len(files)} PDFs")
    print(f"Output folder: {run_output_dir}")


if __name__ == "__main__":
    main()