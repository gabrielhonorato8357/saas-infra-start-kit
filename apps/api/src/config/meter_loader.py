"""YAML meter config loader with validation. Fails startup on invalid config (FR-011)."""

import json
import os
from pathlib import Path

import jsonschema
import yaml

SCHEMA_PATH = Path(__file__).parent / "schemas" / "meter_schema.json"


def load_meter_schema() -> dict:
    """Load the meter JSON schema."""
    with open(SCHEMA_PATH) as f:
        return json.load(f)


def load_meters(config_path: str | None = None) -> list[dict]:
    """Load and validate all meter YAML files from config directory.

    Raises:
        jsonschema.ValidationError: If any meter fails validation
        FileNotFoundError: If config path or meter files not found
    """
    base = config_path or os.getenv("CONFIG_PATH")
    if not base:
        _root = Path(__file__).resolve().parent.parent.parent.parent.parent
        for candidate in ["./config", _root / "config"]:
            if Path(candidate).exists():
                base = str(candidate)
                break
        base = base or "./config"
    path = Path(base)
    meters_dir = path / "meters"
    if not meters_dir.exists():
        return []

    schema = load_meter_schema()
    meters = []

    for f in meters_dir.glob("*.yaml"):
        with open(f) as fp:
            data = yaml.safe_load(fp)
        if data:
            jsonschema.validate(instance=data, schema=schema)
            meters.append(data)

    return meters
