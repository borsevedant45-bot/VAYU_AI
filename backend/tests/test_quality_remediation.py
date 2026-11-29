"""Regression checks for targeted CQ-02 and CQ-03 quality findings."""

import ast
import json
from collections.abc import Iterator
from datetime import timezone
from pathlib import Path
from typing import Any, get_args, get_origin, get_type_hints

import pytest

from backend.app.core import config
from backend.app.core.config import Settings
from backend.app.integrations.service import LocalityRecord
from backend.app.schemas.air_quality import NormalizedForecast
from backend.app.schemas.optimizer import PlanningSlot
from backend.app.schemas.policy import PolicyRule
from backend.app.schemas.timeline import HouseholdProfile
from backend.app.services import optimizer, orchestration


def test_cors_origins_accept_json_and_comma_separated_configuration():
    json_settings = Settings.model_validate({
        "CORS_ORIGINS": '["https://app.example", "https://admin.example"]',
    })
    comma_settings = Settings.model_validate({
        "CORS_ORIGINS": "https://app.example, https://admin.example",
    })

    assert json_settings.CORS_ORIGINS == ["https://app.example", "https://admin.example"]
    assert comma_settings.CORS_ORIGINS == ["https://app.example", "https://admin.example"]


def test_cors_json_parser_does_not_swallow_unexpected_errors(monkeypatch):
    def unexpected_json_error(_value):
        raise RuntimeError("unexpected parser failure")

    monkeypatch.setattr(config.json, "loads", unexpected_json_error)

    with pytest.raises(RuntimeError, match="unexpected parser failure"):
        Settings.model_validate({"CORS_ORIGINS": '["https://app.example"]'})


def test_audited_service_boundaries_have_resolvable_type_hints():
    expected = (
        (orchestration.validate_profile, {"profile", "air_quality", "return"}),
        (orchestration.locality_context, {"locality", "return"}),
        (orchestration._requires_national_aqi, {"profile", "return"}),
        (orchestration._forecast_age_state, {"data", "now", "maximum_age_minutes", "return"}),
        (optimizer._timezone, {"name", "return"}),
        (optimizer._has_outdoor_exertion, {"profile", "return"}),
        (optimizer._slot_map, {"data", "return"}),
        (optimizer._policy_rejection, {"timeline", "request", "policy_rules", "return"}),
        (optimizer._make_candidates, {"timeline", "options", "resolution", "return"}),
    )

    for function, required_names in expected:
        hints = get_type_hints(function)
        assert required_names <= hints.keys(), function.__qualname__
        assert all(hints[name] is not Any for name in required_names)

    assert get_type_hints(orchestration.validate_profile)["profile"] is HouseholdProfile
    assert get_type_hints(orchestration.locality_context)["locality"] is LocalityRecord
    assert get_type_hints(orchestration._requires_national_aqi)["profile"] is HouseholdProfile
    assert get_type_hints(orchestration._forecast_age_state)["data"] is NormalizedForecast
    assert get_type_hints(optimizer._timezone)["return"] is timezone
    assert get_type_hints(optimizer._has_outdoor_exertion)["profile"] is HouseholdProfile
    slot_hints = get_type_hints(optimizer._slot_map)
    assert slot_hints["return"] == dict[int, PlanningSlot]
    assert get_type_hints(optimizer._policy_rejection)["policy_rules"] == list[PolicyRule]
    candidate_return = get_type_hints(optimizer._make_candidates)["return"]
    assert get_origin(candidate_return) is Iterator
    assert get_args(candidate_return)


def test_shared_optimizer_builders_are_imported_from_neutral_test_support():
    test_root = Path(__file__).resolve().parent
    for filename in ("test_claims.py", "test_planner.py"):
        source = (test_root / filename).read_text(encoding="utf-8")
        tree = ast.parse(source)
        imports = {
            node.module
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.module is not None
        }
        assert "backend.tests.support.optimizer_fixtures" in imports
        assert "backend.tests.test_optimizer" not in imports


def test_production_dependency_manifest_excludes_test_tools_and_matches_deployment():
    repository_root = Path(__file__).resolve().parents[2]
    runtime_requirements = (repository_root / "backend" / "requirements.txt").read_text(encoding="utf-8")
    runtime_input = (repository_root / "backend" / "requirements.in").read_text(encoding="utf-8")
    development_input = (repository_root / "backend" / "requirements-dev.in").read_text(encoding="utf-8")
    development_requirements = (repository_root / "backend" / "requirements-dev.txt").read_text(encoding="utf-8")
    deployment = json.loads((repository_root / "vercel.json").read_text(encoding="utf-8"))
    runtime_lines = {line.strip().lower() for line in runtime_requirements.splitlines() if line.strip()}
    runtime_input_lines = {line.strip().lower() for line in runtime_input.splitlines() if line.strip()}
    development_input_lines = {line.strip().lower() for line in development_input.splitlines() if line.strip()}
    development_lines = {line.strip().lower() for line in development_requirements.splitlines() if line.strip()}

    assert not any(line.startswith(("pytest", "pytest-asyncio")) for line in runtime_lines)
    assert not any(line.startswith(("pytest", "pytest-asyncio")) for line in runtime_input_lines)
    assert "-r requirements.in" in development_input_lines
    assert any(line.startswith("pytest>=") for line in development_input_lines)
    assert any(line.startswith("pytest-asyncio>=") for line in development_input_lines)
    assert any(line.startswith("pytest==") for line in development_lines)
    assert any(line.startswith("pytest-asyncio==") for line in development_lines)
    assert all("==" in line for line in runtime_lines if not line.startswith(("--", "#")))
    assert "--hash=sha256:" in runtime_requirements
    assert deployment["services"]["backend"]["installCommand"].endswith(
        "-r backend/requirements.txt"
    )

