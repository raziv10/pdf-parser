from pathlib import Path
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "metrics.yaml"

def load_metric_config(config_path: str = None) -> dict:
    """
    Load business metrics from YAML file.
        Input: Default YAML file path
        Output: Dictionary of metrics
    """
    if config_path is None:
        config_path = DEFAULT_CONFIG_PATH

    path = Path(config_path)

    if not path.exists():
        raise FileNotFoundError(f"Metric config not found: {config_path}")

    with path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    return config.get("metrics", {})