from datetime import date
from pathlib import Path

from pipeline import find_pdf_files, process_pdf_files
from output_writer import write_csv_if_rows


PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_DIR = PROJECT_ROOT / "data" / "landing"
OUTPUT_DIR = PROJECT_ROOT / "outputs"


def main() -> None:
    files = find_pdf_files(INPUT_DIR)

    if not files:
        print(f"No PDFs found in: {INPUT_DIR}")
        return

    current_date = date.today().isoformat()
    final_output_dir = OUTPUT_DIR / f"run_date={current_date}"

    processing_records, metric_records, review_records = process_pdf_files(files)

    write_csv_if_rows(
        processing_records,
        final_output_dir / "processed_records.csv",
    )

    write_csv_if_rows(
        metric_records,
        final_output_dir / "metrics_extracted.csv",
    )

    write_csv_if_rows(
        review_records,
        final_output_dir / "review_queue.csv",
    )

    print(f"Processed {len(files)} PDFs")
    print(f"Output folder: {final_output_dir}")


if __name__ == "__main__":
    main()
