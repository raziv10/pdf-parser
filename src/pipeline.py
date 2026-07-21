from pathlib import Path
from pdf_reader import extract_pages_from_pdf
from extractor import extract_metrics_from_page


def find_pdf_files(input_dir: Path) -> list:
    """
    Find all lowercase .pdf files in the landing folder.
    """
    files = []

    if not input_dir.exists():
        return files

    for file_path in input_dir.iterdir():
        if file_path.is_file() and file_path.suffix == ".pdf":
            files.append(file_path)

    return files


def build_processing_record(page: dict) -> dict:
    """
    Build one page-level processing record.
    """
    return {
        "source_file": page["source_file"],
        "page_number": page["page_number"],
        "page_status": page["page_status"],
        "text_length": page["text_length"],
        "error_message": page["error_message"],
    }


def build_review_record(page: dict, reason: str, suggested_action: str) -> dict:
    """
    Build one review record for pages that need manual inspection.
    """
    return {
        "source_file": page["source_file"],
        "page_number": page["page_number"],
        "reason": reason,
        "suggested_action": suggested_action,
    }


def process_pdf_file(pdf_file: Path) -> tuple:
    """
    Process one PDF file and return:
    1. processing records
    2. metric records
    3. review records
    """
    processing_records = []
    metric_records = []
    review_records = []

    print(f"Processing: {pdf_file.name}")

    pages = extract_pages_from_pdf(pdf_file)

    for page in pages:
        processing_records.append(build_processing_record(page))

        if page["page_status"] == "TEXT_EXTRACTED":
            metrics = extract_metrics_from_page(
                text=page["text"],
                source_file=page["source_file"],
                page_number=page["page_number"],
            )

            metric_records.extend(metrics)

            if not metrics:
                review_records.append(
                    build_review_record(
                        page=page,
                        reason="NO_METRICS_FOUND",
                        suggested_action="Review page or expand metric patterns",
                    )
                )

        else:
            review_records.append(
                build_review_record(
                    page=page,
                    reason=page["page_status"],
                    suggested_action="Review manually or add OCR fallback",
                )
            )

    return processing_records, metric_records, review_records


def process_pdf_files(files: list) -> tuple:
    """
    Process all PDF files and return combined records.
    """
    all_processing_records = []
    all_metric_records = []
    all_review_records = []

    for pdf_file in files:
        processing_records, metric_records, review_records = process_pdf_file(pdf_file)

        all_processing_records.extend(processing_records)
        all_metric_records.extend(metric_records)
        all_review_records.extend(review_records)

    return all_processing_records, all_metric_records, all_review_records