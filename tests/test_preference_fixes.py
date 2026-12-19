"""M2 fixes from the test report: one section per item."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.config import STATIC_DIR
from app.schemas.preference import Preference, Priority, ScoringPriorities, priority_weight

# ---------------------------------------------------------------------------
# 1. "Not important" priority (weight 0)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("level", "weight"), [("none", 0), ("low", 1), ("medium", 2), ("high", 3)]
)
def test_priority_weights(level, weight):
    assert priority_weight(Priority(level)) == weight


def test_none_priority_is_accepted_and_old_values_still_work():
    pref = Preference(
        budget_max_try=1_000_000,
        priorities={"safety": "none", "performance": "high", "budget_fit": "low"},
    )
    assert pref.priorities.weights() == {
        "fuel_economy": 2,
        "interior_space": 2,
        "performance": 3,
        "budget_fit": 1,
        "safety": 0,
    }


def test_survey_offers_not_important_for_every_criterion():
    html = (Path(STATIC_DIR) / "survey.html").read_text(encoding="utf-8")
    assert html.count('data-value="none"') == len(ScoringPriorities.model_fields)
