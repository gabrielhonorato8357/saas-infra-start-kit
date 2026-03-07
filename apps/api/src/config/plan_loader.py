"""YAML plan config loader with JSON Schema validation. Fails startup on invalid config (FR-011)."""

import json
import os
import re
from pathlib import Path

import jsonschema
import yaml

# Schema path relative to this file
SCHEMA_PATH = Path(__file__).parent / "schemas" / "plan_schema.json"

# Safe filename: alphanumeric, underscore, hyphen
PLAN_ID_PATTERN = re.compile(r"^[a-z0-9_-]+$")


def _config_base(config_path: str | None = None) -> Path:
    """Return base config path."""
    base = config_path or os.getenv("CONFIG_PATH")
    if not base:
        _root = Path(__file__).resolve().parent.parent.parent.parent.parent
        for candidate in ["./config", _root / "config"]:
            if Path(candidate).exists():
                base = str(candidate)
                break
        base = base or "./config"
    return Path(base)


def load_plan_schema() -> dict:
    """Load the plan JSON schema."""
    with open(SCHEMA_PATH) as f:
        return json.load(f)


def _plans_dir(config_path: str | None = None) -> Path:
    """Return plans directory path."""
    return _config_base(config_path) / "plans"


def load_plans(config_path: str | None = None) -> list[dict]:
    """Load and validate all plan YAML files from config directory.

    Raises:
        jsonschema.ValidationError: If any plan fails validation
        FileNotFoundError: If config path or plan files not found
    """
    plans_dir = _plans_dir(config_path)
    if not plans_dir.exists():
        return []

    schema = load_plan_schema()
    plans = []

    for f in plans_dir.glob("*.yaml"):
        with open(f) as fp:
            data = yaml.safe_load(fp)
        if data:
            jsonschema.validate(instance=data, schema=schema)
            plans.append({"id": f.stem, **data})

    return plans


def get_plan_config(plan_id: str, config_path: str | None = None) -> dict | None:
    """Load a single plan config by id (filename stem). Returns None if not found."""
    if not PLAN_ID_PATTERN.match(plan_id):
        return None
    plans_dir = _plans_dir(config_path)
    path = plans_dir / f"{plan_id}.yaml"
    if not path.exists():
        return None
    with open(path) as f:
        data = yaml.safe_load(f)
    if not data:
        return None
    jsonschema.validate(instance=data, schema=load_plan_schema())
    return {"id": plan_id, **data}


def list_plan_ids(config_path: str | None = None) -> list[dict]:
    """List plan configs (id + name) from YAML files. Does not validate schema."""
    plans_dir = _plans_dir(config_path)
    if not plans_dir.exists():
        return []
    result = []
    for f in plans_dir.glob("*.yaml"):
        with open(f) as fp:
            data = yaml.safe_load(fp)
        if data:
            result.append({"id": f.stem, "name": data.get("name", f.stem)})
    return result


def save_plan(plan_id: str, data: dict, config_path: str | None = None) -> dict:
    """Save plan config to YAML. Validates against schema. Returns saved config."""
    if not PLAN_ID_PATTERN.match(plan_id):
        raise ValueError("Invalid plan_id: must be alphanumeric, underscore, hyphen")
    schema = load_plan_schema()
    jsonschema.validate(instance=data, schema=schema)
    plans_dir = _plans_dir(config_path)
    plans_dir.mkdir(parents=True, exist_ok=True)
    path = plans_dir / f"{plan_id}.yaml"
    with open(path, "w") as f:
        yaml.dump(data, f, default_flow_style=False, sort_keys=False, allow_unicode=True)
    return {"id": plan_id, **data}


def delete_plan(plan_id: str, config_path: str | None = None) -> bool:
    """Delete plan YAML file. Returns True if deleted."""
    if not PLAN_ID_PATTERN.match(plan_id):
        return False
    plans_dir = _plans_dir(config_path)
    path = plans_dir / f"{plan_id}.yaml"
    if path.exists():
        path.unlink()
        return True
    return False
