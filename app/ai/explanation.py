"""Recommendation explanations (M4, T33).

Explains results produced by the engine (M3). This module never selects,
ranks or scores vehicles: it only fills the ``explanation`` text field.
When AI is disabled or fails, a deterministic TR/EN template is used.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Collection
from typing import Any, Literal

from pydantic import BaseModel

from app.ai.cache import ResponseCache, get_default_cache, make_cache_key
from app.ai.prompts.recommendation import (
    BATCH_PROMPT_VERSION,
    BATCH_SYSTEM_INSTRUCTION,
    PROMPT_VERSION,
    SYSTEM_INSTRUCTION,
    build_batch_prompt,
    build_recommendation_prompt,
)
from app.ai.provider import LLMError, LLMProvider, get_provider
from app.ai.safeguards import MAX_PROMPT_CHARS, find_unsupported_numbers
from app.schemas.recommendation import RecommendationItem, RecommendationResult

logger = logging.getLogger(__name__)

Language = Literal["tr", "en"]
SUPPORTED_LANGUAGES = ("tr", "en")
DEFAULT_LANGUAGE: Language = "tr"

MAX_EXPLANATION_CHARS = 600

CRITERION_LABELS: dict[str, dict[str, str]] = {
    "tr": {
        "fuel_economy": "yakıt ekonomisi",
        "interior_space": "iç hacim",
        "performance": "performans",
        "budget_fit": "bütçe uyumu",
        "safety": "güvenlik",
    },
    "en": {
        "fuel_economy": "fuel economy",
        "interior_space": "interior space",
        "performance": "performance",
        "budget_fit": "budget fit",
        "safety": "safety",
    },
}


class Explanation(BaseModel):
    """Explanation text plus the method that produced it."""

    text: str
    method: Literal["ai", "template"]


def normalize_language(language: str | None) -> Language:
    """Map any input to a supported language code (default: Turkish)."""
    code = (language or "").strip().lower()[:2]
    return code if code in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE  # type: ignore[return-value]


def ignored_criteria(weights: dict[str, int]) -> frozenset[str]:
    """Criteria the user marked "not important" (weight 0).

    When every weight is 0 the engine scores all criteria equally, so none is ignored.
    """
    if not any(weights.values()):
        return frozenset()
    return frozenset(name for name, weight in weights.items() if weight == 0)


def _used_scores(item: RecommendationItem, ignored: Collection[str]) -> dict[str, float]:
    """Sub-scores that count: not missing (NFR-04) and not "not important"."""
    breakdown = item.score_breakdown.model_dump(exclude_none=True)
    return {name: value for name, value in breakdown.items() if name not in ignored}


def _top_criteria(
    item: RecommendationItem, count: int = 2, ignored: Collection[str] = ()
) -> list[tuple[str, float]]:
    """Highest sub-scores among the criteria that count for this user."""
    scores = _used_scores(item, ignored)
    # Sort by score desc, then by name so ties are deterministic.
    ranked = sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))
    return ranked[:count]


def build_template_explanation(
    item: RecommendationItem, language: str = "tr", ignored: Collection[str] = ()
) -> str:
    """Deterministic explanation that only uses values from ``item``."""
    lang = normalize_language(language)
    labels = CRITERION_LABELS[lang]
    name = f"{item.brand} {item.model}"
    top = _top_criteria(item, ignored=ignored)
    top_text = (" ve " if lang == "tr" else " and ").join(
        f"{labels.get(key, key)} ({value:.0f}/100)" for key, value in top
    )

    if lang == "tr":
        parts = [f"{name}, {item.score:.0f}/100 puanla {item.rank}. sırada."]
        if top_text:
            parts.append(f"En güçlü yönleri: {top_text}.")
        if item.strengths:
            parts.append(f"Öne çıkan: {item.strengths[0]}.")
        if item.weaknesses:
            parts.append(f"Dikkat: {item.weaknesses[0]}.")
    else:
        parts = [f"{name} ranks #{item.rank} with a score of {item.score:.0f}/100."]
        if top_text:
            parts.append(f"Its strongest areas are {top_text}.")
        if item.strengths:
            parts.append(f"Highlight: {item.strengths[0]}.")
        if item.weaknesses:
            parts.append(f"Watch out: {item.weaknesses[0]}.")
    return " ".join(parts)


def format_number(value: float | int, language: str, decimals: int = 1) -> str:
    """Number as the UI shows it: "76,4" / "2.219.668" (tr), "76.4" / "2,219,668" (en)."""
    text = f"{value:,.{decimals}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if language == "tr":
        text = text.translate(str.maketrans({",": ".", ".": ","}))
    return text


def recommendation_facts(
    item: RecommendationItem, language: str = "tr", ignored: Collection[str] = ()
) -> dict:
    """The only data sent to the model: values already computed by M3/M1.

    Numbers are formatted for ``language`` exactly as the result card shows
    them ("76,4", "2.219.668 TL"), so the text and the card never disagree.
    """
    lang = normalize_language(language)
    labels = CRITERION_LABELS[lang]
    facts = {
        "rank": item.rank,
        "brand": item.brand,
        "model": item.model,
        "variant": item.variant,
        "year": item.year,
        "body_type": item.body_type,
        "fuel_type": item.fuel_type,
        "transmission": item.transmission,
        "price": f"{format_number(item.price_try, lang, 0)} TL",
        "score": f"{format_number(item.score, lang)}/100",
        "score_breakdown": {
            name: f"{format_number(value, lang)}/100" for name, value in _used_scores(item, ignored).items()
        },
        "strengths": item.strengths,
        "weaknesses": item.weaknesses,
    }
    if ignored:
        facts["not_important_to_user"] = [labels[n] for n in labels if n in ignored]
    return facts


# A decimal written with the other language's separator: "57,1" in English or
# "76.4" in Turkish (thousand groups such as "1.500" or "1,500" have 3 digits).
_FOREIGN_DECIMAL = {
    "tr": (re.compile(r"(?<![\d.,])(\d+)\.(\d{1,2})(?![\d.,])"), r"\1,\2"),
    "en": (re.compile(r"(?<![\d.,])(\d+),(\d{1,2})(?![\d.,])"), r"\1.\2"),
}


def _localize_decimals(text: str, language: str, variant: str = "") -> str:
    """Use ``language``'s decimal separator, except in the car's name ("2.0 TSI")."""
    pattern, replacement = _FOREIGN_DECIMAL[normalize_language(language)]
    in_name = {m.group() for m in pattern.finditer(variant)}
    return pattern.sub(lambda m: m.group() if m.group() in in_name else m.expand(replacement), text)


def _clean_ai_text(
    raw: str, max_chars: int = MAX_EXPLANATION_CHARS, facts: Any = None, language: str = "tr"
) -> str | None:
    """Validate AI output: non-empty, length limit, no invented numbers (T35).

    Decimal separators are normalized to ``language``; text with escape
    sequences such as "\\u00eb" is rejected, so the template is used instead.
    """
    text = " ".join(raw.split())
    if not text or len(text) > max_chars or "\\" in text:
        return None
    variant = facts.get("variant", "") if isinstance(facts, dict) else ""
    text = _localize_decimals(text, language, variant)
    if facts is not None:
        unsupported = find_unsupported_numbers(text, facts)
        if unsupported:
            # Log only how many numbers were rejected, not the text itself.
            logger.info("AI text rejected: %d unsupported number(s).", len(unsupported))
            return None
    return text


def explain_recommendation(
    item: RecommendationItem,
    language: str = "tr",
    provider: LLMProvider | None = None,
    cache: ResponseCache | None = None,
    ignored: Collection[str] = (),
) -> Explanation:
    """Explain one recommendation; falls back to the template on any AI issue.

    ``ignored`` names the criteria the user marked "not important"; they are not
    given as reasons.
    """
    lang = normalize_language(language)
    facts = recommendation_facts(item, lang, ignored)
    return generate_or_fallback(
        provider or get_provider(),
        operation="recommendation_explanation",
        prompt_version=PROMPT_VERSION,
        language=lang,
        prompt=build_recommendation_prompt(facts, lang),
        system_instruction=SYSTEM_INSTRUCTION,
        fallback_text=build_template_explanation(item, lang, ignored),
        facts=facts,
        cache=cache,
    )


def generate_or_fallback(
    provider: LLMProvider,
    *,
    operation: str,
    prompt_version: str,
    language: str,
    prompt: str,
    system_instruction: str,
    fallback_text: str,
    facts: Any = None,
    max_chars: int = MAX_EXPLANATION_CHARS,
    cache: ResponseCache | None = None,
) -> Explanation:
    """Ask the provider for text; return ``fallback_text`` on any AI issue.

    Validated AI answers are cached; fallbacks are never cached.
    """
    if not provider.is_available:
        return Explanation(text=fallback_text, method="template")
    if len(prompt) > MAX_PROMPT_CHARS:
        logger.info("Prompt too long for AI (%d chars), using template.", len(prompt))
        return Explanation(text=fallback_text, method="template")

    cache = cache if cache is not None else get_default_cache()
    key = make_cache_key(
        operation=operation,
        prompt_version=prompt_version,
        language=language,
        provider=provider.name,
        model=str(getattr(provider, "model", "")),
        system_instruction=system_instruction,
        prompt=prompt,
    )

    def ask_model() -> str | None:
        try:
            raw = provider.generate(prompt, system_instruction=system_instruction)
        except LLMError as exc:
            logger.info("AI explanation unavailable, using template: %s", exc)
            return None
        text = _clean_ai_text(raw, max_chars, facts, language)
        if text is None:
            logger.info("AI explanation rejected by validation, using template.")
        return text

    text = cache.get_or_create(key, ask_model)
    if text is None:
        return Explanation(text=fallback_text, method="template")
    return Explanation(text=text, method="ai")


def _clean_batch_reply(raw: str, cars: list[dict[str, Any]], language: str) -> dict[str, str]:
    """Accepted texts by rank; each one is checked against its own car's facts only."""
    try:
        # Tolerate a code fence around the object.
        data = json.loads(raw[raw.find("{") : raw.rfind("}") + 1])
    except (ValueError, RecursionError):
        return {}
    if not isinstance(data, dict):
        return {}
    models = {car["model"] for car in cars}
    texts: dict[str, str] = {}
    for car in cars:
        rank, reply = str(car["rank"]), data.get(str(car["rank"]))
        text = _clean_ai_text(reply, facts=car, language=language) if isinstance(reply, str) else None
        if text is None:
            continue
        # Texts of two cars may be swapped: another car's name without this one's.
        if car["model"] not in text and any(name in text for name in models):
            continue
        texts[rank] = text
    return texts


def _batch_texts(
    cars: list[dict[str, Any]],
    language: str,
    provider: LLMProvider,
    cache: ResponseCache | None,
) -> dict[str, str]:
    """AI explanations of all ``cars`` by rank, from a single model call."""
    prompt = build_batch_prompt(cars, language)
    if len(prompt) > MAX_PROMPT_CHARS:
        logger.info("Prompt too long for AI (%d chars), using templates.", len(prompt))
        return {}
    cache = cache if cache is not None else get_default_cache()
    key = make_cache_key(
        operation="recommendation_explanations",
        prompt_version=BATCH_PROMPT_VERSION,
        language=language,
        provider=provider.name,
        model=str(getattr(provider, "model", "")),
        system_instruction=BATCH_SYSTEM_INSTRUCTION,
        prompt=prompt,
    )

    def ask_model() -> str | None:
        try:
            raw = provider.generate(
                prompt, system_instruction=BATCH_SYSTEM_INSTRUCTION, json_output=True
            )
        except LLMError as exc:
            logger.info("AI explanations unavailable, using templates: %s", exc)
            return None
        texts = _clean_batch_reply(raw, cars, language)
        logger.info("AI explanations accepted: %d of %d.", len(texts), len(cars))
        return json.dumps(texts, ensure_ascii=False) if texts else None

    answer = cache.get_or_create(key, ask_model)
    return json.loads(answer) if answer else {}


def explain_recommendations(
    result: RecommendationResult,
    language: str = "tr",
    provider: LLMProvider | None = None,
    cache: ResponseCache | None = None,
) -> RecommendationResult:
    """Return a copy of ``result`` with every ``explanation`` filled in.

    All cars are explained by one model call, so a search costs one request of the
    quota. A car whose text is missing or invalid gets its template. Only the
    ``explanation`` field changes; order, scores and all other fields are kept
    exactly as produced by the engine.
    """
    provider = provider or get_provider()
    lang = normalize_language(language)
    ignored = ignored_criteria(result.weights_used)
    recommendations = result.recommendations

    texts: dict[str, str] = {}
    if provider.is_available and recommendations:
        cars = [recommendation_facts(item, lang, ignored) for item in recommendations]
        texts = _batch_texts(cars, lang, provider, cache)

    items = [
        item.model_copy(
            update={
                "explanation": texts.get(str(item.rank))
                or build_template_explanation(item, lang, ignored)
            }
        )
        for item in recommendations
    ]
    return result.model_copy(update={"recommendations": items})
