import re
from typing import Optional, Tuple

from config_loader import load_metric_config
from normalize import normalize_metric_value


VALUE_PATTERN = re.compile(
    r"[$€£]?\s*\(?\s*-?\d[\d,]*(?:\.\d+)?\s*\)?\s*(?:%|mm|MM|m|M|k|K|b|B)?"
)


def clean_line(line: str) -> str:
    return " ".join(line.strip().split())


def extract_value_from_lines(
    lines: list,
    current_index: int,
    label: str,
) -> Tuple[Optional[str], str]:
    """
    Try to find a value:
    1. On the same line after the label
    2. On the next 2 lines
    """
    current_line = lines[current_index]
    label_pos = current_line.lower().find(label.lower())

    # First try: value on the same line after the label.
    if label_pos >= 0:
        after_label = current_line[label_pos + len(label):]
        same_line_match = VALUE_PATTERN.search(after_label)

        if same_line_match:
            return same_line_match.group().strip(), current_line

    # Second try: value on the next 2 lines.
    lookahead_lines = lines[current_index + 1: current_index + 3]

    for next_line in lookahead_lines:
        next_line_clean = clean_line(next_line)
        next_line_match = VALUE_PATTERN.search(next_line_clean)

        if next_line_match:
            evidence = f"{current_line} {next_line_clean}"
            return next_line_match.group().strip(), evidence

    return None, current_line


def extract_metrics_from_page(
    text: str,
    source_file: str,
    page_number: int,
    extraction_method: str,
) -> list:
    """
    Extract configured metrics from one page of text.
    """
    metrics_config = load_metric_config()
    results = []

    lines = [clean_line(line) for line in text.splitlines() if clean_line(line)]

    for line_index, line in enumerate(lines):
        lower_line = line.lower()

        for metric_name, metric_def in metrics_config.items():
            synonyms = metric_def.get("synonyms", [])
            display_name = metric_def.get("display_name", metric_name)

            for label in synonyms:
                label_lower = label.lower()

                if label_lower not in lower_line:
                    continue

                raw_value, evidence = extract_value_from_lines(
                    lines=lines,
                    current_index=line_index,
                    label=label,
                )

                if not raw_value:
                    continue

                normalized = normalize_metric_value(raw_value)

                confidence = 0.85

                # If value was found on a nearby line instead of the same line,
                # reduce confidence slightly.
                if raw_value not in line:
                    confidence -= 0.10

                # If normalization failed, reduce confidence.
                if normalized["metric_value"] is None:
                    confidence -= 0.25

                results.append(
                    {
                        "source_file": source_file,
                        "page_number": page_number,
                        "metric_name": metric_name,
                        "display_name": display_name,
                        "matched_label": label,
                        "raw_value": raw_value,
                        "metric_value": normalized["metric_value"],
                        "unit": normalized["unit"],
                        "currency": normalized["currency"],
                        "confidence": round(max(confidence, 0), 2),
                        "evidence_snippet": evidence[:300],
                        "extraction_method": extraction_method,
                        "status": "EXTRACTED",
                    }
                )

    return results