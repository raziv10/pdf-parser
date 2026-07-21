import re


def normalize_metric_value(raw_value: str) -> dict:
    """
    Normalize values like:
    $2,750 -> 2750
    (500) -> -500
    8% -> 8
    """
    raw = raw_value.strip()

    currency = None
    unit = None

    if "$" in raw:
        currency = "USD"
    elif "€" in raw:
        currency = "EUR"
    elif "£" in raw:
        currency = "GBP"

    if "%" in raw:
        unit = "%"
    else:
        unit = "dollars" if currency else None

    cleaned = raw.replace("$", "").replace("€", "").replace("£", "")
    cleaned = cleaned.replace(",", "").replace("%", "")
    cleaned = cleaned.strip()

    is_negative = cleaned.startswith("(") and cleaned.endswith(")")
    cleaned = cleaned.replace("(", "").replace(")", "")

    cleaned = re.sub(r"[^\d.\-]", "", cleaned)

    try:
        value = float(cleaned)
        if is_negative:
            value = -value
    except ValueError:
        value = None

    return {
        "metric_value": value,
        "unit": unit,
        "currency": currency,
    }