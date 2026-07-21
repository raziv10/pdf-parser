from normalize import normalize_metric_value

def test_normalize_basic_values():
    revenue = normalize_metric_value("$14.8M")
    margin = normalize_metric_value("67%")
    burn = normalize_metric_value("($0.82M)")
    headcount = normalize_metric_value("3,180")
    

    assert revenue["metric_value"] == 14.8
    assert revenue["currency"] == "USD"

    assert margin["metric_value"] == 67.0
    assert margin["unit"] == "%"

    assert burn["metric_value"] == -0.82
    assert burn["currency"] == "USD"

    assert headcount["metric_value"] == 3180.0