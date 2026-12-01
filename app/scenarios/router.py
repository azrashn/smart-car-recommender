"""POST /api/scenarios (T50) and GET /api/scenarios/break-even (T53), M6."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.scenarios.breakeven import VehiclesNotFoundError, break_even_for_ids
from app.scenarios.schemas import BreakEvenResult, ScenarioRequest, ScenarioResponse
from app.scenarios.service import DEFAULT_ANNUAL_KM, run_scenario

router = APIRouter(prefix="/api", tags=["scenarios"])


@router.post(
    "/scenarios",
    response_model=ScenarioResponse,
    summary="Re-rank recommendations with annual km, fuel price and priority overrides",
)
def post_scenarios(request: ScenarioRequest) -> ScenarioResponse:
    """Run the base preference and the overridden scenario, and report rank changes."""
    return run_scenario(request)


@router.get(
    "/scenarios/break-even",
    response_model=BreakEvenResult,
    summary="After how many km does the pricier of two cars pay back through lower energy cost?",
)
def get_break_even(
    vehicle_a: int = Query(..., ge=1, description="ID of the first vehicle."),
    vehicle_b: int = Query(..., ge=1, description="ID of the second vehicle."),
    annual_km: int = Query(DEFAULT_ANNUAL_KM, ge=1_000, le=200_000),
    fuel_price_try: Optional[float] = Query(None, gt=0, le=1_000),
    electricity_price_try: Optional[float] = Query(None, gt=0, le=1_000),
) -> BreakEvenResult:
    """Energy cost only. Returns status ``never`` when the pricier car does not save energy cost."""
    if vehicle_a == vehicle_b:
        raise HTTPException(status_code=422, detail="vehicle_a and vehicle_b must be different.")
    try:
        return break_even_for_ids(
            vehicle_a, vehicle_b, annual_km, fuel_price_try, electricity_price_try
        )
    except VehiclesNotFoundError as exc:
        raise HTTPException(
            status_code=404, detail=f"Vehicles not found: {sorted(exc.missing_ids)}"
        ) from exc
