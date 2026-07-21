import re
from typing import Optional, Tuple

from config_loader import load_metric_config
from normalize import normalize_metric_value


CUSTOM_LOOKUP = re.compile(
    r"""
    [$€£]?                 # optional currency symbol
    \s*                    # spaces
    \(?                    # optional opening parenthesis
    \s*                    # spaces after parenthesis
    -?                     # optional minus sign
    \d[\d,]*               # number with commas
    (?:\.\d+)?             # optional decimal part
    \s*                    # spaces
    \)?                    # optional closing parenthesis
    \s*                    # spaces before suffix
    (?:%|mm|MM|m|M|k|K|b|B)?  # optional suffix
    """,
    re.VERBOSE,
)


def clean_line(line: str) -> str:
    return " ".join(line.strip().split())


def extract_metrics_from_lines(lines: list,current_index: int,label: str) -> Tuple[Optional[str], str]:
    """
    Try to find a value:
    1. On the same line after the label
    2. On the next 2 lines
    """
    current_line = lines[current_index]
    labels = current_line.lower().find(label.lower())

    #If the metrics exists on the same line
    if labels >= 0:
        after_label = current_line[labels + len(label):]
        same_line_match = CUSTOM_LOOKUP.search(after_label)

        if same_line_match:
            return same_line_match.group().strip(), current_line

    #If the metrics exists on the second line
    next_lines = lines[current_index + 1: current_index + 2]

    for next_line in next_lines:
        next_line_clean = clean_line(next_line)
        next_line_match = CUSTOM_LOOKUP.search(next_line_clean)

        if next_line_match:
            result = f"{current_line} {next_line_clean}"
            return next_line_match.group().strip(), result

    return None, current_line


def extract_metrics_from_page(text: str,source_file: str,page_number: int) -> list:
    """
    Extract configured metrics from one page of text.
    """
    metrics_config = load_metric_config()
    results = []
    lines = []

    for line in text.splitlines():
        cleaned_line = clean_line(line)

        if not cleaned_line:
            continue

        lines.append(cleaned_line)

    for index, line in enumerate(lines):
        lower_line = line.lower()

        for metric_name, metric_def in metrics_config.items():
           
            patterns = metric_def.get("patterns", [])
            patterns=sorted(patterns,key=len,reverse=True)
            metric_name = metric_def.get("metric_name", metric_name)

            for label in patterns:
                label_lower = label.lower()

                if label_lower not in lower_line:
                    continue

                value, result = extract_metrics_from_lines(lines=lines,current_index=index,label=label)

                if not value:
                    continue

                transform_metrics = normalize_metric_value(value)

                confidence = 0.85

                # If value was found on a nearby line instead of the same line,
                # reduce confidence slightly.
                if value not in line:
                    confidence -= 0.10

                # If normalization failed, reduce confidence.
                if transform_metrics["metric_value"] is None:
                    confidence -= 0.25

                results.append(
                    {
                        "source_file": source_file,
                        "page_number": page_number,
                        "metric_name": metric_name,
                        "matched_label": label,
                        "value": value,
                        "metric_value": transform_metrics["metric_value"],
                        "unit": transform_metrics["unit"],
                        "currency": transform_metrics["currency"],
                        "confidence": round(max(confidence, 0), 2),
                        "result_snippet": result[:300],
                        "status": "EXTRACTED",
                    }
                )
                
                ## After successful find of the metrics stop it else it will result in duplicate
                ## Example: Sales_Revenue -> Sales, Revenue it will try to map these 2 as different fileds.
                ## With break it will stop in the first pattern match which is Sales_Revenue and skip Sales and Revenue.
                break

    return results