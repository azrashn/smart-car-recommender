"""HTTP routes for M2 (Preference Input)."""

from __future__ import annotations

from fastapi import APIRouter

from app.ai.extraction import TextPreferenceRequest, extract_text_preferences
from app.preferences.follow_up import with_follow_up
from app.preferences.form_parser import normalize_preference
from app.preferences.rule_parser import apply_text_rules
from app.schemas.preference import Preference, TextExtractionResult

router = APIRouter(prefix="/api/preferences", tags=["preferences"])


@router.post("/form", response_model=Preference)
def submit_form(preference: Preference) -> Preference:
    """Validate a completed survey form and return the normalised ``Preference``."""
    return normalize_preference(preference)


@router.post("/text", response_model=TextExtractionResult)
def submit_text(request: TextPreferenceRequest) -> TextExtractionResult:
    """Extract a ``PreferenceDraft`` from free text (T32, logic in ``app/ai``).

    Uses the AI layer when it is enabled and its output passes validation,
    otherwise M2's rule parser; ``method`` tells which one was used.
    Explicit statements in the text are enforced on either result, and
    ``follow_up_questions`` is added for both paths.
    """
    result = extract_text_preferences(request.text, request.language)
    return with_follow_up(apply_text_rules(request.text, result))
