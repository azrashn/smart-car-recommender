"""Natural-language -> PreferenceDraft extraction with an LLM (M4, T31).

``extract_preference`` returns a ``TextExtractionResult`` with ``method="ai"``,
or ``None`` whenever AI is off or its output cannot be trusted. ``None`` tells
the caller (POST /api/preferences/text, T32) to use M2's rule-based parser.
This module never reimplements that parser.

Validation steps for AI output:
1. Must be a single JSON object (code fences are tolerated).
2. Must pass ``PreferenceDraft`` validation (``extra="forbid"``: unknown keys
   or invalid enum values reject the whole answer).
3. Numeric fields (budget, km, seats) must be mentioned in the user's text;
   otherwise that single field is dropped and reported as missing.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError

from app.ai.cache import ResponseCache, get_default_cache, make_cache_key
from app.ai.explanation import normalize_language
from app.ai.prompts.extraction import (
    PROMPT_VERSION,
    SYSTEM_INSTRUCTION,
    build_extraction_prompt,
)
from app.ai.provider import LLMError, LLMProvider, get_provider
from app.ai.safeguards import MAX_USER_TEXT_CHARS, sanitize_user_text, wrap_untrusted
from app.preferences.rule_parser import detect_language, parse_preferences_text
from app.schemas.preference import PreferenceDraft, TextExtractionResult

logger = logging.getLogger(__name__)

OPERATION = "preference_extraction"

# Numeric fields that must be grounded in the user's text.
GROUNDED_NUMERIC_FIELDS = ("budget_max_try", "budget_min_try", "annual_km", "min_seats")

_MULTIPLIERS = {
    "bin": 1_000,
    "k": 1_000,
    "thousand": 1_000,
    "milyon": 1_000_000,
    "million": 1_000_000,
    "mn": 1_000_000,
    "m": 1_000_000,
}
# Word multipliers may carry Turkish suffixes ("1,5 milyona", "800 binlik",
# "2 milyonluk"); one/two-letter ones (k, m, mn) must stand alone so that
# "5 kişilik" or "2 metre" are not read as thousands/millions.
_AMOUNT_RE = re.compile(
    r"(\d+(?:[.,]\d+)*)\s*"
    r"(?:(milyon|million|thousand|bin)[a-zçğıöşü]*|(mn|k|m)(?![a-zçğıöşü]))?",
    re.IGNORECASE,
)
# Small numbers written as words ("yedi kişilik", "seven seats"). "bir"/"one"
# are left out: they usually mean "a" ("bir araba", "one car").
_NUMBER_WORDS = {
    "iki": 2,
    "üç": 3,
    "dört": 4,
    "beş": 5,
    "altı": 6,
    "yedi": 7,
    "sekiz": 8,
    "dokuz": 9,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
}
_NUMBER_WORD_RE = re.compile(
    r"(?<![a-zçğıöşü])(" + "|".join(_NUMBER_WORDS) + r")(?![a-zçğıöşü])", re.IGNORECASE
)
_CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


# --- Numeric grounding -------------------------------------------------------


def _token_values(token: str) -> set[float]:
    """TR/EN readings of a number token: "1,5" -> {1.5, 15}, "1.500.000" -> {1500000}."""
    parts = re.split(r"[.,]", token)
    values = {float("".join(parts))}
    if len(parts) == 2:
        values.add(float(f"{parts[0]}.{parts[1]}"))
    return values


def numbers_mentioned(text: str) -> set[int]:
    """All integer amounts the text can mean ("1,5 milyona", "20 bin", "yedi kişilik")."""
    # Python lower-cases "İ" to "i" + a combining dot, which would hide "MİLYON".
    text = text.replace("İ", "i")
    amounts: set[int] = set()
    for match in _AMOUNT_RE.finditer(text):
        unit = (match.group(2) or match.group(3) or "").lower()
        multiplier = _MULTIPLIERS.get(unit, 1)
        for value in _token_values(match.group(1)):
            amount = value * multiplier
            if amount.is_integer():
                amounts.add(int(amount))
    for match in _NUMBER_WORD_RE.finditer(text):
        amounts.add(_NUMBER_WORDS[match.group(1).lower()])
    return amounts


# --- Parsing and validation --------------------------------------------------


def _parse_json_object(raw: str) -> dict[str, Any] | None:
    text = _CODE_FENCE_RE.sub("", raw.strip())
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def _validate_draft(raw: str, user_text: str, language: str) -> PreferenceDraft | None:
    data = _parse_json_object(raw)
    if data is None:
        logger.info("AI extraction rejected: not a JSON object.")
        return None

    # Language comes from the request, never from the model.
    data.pop("language", None)

    # Drop numbers the user never wrote (the model must not invent them).
    mentioned = numbers_mentioned(user_text)
    for field in GROUNDED_NUMERIC_FIELDS:
        value = data.get(field)
        is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
        if is_number and int(value) not in mentioned:
            logger.info("AI extraction: dropped ungrounded %s.", field)
            data[field] = None

    try:
        return PreferenceDraft.model_validate({**data, "language": language})
    except ValidationError as exc:
        logger.info("AI extraction rejected by schema: %d error(s).", exc.error_count())
        return None


# --- Public API --------------------------------------------------------------


def extract_preference(
    text: str,
    language: str = "tr",
    provider: LLMProvider | None = None,
    cache: ResponseCache | None = None,
) -> TextExtractionResult | None:
    """Extract a ``PreferenceDraft`` with AI, or return ``None`` to use the rule parser.

    Raises ``InputTooLongError`` (a ``ValueError``) when ``text`` exceeds the
    contract limit; the endpoint should reject such input before calling this.
    """
    lang = normalize_language(language)
    clean_text = sanitize_user_text(text)
    provider = provider or get_provider()
    if not clean_text or not provider.is_available:
        return None

    prompt = build_extraction_prompt(wrap_untrusted(clean_text), lang)
    cache = cache if cache is not None else get_default_cache()
    key = make_cache_key(
        operation=OPERATION,
        prompt_version=PROMPT_VERSION,
        language=lang,
        provider=provider.name,
        model=str(getattr(provider, "model", "")),
        system_instruction=SYSTEM_INSTRUCTION,
        prompt=prompt,
    )

    cached = cache.get(key)
    if cached is not None:
        draft = PreferenceDraft.model_validate_json(cached)
    else:
        try:
            raw = provider.generate(prompt, system_instruction=SYSTEM_INSTRUCTION, json_output=True)
        except LLMError as exc:
            logger.info("AI extraction unavailable, using rule parser: %s", exc)
            return None
        draft = _validate_draft(raw, clean_text, lang)
        if draft is None:
            return None
        cache.set(key, draft.model_dump_json())

    return TextExtractionResult(
        preference=draft,
        # Same rule as M2's rule parser (T13), so both methods report alike.
        missing_fields=draft.missing_required_fields(),
        method="ai",
    )


# --- POST /api/preferences/text (T32) ----------------------------------------


class TextPreferenceRequest(BaseModel):
    """Request body of ``POST /api/preferences/text`` (api-contract.md §6)."""

    model_config = {"extra": "forbid"}

    text: str = Field(
        ...,
        min_length=1,
        max_length=MAX_USER_TEXT_CHARS,
        description="Free-text description in Turkish or English (1-2000 characters).",
    )
    language: Literal["tr", "en"] | None = Field(
        default=None,
        description=(
            "Interface language. When omitted it is detected from the text "
            "(M2's detect_language, which falls back to 'tr')."
        ),
    )


def extract_text_preferences(
    text: str,
    language: str | None = None,
    provider: LLMProvider | None = None,
    cache: ResponseCache | None = None,
) -> TextExtractionResult:
    """AI extraction when available and trusted, otherwise M2's rule parser (T13).

    Never raises for valid input: any AI problem falls back to
    ``parse_preferences_text`` and the result reports ``method="rule"``
    (api-contract R2: no 503). ``language`` from the request wins; without it
    the language is detected from the text with M2's ``detect_language``.
    """
    lang = normalize_language(language) if language else detect_language(text)

    ai_result = extract_preference(text, lang, provider, cache)
    if ai_result is not None:
        return ai_result

    rule_result = parse_preferences_text(text)
    draft = rule_result.preference.model_copy(update={"language": lang})
    return TextExtractionResult(
        preference=draft,
        missing_fields=rule_result.missing_fields,
        method="rule",
    )
