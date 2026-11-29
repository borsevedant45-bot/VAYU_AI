"""Read-only access to versioned claim, source, action, and policy registries."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


_DATA_ROOT = Path(__file__).resolve().parents[3] / "data"
CLAIMS_CONFIG_PATH = _DATA_ROOT / "claims_config.json"
OPTIMIZER_CONFIG_PATH = _DATA_ROOT / "optimizer_config.json"
SOURCE_REGISTRY_PATH = _DATA_ROOT / "source_registry.json"
ACTION_LIBRARY_PATH = _DATA_ROOT / "action_library.json"
POLICY_REGISTRY_PATH = _DATA_ROOT / "policy_registry.json"


def load_json_object(path: Path) -> dict[str, Any]:
    """Load a repository-owned JSON object, rejecting unexpected top-level data."""
    with path.open(encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError(f"{path.name} must contain a JSON object")
    return value
