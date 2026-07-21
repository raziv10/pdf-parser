import extractor


def test_split_line_arr_extraction():
    sample_page_text = """
    ConstructIQ
    Metric
    Q2 2025
    Q1 2025
    Contracted ARR
    $18.6M
    $17.1M
    """

    results = extractor.extract_metrics_from_page(text=sample_page_text,source_file="Test_File.pdf",page_number=1)

    extracted_values = []

    for row in results:
        metric_name = row["metric_name"]
        period = row["period"]
        metric_value = row["metric_value"]
        extracted_values.append((metric_name, period, metric_value))

    assert ("ARR", "Q2 2025", 18.6) in extracted_values
    assert ("ARR", "Q1 2025", 17.1) in extracted_values


def test_value_only_line_detection():
    assert extractor.is_value_only_line("$16.9M")
    assert extractor.is_value_only_line("73%")
    assert extractor.is_value_only_line("($0.55M)")

    assert not extractor.is_value_only_line("Cash Balance includes $6.2M")
    assert not extractor.is_value_only_line("(1)")