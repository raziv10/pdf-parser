import re
from typing import Optional, Tuple

from config_loader import load_metric_config
from normalize import normalize_metric_value

## Lookup to check the metrics in the table
CUSTOM_LOOKUP = re.compile(
    r"""
    \(?                    # optional opening parenthesis
    \s*
    -?                     # optional minus sign
    \s*
    [$€£]?                 # optional currency symbol
    \s*
    \d[\d,]*               # number with optional commas
    (?:\.\d+)?             # optional decimal part
    \s*
    (?:%|mm|m|k|b|million|billion|thousand)?  # optional suffix
    \s*
    \)?                    # optional closing parenthesis
    """,
    re.VERBOSE | re.IGNORECASE,
)

## Lookup to Skip if the metrics are present in the comment/remarks section
METRICS_ONLY_LOOKUP = re.compile(
    r"""
    ^\s*
    \(?
    \s*
    -?
    \s*
    [$€£]?
    \s*
    \d[\d,]*
    (?:\.\d+)?
    \s*
    (?:%|mm|m|k|b|million|billion|thousand)?
    \s*
    \)?
    \s*$
    """,
    re.VERBOSE | re.IGNORECASE,
)


PERIOD_LOOKUP = re.compile(
    r"""
    \bQ[1-4]\s+\d{4}\b
    |
    \bFY\s*\d{4}\b
    |
    \bquarter\s+ended\s+[A-Za-z]{3,9}\.?\s+\d{1,2},?\s+\d{4}\b
    |
    \b[A-Za-z]{3,9}\.?\s+\d{1,2},?\s+\d{4}\b
    |
    \b20\d{2}\b
    """,
    re.VERBOSE | re.IGNORECASE,
)


def clean_line(line: str) -> str:
    return " ".join(line.strip().split())


def extract_periods_from_header(line: str) -> list:
    """
    Extract period columns when the header is on one line.

    Example:
        Metric Q2 2025 Q1 2025
        KPI Q2 2025 Q1 2025
    """
    lower_line = line.lower()

    header_keywords = (
        "metric",
        "kpi",
        "item",
        "usage metric",
        "platform metric",
    )

    if not lower_line.startswith(header_keywords):
        return []

    return [period.strip() for period in PERIOD_LOOKUP.findall(line)]


def is_period_only_line(line: str) -> bool:
    return PERIOD_LOOKUP.fullmatch(line.strip()) is not None


def extract_periods_from_header_lines(lines: list,current_index: int) -> list:
    """
    Extract period columns when the PDF text splits the table header.

    Example:
        Metric
        Q2 2025
        Q1 2025
    """
    current_line = lines[current_index]
    period_headers = extract_periods_from_header(current_line)

    if period_headers:
        return period_headers

    lower_line = current_line.lower()

    header_keywords = (
        "metric",
        "kpi",
        "item",
        "usage metric",
        "platform metric",
    )

    if not lower_line.startswith(header_keywords):
        return []

    period_headers = []
    next_lines = lines[current_index + 1:]

    for next_line in next_lines:
        if is_period_only_line(next_line):
            period_headers.append(next_line.strip())
            continue

        break

    return period_headers


def extract_period_from_line(line: str) -> Optional[str]:
    """
    Extract page-level reporting period.
    """
    match = PERIOD_LOOKUP.search(line)

    if not match:
        return None

    return match.group().strip()


def extract_all_values(text: str) -> list:
    """
    Extract all values from a metric row.
    """
    values = []

    for match in CUSTOM_LOOKUP.finditer(text):
        value = match.group().strip()

        if value:
            values.append(value)

    return values


def is_value_only_line(line: str) -> bool:
    """
    True when a line is only a value, like:
        $16.9M
        73%
        78
        ($0.55M)
    """
    cleaned_line = line.strip()

    if re.fullmatch(r"\(\d+\)", cleaned_line):
        return False

    return METRICS_ONLY_LOOKUP.fullmatch(cleaned_line) is not None


def line_starts_with_pattern(line: str, label: str) -> bool:
    return line.lower().startswith(label.lower())


def is_table_like_row(line: str) -> bool:
    """
    Keep same-line extraction focused on short metric rows.
    """
    values = extract_all_values(line)

    if not values:
        return False

    word_count = len(line.split())

    if word_count > 12:
        return False

    return True


def extract_metrics_from_lines(lines: list,current_index: int,label: str,active_periods: list) -> Tuple[list, str]:
    """
    Find values when the PDF splits table cells across lines.

    Example:
        Contracted ARR
        $16.9M
        $15.2M
    """
    values = []
    result_lines = [lines[current_index]]

    expected_values = len(active_periods) if active_periods else 1
    next_lines = lines[current_index + 1: current_index + 1 + expected_values]

    for next_line in next_lines:
        next_line_clean = clean_line(next_line)

        if not is_value_only_line(next_line_clean):
            break

        next_values = extract_all_values(next_line_clean)

        if not next_values:
            break

        values.extend(next_values)
        result_lines.append(next_line_clean)

    result = " ".join(result_lines)

    return values, result


def extract_metrics_from_line(
    lines: list,
    current_index: int,
    active_periods: list,
    page_period: Optional[str],
    source_file: str,
    company_name: str,
    page_number: int,
    metrics_config: dict,
    seen_records: set,
) -> list:
    results = []
    line = lines[current_index]
    lower_line = line.lower()

    for metric_name, metric_def in metrics_config.items():
           
        patterns = metric_def.get("patterns", [])
        patterns=sorted(patterns,key=len,reverse=True)
        metric_name = metric_def.get("metric_name", metric_name)

        for label in patterns:
            label_lower = label.lower()

            if not line_starts_with_pattern(line, label):
                continue

            label_position = lower_line.find(label_lower)
            after_label = line[label_position + len(label):]

            values = extract_all_values(after_label)

            if values and is_table_like_row(line):
                result = line

                expected_values = len(active_periods) if active_periods else 1

                # Sometimes the PDF gives the first value on the metric line
                # and the remaining values on the next lines.
                if len(values) < expected_values:
                    missing_value_count = expected_values - len(values)
                    result_lines = [line]

                    next_lines = lines[current_index + 1: current_index + 1 + missing_value_count]

                    for next_line in next_lines:
                        next_line_clean = clean_line(next_line)

                        if not is_value_only_line(next_line_clean):
                            break

                        next_values = extract_all_values(next_line_clean)

                        if not next_values:
                            break

                        values.extend(next_values)
                        result_lines.append(next_line_clean)

                    result = " ".join(result_lines)

            else:
                values, result = extract_metrics_from_lines(
                    lines=lines,
                    current_index=current_index,
                    label=label,
                    active_periods=active_periods,
                )

            if not values:
                continue

            periods_to_use = active_periods

            if not periods_to_use and page_period:
                periods_to_use = [page_period]

            if not periods_to_use:
                periods_to_use = [None]

            values_to_use = values[:len(periods_to_use)]

            for period, value in zip(periods_to_use, values_to_use):
                transform_metrics = normalize_metric_value(value)

                confidence = 0.90

                if transform_metrics["metric_value"] is None:
                    confidence -= 0.25

                record_key = (
                    source_file,
                    page_number,
                    period,
                    metric_name,
                    transform_metrics["metric_value"],
                )

                if record_key in seen_records:
                    continue

                seen_records.add(record_key)

                results.append(
                    {
                        "source_file": source_file,
                        "company_name": company_name,
                        "page_number": page_number,
                        "period": period,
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


def extract_metrics_from_page(text: str,source_file: str,page_number: int) -> list:
    """
    Extract configured metrics from one page of text.

    Strategy:
        1. Detect reporting period.
        2. Detect table periods from headers.
        3. Extract same-line rows when available.
        4. If labels and values are split, read value-only lines after the label.
    """
    metrics_config = load_metric_config()
    results = []
    lines = []
    active_periods = []
    page_period = None
    seen_records = set()

    for line in text.splitlines():
        cleaned_line = clean_line(line)

        if not cleaned_line:
            continue

        lines.append(cleaned_line)

    company_name = lines[0] if lines else ""

    for index, line in enumerate(lines):
        lower_line = line.lower()

        if (lower_line.startswith("period") or lower_line.startswith("period ended") or lower_line.startswith("quarter ended")):
            page_period = extract_period_from_line(line)

        period_headers = extract_periods_from_header_lines(lines=lines,current_index=index)

        if period_headers:
            active_periods = period_headers
            continue

        if is_period_only_line(line):
            continue

        metrics = extract_metrics_from_line(
            lines=lines,
            current_index=index,
            active_periods=active_periods,
            page_period=page_period,
            source_file=source_file,
            company_name=company_name,
            page_number=page_number,
            metrics_config=metrics_config,
            seen_records=seen_records,
        )

        results.extend(metrics)

    return results
