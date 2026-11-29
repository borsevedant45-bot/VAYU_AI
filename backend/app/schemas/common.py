"""Common Domain Types, Enums and Base Models"""

from enum import Enum
from pydantic import BaseModel, Field


class ProvenanceLabel(str, Enum):
    OBSERVED = "Observed"
    FORECAST = "Forecast"
    MODELLED = "Modelled"
    USER_REPORTED = "User-reported"
    VERIFIED = "Verified"


class PollutantType(str, Enum):
    PM2_5 = "PM2.5"
    PM10 = "PM10"
    NO2 = "NO2"
    SO2 = "SO2"
    CO = "CO"
    O3 = "O3"
    NH3 = "NH3"
    PB = "Pb"


class StandardUnit(str, Enum):
    UG_M3 = "µg/m³"
    MG_M3 = "mg/m³"
    AQI_INDEX = "AQI"
    PERCENT = "percent"
    UG_H_M3 = "µg·h/m³"
    VEHICLE_KM = "vehicle_km"
    KG_CO2E = "kg_CO2e"


class GeoCoordinates(BaseModel):
    latitude: float = Field(..., ge=-90.0, le=90.0, description="Latitude in decimal degrees")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="Longitude in decimal degrees")


class LocalityInfo(BaseModel):
    id: str
    name: str
    zone: str
    coordinates: GeoCoordinates
