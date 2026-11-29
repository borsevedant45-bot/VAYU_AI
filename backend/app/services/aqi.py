"""Deterministic implementation of CPCB's published National AQI table."""

from math import floor

from backend.app.schemas.aqi import AQIObservation, AQIStatus, NationalAQIResult, PollutantSubindex


METHODOLOGY_SOURCE = "https://www.cpcb.nic.in/displaypdf.php?id=bmF0aW9uYWwtYWlyLXF1YWxpdHktaW5kZXgvQWJvdXRfQVFJLnBkZg"
METHODOLOGY_VERSION = "CPCB About National Air Quality Index; checked 2026-11-24"
COMPLETENESS_SOURCE = "https://www.cpcb.nic.in/displaypdf.php?id=bmF0aW9uYWwtYWlyLXF1YWxpdHktaW5kZXgvSG93X0FRSV9DYWxjdWxhdGVkLnBkZg%3D%3D"
MINIMUM_HOURLY_OBSERVATIONS = 16
MINIMUM_POLLUTANTS = 3
PM_REQUIRED = frozenset({"PM2.5", "PM10"})

# Concentration bands and AQI bands as printed in the CPCB table. Values on
# printed breakpoints are used as anchors; interpolation is linear within each
# listed band. The table's inclusive rounded edges overlap in a few places;
# the listed order assigns an overlap to the more severe band.
BREAKPOINTS: dict[str, tuple[tuple[float, float | None, float, float], ...]] = {
    "PM10": ((0, 50, 0, 50), (51, 100, 51, 100), (101, 250, 101, 200), (251, 350, 201, 300), (351, 430, 301, 400), (430, None, 401, 500)),
    "PM2.5": ((0, 30, 0, 50), (31, 60, 51, 100), (61, 90, 101, 200), (91, 120, 201, 300), (121, 250, 301, 400), (250, None, 401, 500)),
    "NO2": ((0, 40, 0, 50), (41, 80, 51, 100), (81, 180, 101, 200), (181, 280, 201, 300), (281, 400, 301, 400), (400, None, 401, 500)),
    "O3": ((0, 50, 0, 50), (51, 100, 51, 100), (101, 168, 101, 200), (169, 208, 201, 300), (209, 748, 301, 400), (748, None, 401, 500)),
    "CO": ((0, 1, 0, 50), (1.1, 2, 51, 100), (2.1, 10, 101, 200), (10, 17, 201, 300), (17, 34, 301, 400), (34, None, 401, 500)),
    "SO2": ((0, 40, 0, 50), (41, 80, 51, 100), (81, 380, 101, 200), (381, 800, 201, 300), (801, 1600, 301, 400), (1600, None, 401, 500)),
    "NH3": ((0, 200, 0, 50), (201, 400, 51, 100), (401, 800, 101, 200), (801, 1200, 201, 300), (1200, 1800, 301, 400), (1800, None, 401, 500)),
    "Pb": ((0, 0.5, 0, 50), (0.5, 1, 51, 100), (1.1, 2, 101, 200), (2.1, 3, 201, 300), (3.1, 3.5, 301, 400), (3.5, None, 401, 500)),
}


def convert_to_cpcb_unit(pollutant: str, value: float, unit: str) -> tuple[float, str]:
    """Convert only CO µg/m³ to CPCB's mg/m³; reject other unit conversions."""
    if pollutant == "CO":
        if unit == "mg/m³":
            return value, unit
        if unit == "µg/m³":
            return value / 1000, "mg/m³"
    elif unit == "µg/m³":
        return value, unit
    raise ValueError(f"Unsupported unit {unit!r} for {pollutant}")


def _subindex(pollutant: str, concentration: float) -> int | None:
    bands = BREAKPOINTS[pollutant]
    # Reversed iteration assigns a printed shared boundary to the more severe
    # band (for example CPCB lists PM2.5 250 in both Very Poor and Severe).
    for low_conc, high_conc, low_index, high_index in reversed(bands):
        if concentration >= low_conc and (high_conc is None or concentration <= high_conc):
            if high_conc is None:
                # The published Severe range has no upper concentration
                # breakpoint, so an exact numeric sub-index cannot be derived.
                return None
            raw = low_index + ((high_index - low_index) * (concentration - low_conc) / (high_conc - low_conc))
            return max(0, min(500, floor(raw + 0.5)))
    return None


def _category(aqi: int) -> str:
    if aqi <= 50:
        return "Good"
    if aqi <= 100:
        return "Satisfactory"
    if aqi <= 200:
        return "Moderately polluted"
    if aqi <= 300:
        return "Poor"
    if aqi <= 400:
        return "Very Poor"
    return "Severe"


def calculate_national_aqi(observation: AQIObservation) -> NationalAQIResult:
    """Calculate pollutant sub-indices and an overall AQI only when CPCB gates pass."""
    subindices: dict[str, PollutantSubindex] = {}
    reasons: list[str] = []
    for reading in observation.pollutants:
        if reading.valid_hour_count < MINIMUM_HOURLY_OBSERVATIONS:
            reasons.append(f"{reading.pollutant}: {reading.valid_hour_count} valid hourly observations; CPCB requires at least 16.")
            continue
        value, unit = convert_to_cpcb_unit(reading.pollutant, reading.value, reading.unit)
        index = _subindex(reading.pollutant, value)
        if index is None:
            if any(low <= value and high is None for low, high, _, _ in BREAKPOINTS[reading.pollutant]):
                reasons.append(f"{reading.pollutant}: CPCB's Severe concentration band is open-ended, so its numeric sub-index is unavailable.")
            else:
                reasons.append(f"{reading.pollutant}: concentration falls in a gap in the published rounded breakpoint ranges.")
            continue
        subindices[reading.pollutant] = PollutantSubindex(
            concentration=value, unit=unit, averaging_period=reading.averaging_period,
            valid_hour_count=reading.valid_hour_count, subindex=index, source_id=reading.source_id,
            station_id=reading.station_id, window_end=reading.window_end,
        )

    has_minimum_pollutants = len(subindices) >= MINIMUM_POLLUTANTS
    has_particulate = bool(PM_REQUIRED.intersection(subindices))
    if not has_minimum_pollutants:
        reasons.append("Overall AQI requires at least three valid pollutant sub-indices.")
    if not has_particulate:
        reasons.append("Overall AQI requires a valid PM2.5 or PM10 sub-index.")
    if has_minimum_pollutants and has_particulate:
        worst_name, worst = max(subindices.items(), key=lambda item: item[1].subindex)
        overall = worst.subindex
        return NationalAQIResult(status=AQIStatus.COMPLETE, overall_aqi=overall, category=_category(overall),
            dominant_pollutant=worst_name, pollutant_subindices=subindices, reasons=reasons,
            methodology_source=METHODOLOGY_SOURCE, methodology_version=METHODOLOGY_VERSION)
    return NationalAQIResult(status=AQIStatus.PARTIAL if subindices else AQIStatus.UNAVAILABLE,
        pollutant_subindices=subindices, reasons=reasons, methodology_source=METHODOLOGY_SOURCE,
        methodology_version=METHODOLOGY_VERSION)
