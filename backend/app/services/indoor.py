"""Evidence-gated indoor estimation helpers."""

import json
from pathlib import Path

from backend.app.schemas.exposure import ConcentrationProfile, ExposureStatus
from backend.app.schemas.indoor import IndoorEstimateResult, IndoorScenarioContext, IndoorScenarioRegistry


def scale_concentration_range(
    concentration: tuple[float, float, float], factor: tuple[float, float, float],
) -> tuple[float, float, float]:
    """Propagate ordered nonnegative scenario bounds by nonnegative factors."""
    if len(concentration) != 3 or len(factor) != 3:
        raise ValueError("concentration and factor must each contain low, central, high")
    if any(value < 0 for value in concentration + factor):
        raise ValueError("concentrations and factors must be nonnegative")
    if not concentration[0] <= concentration[1] <= concentration[2]:
        raise ValueError("concentration values must be ordered")
    if not factor[0] <= factor[1] <= factor[2]:
        raise ValueError("factor values must be ordered")
    return tuple(concentration[i] * factor[i] for i in range(3))


def estimate_level1_indoor(
    outdoor: ConcentrationProfile,
    scenario_id: str,
    context: IndoorScenarioContext,
    registry: IndoorScenarioRegistry,
) -> IndoorEstimateResult:
    """Only estimate when a reviewed, applicable registry factor is available."""
    if context.has_indoor_source and not context.co_safety_checked:
        return IndoorEstimateResult(status=ExposureStatus.UNAVAILABLE, reasons=[
            "CO and combustion safety must be assessed before indoor estimation or reduced-ventilation actions",
        ])
    if context.has_indoor_source and "combustion" not in scenario_id:
        return IndoorEstimateResult(status=ExposureStatus.UNAVAILABLE, reasons=[
            "combustion or indoor source is present; a clean-home factor is inapplicable",
        ])
    scenario = registry.scenarios.get(scenario_id)
    if registry.status.value != "available" or scenario is None:
        return IndoorEstimateResult(status=ExposureStatus.UNAVAILABLE, reasons=[
            f"no reviewed factor evidence is available for scenario {scenario_id}",
        ])
    if (scenario.indoor_source_present != context.has_indoor_source
            or scenario.windows_closed is not None and scenario.windows_closed != context.windows_closed
            or scenario.purifier_active is not None and scenario.purifier_active != context.purifier_active):
        return IndoorEstimateResult(status=ExposureStatus.UNAVAILABLE, reasons=[
            "registered factor scenario does not match household indoor-source and operating conditions",
        ])
    source_path = Path(__file__).resolve().parents[3] / "data" / "source_registry.json"
    with source_path.open(encoding="utf-8") as handle:
        source_registry = json.load(handle)
    eligible_sources = {
        row["source_id"] for row in source_registry.get("sources", [])
        if row.get("review_status") in {"source-checked", "expert-reviewed"}
        and row.get("indoor_factor_eligible") is True
    }
    if not set(scenario.evidence_source_ids).issubset(eligible_sources):
        return IndoorEstimateResult(status=ExposureStatus.UNAVAILABLE, reasons=[
            f"factor evidence references are not source-checked for scenario {scenario_id}",
        ])
    values = scale_concentration_range((outdoor.low, outdoor.central, outdoor.high), scenario.factor)
    indoor = outdoor.model_copy(update={
        "low": values[0], "central": values[1], "high": values[2],
        "source_ids": sorted(set(outdoor.source_ids + scenario.evidence_source_ids)),
        "provenance": "modelled",
        "assumption_id": f"indoor-scenario:{registry.registry_version}:{scenario_id}",
    })
    return IndoorEstimateResult(status=ExposureStatus.COMPLETE, concentration=indoor, reasons=[])
