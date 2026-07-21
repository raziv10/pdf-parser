from pathlib import Path
import yaml


def load_metric_config(config_path: str = "config/metrics.yaml") -> dict:
    """
    Load business metrics from YAML file.
        Input: YAML file path
        Output: Dictionary of metrics
    """
    path = Path(config_path)

    if not path.exists():
        raise FileNotFoundError(f"Metric config not found: {config_path}")

    with path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    return config.get("metrics", {})