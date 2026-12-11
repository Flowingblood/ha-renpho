"""Constants for the Renpho integration."""

from dataclasses import dataclass

DOMAIN = "renpho"
DEFAULT_SCAN_INTERVAL_HOURS = 1


@dataclass(frozen=True)
class Metric:
    """A numeric measurement returned by the Renpho scale API."""

    key: str
    api_key: str
    name: str
    unit: str | None = None
    unit_class: str | None = None


METRICS = (
    Metric("weight", "weight", "Weight", "kg", "mass"),
    Metric("bmi", "bmi", "BMI", "kg/m²"),
    Metric("body_fat", "bodyfat", "Body fat", "%"),
    Metric("body_water", "water", "Body water", "%"),
    Metric("muscle_mass", "muscle", "Muscle mass", "%"),
    Metric("bone_mass", "bone", "Bone mass", "kg", "mass"),
    Metric("bmr", "bmr", "Basal metabolic rate", "kcal/day"),
    Metric("visceral_fat", "visfat", "Visceral fat"),
    Metric("body_age", "bodyage", "Body age", "years"),
    Metric("protein", "protein", "Protein", "%"),
    Metric("subcutaneous_fat", "subfat", "Subcutaneous fat", "%"),
    Metric("lean_body_mass", "sinew", "Lean body mass", "kg", "mass"),
    Metric("fat_free_mass", "fatFreeWeight", "Fat-free mass", "kg", "mass"),
    Metric("heart_rate", "heartRate", "Heart rate", "bpm"),
)
