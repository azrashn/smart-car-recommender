"""Request/response schemas for ``POST /api/scenarios`` (T50).

The request wraps a base ``Preference`` plus optional what-if overrides. The
response mirrors ``RecommendationResult`` and adds rank-change information so the
UI can show "before / after" (T52).
"""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field

from app.schemas.preference import Preference, Priority
from app.schemas.recommendation import ConflictReport, RecommendationItem


class PriorityOverrides(BaseModel):
    """Partial priority override: keys that are ``None`` keep the base preference value."""

    model_config = {"extra": "forbid"}

    fuel_economy: Optional[Priority] = None
    interior_space: Optional[Priority] = None
    performance: Optional[Priority] = None
    budget_fit: Optional[Priority] = None
    safety: Optional[Priority] = None


class ScenarioOverrides(BaseModel):
    """What-if values. Every field is optional; an empty object reproduces the base run."""

    model_config = {"extra": "forbid"}

    annual_km: Optional[int] = Field(
        None, ge=1_000, le=200_000, description="Annual mileage used for the cost estimate."
    )
    fuel_price_try: Optional[float] = Field(
        None,
        gt=0,
        le=1_000,
        description=(
            "Petrol price in TRY per litre. Hybrid cars use it as-is, diesel keeps its "
            "default ratio to petrol."
        ),
    )
    electricity_price_try: Optional[float] = Field(
        None, gt=0, le=1_000, description="Electricity price in TRY per kWh (electric cars)."
    )
    priorities: Optional[PriorityOverrides] = Field(
        None, description="Partial priority override; unset keys keep the base value."
    )


class ScenarioRequest(BaseModel):
    model_config = {"extra": "forbid"}

    preference: Preference
    overrides: ScenarioOverrides = Field(default_factory=ScenarioOverrides)


class ScenarioItem(RecommendationItem):
    """A recommendation item with its position in the base (no overrides) run."""

    base_rank: Optional[int] = Field(
        None,
        description="Rank in the base run; null if the vehicle was not in the base top 5.",
    )
    rank_change: Optional[int] = Field(
        None,
        description="base_rank - rank. Positive = moved up, negative = moved down, "
        "null if base_rank is unknown.",
    )


class ScenarioResult(BaseModel):
    status: Literal["success"] = "success"
    total_matches: int
    recommendations: List[ScenarioItem]
    applied_filters: Dict[str, Any] = Field(default_factory=dict)
    weights_used: Dict[str, int] = Field(default_factory=dict)
    annual_km_used: int
    fuel_price_try_used: float
    diesel_price_try_used: float
    electricity_price_try_used: float


# Response union for the endpoint (no matches -> same ConflictReport as /api/recommendations).
ScenarioResponse = ScenarioResult | ConflictReport


# --- Break-even km between two vehicles (T53) ----------------------------------------
class BreakEvenVehicle(BaseModel):
    """One of the two compared vehicles, with its energy cost per km."""

    id: int
    brand: str
    model: str
    variant: str
    fuel_type: str
    price_try: int
    energy_cost_per_km_try: Optional[float] = Field(
        None, description="Energy cost per km (TRY); null if consumption data is missing."
    )


class BreakEvenResult(BaseModel):
    """Does the higher purchase price of one car pay back through lower energy cost?

    Energy cost only: insurance, tax, maintenance, resale value and financing are not included.
    """

    status: Literal["ok", "never", "no_price_difference", "missing_consumption"] = Field(
        description=(
            "ok = pays back after break_even_km; never = the more expensive car does not save "
            "energy cost; no_price_difference = same price; missing_consumption = cannot be "
            "calculated (never estimated)."
        )
    )
    vehicle_a: BreakEvenVehicle
    vehicle_b: BreakEvenVehicle
    pricier_vehicle_id: Optional[int] = Field(
        None, description="ID of the vehicle with the higher price; null if prices are equal."
    )
    price_difference_try: int
    saving_per_km_try: Optional[float] = Field(
        None,
        description="Energy cost the pricier car saves per km (negative = it costs more to run).",
    )
    break_even_km: Optional[int] = Field(
        None, description="Km after which the extra price is paid back."
    )
    break_even_years: Optional[float] = Field(None, description="break_even_km / annual_km_used.")
    annual_km_used: int
    fuel_price_try_used: float
    diesel_price_try_used: float
    electricity_price_try_used: float
