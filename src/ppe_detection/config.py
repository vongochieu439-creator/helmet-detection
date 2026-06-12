from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Union

import yaml


DEFAULT_CONFIG_PATH = Path("configs/app.yaml")


def load_config(path: Union[str, Path] = DEFAULT_CONFIG_PATH) -> Dict[str, Any]:
    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as file:
        data = yaml.safe_load(file) or {}

    return data


def ensure_output_dirs(config: Dict[str, Any]) -> None:
    output = config.get("output", {})
    for key in ("captures_dir",):
        value = output.get(key)
        if value:
            Path(value).mkdir(parents=True, exist_ok=True)

    events_log = output.get("events_log")
    if events_log:
        Path(events_log).parent.mkdir(parents=True, exist_ok=True)
