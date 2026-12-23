"""Conflict explanations (M4, T34).

Explains a ``ConflictReport`` produced by the engine (M3). Which constraints
conflict and how many vehicles a relaxation unlocks are always taken from the
report (computed by M3, T24); this module never recomputes them.
"""

from __future__ import annotations

from typing import Any

from app.ai.cache import ResponseCache
from app.ai.explanation import (
    Explanation,
    generate_or_fallback,
    normalize_language,
)
from app.ai.prompts.conflict import (
    PROMPT_VERSION,
    SYSTEM_INSTRUCTION,
    build_conflict_prompt,
)
from app.ai.provider import LLMProvider, get_provider
from app.schemas.recommendation import ConflictReport

MAX_CONFLICT_EXPLANATION_CHARS = 800
MAX_SUGGESTIONS_IN_TEXT = 3

# Constraint names used by the engine filters (app/engine/filters.py).
CONSTRAINT_LABELS: dict[str, dict[str, str]] = {
    "tr": {
        "budget_max": "maksimum bütçe",
        "budget_min": "minimum bütçe",
        "transmission": "vites tipi",
        "fuel_type": "yakıt tipi",
        "fuel_types": "yakıt tipi",
        "seats_min": "minimum koltuk sayısı",
        "body_type": "kasa tipi",
        "body_types": "kasa tipi",
    },
    "en": {
        "budget_max": "maximum budget",
        "budget_min": "minimum budget",
        "transmission": "transmission",
        "fuel_type": "fuel type",
        "fuel_types": "fuel type",
        "seats_min": "minimum seats",
        "body_type": "body type",
        "body_types": "body type",
    },
}

VALUE_LABELS: dict[str, dict[str, str]] = {
    "tr": {
        "petrol": "benzinli",
        "diesel": "dizel",
        "hybrid": "hibrit",
        "electric": "elektrikli",
        "manual": "manuel",
        "automatic": "otomatik",
        "hatchback": "hatchback",
        "sedan": "sedan",
        "suv": "SUV",
        "wagon": "station wagon",
        "mpv": "MPV",
        "any": "fark etmez",
    },
    "en": {
        "petrol": "petrol",
        "diesel": "diesel",
        "hybrid": "hybrid",
        "electric": "electric",
        "manual": "manual",
        "automatic": "automatic",
        "hatchback": "hatchback",
        "sedan": "sedan",
        "suv": "SUV",
        "wagon": "station wagon",
        "mpv": "MPV",
        "any": "any",
    },
}


def _constraint_label(name: str, lang: str) -> str:
    return CONSTRAINT_LABELS[lang].get(name, name)


def _format_value(value: Any, lang: str) -> str:
    """Human-readable value; numbers get TR/EN thousand separators."""
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, int):
        text = f"{value:,}"
        return text.replace(",", ".") if lang == "tr" else text
    if isinstance(value, float):
        return _format_value(int(value), lang) if value.is_integer() else str(value)
    if isinstance(value, (list, tuple, set)):
        return ", ".join(_format_value(item, lang) for item in value)
    text = str(value)
    return VALUE_LABELS[lang].get(text.lower(), text)


def _removes_constraint(value: Any) -> bool:
    """True when M3 suggests dropping the constraint (e.g. ``"any"``)."""
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip().lower() in {"", "any"}
    return isinstance(value, (list, tuple, set)) and not value


def _suggestion_value(constraint: str, value: Any, lang: str) -> str:
    text = _format_value(value, lang)
    return f"{text} TL" if constraint in ("budget_max", "budget_min") else text


def _join(items: list[str], lang: str) -> str:
    if len(items) <= 1:
        return "".join(items)
    last_sep = " ve " if lang == "tr" else " and "
    return ", ".join(items[:-1]) + last_sep + items[-1]


def build_conflict_template(report: ConflictReport, language: str = "tr") -> str:
    """Deterministic explanation built only from fields of ``report``."""
    lang = normalize_language(language)
    constraints = _join(
        [_constraint_label(name, lang) for name in report.conflicting_constraints], lang
    )
    suggestions = report.suggestions[:MAX_SUGGESTIONS_IN_TEXT]

    if lang == "tr":
        parts = ["Seçtiğiniz kriterlerin tamamına uyan araç bulunamadı."]
        if constraints:
            parts.append(f"Sonucu engelleyen kriterler: {constraints}.")
        for s in suggestions:
            label = _constraint_label(s.constraint, lang).capitalize()
            current = _suggestion_value(s.constraint, s.current_value, lang)
            unlocked = f"{s.additional_matches_unlocked} araç daha uygun hale gelir."
            if _removes_constraint(s.suggested_value):
                parts.append(f"{label} kısıtı ({current}) kaldırılırsa {unlocked}")
            else:
                suggested = _suggestion_value(s.constraint, s.suggested_value, lang)
                parts.append(f"{label} {current} yerine {suggested} olursa {unlocked}")
        if not suggestions:
            parts.append("Kriterlerinizden birini esnetmeyi deneyebilirsiniz.")
    else:
        parts = ["No vehicle matches all of your criteria."]
        if constraints:
            parts.append(f"The blocking criteria are: {constraints}.")
        for s in suggestions:
            count = s.additional_matches_unlocked
            noun = "vehicle" if count == 1 else "vehicles"
            label = _constraint_label(s.constraint, lang)
            current = _suggestion_value(s.constraint, s.current_value, lang)
            if _removes_constraint(s.suggested_value):
                parts.append(
                    f"Removing the {label} constraint ({current}) would unlock {count} more {noun}."
                )
            else:
                suggested = _suggestion_value(s.constraint, s.suggested_value, lang)
                parts.append(
                    f"Changing {label} from {current} to {suggested} would unlock "
                    f"{count} more {noun}."
                )
        if not suggestions:
            parts.append("Try relaxing one of your criteria.")
    return " ".join(parts)


def conflict_facts(report: ConflictReport, language: str = "tr") -> dict:
    """The only data sent to the model: values already computed by M3.

    Labels and values are localized and formatted exactly as in the template
    ("1.740.000 TL", "vites tipi"), so the model never sees raw keys such as
    ``budget_max`` or ``"any"`` and cannot print them.
    """
    lang = normalize_language(language)
    suggestions = []
    for s in report.suggestions[:MAX_SUGGESTIONS_IN_TEXT]:
        item = {
            "constraint": _constraint_label(s.constraint, lang),
            "current_value": _suggestion_value(s.constraint, s.current_value, lang),
            "remove_constraint": _removes_constraint(s.suggested_value),
            "additional_matches_unlocked": s.additional_matches_unlocked,
        }
        if not item["remove_constraint"]:
            item["suggested_value"] = _suggestion_value(s.constraint, s.suggested_value, lang)
        suggestions.append(item)
    return {
        "conflicting_constraints": [
            _constraint_label(name, lang) for name in report.conflicting_constraints
        ],
        "suggestions": suggestions,
    }


def explain_conflict(
    report: ConflictReport,
    language: str = "tr",
    provider: LLMProvider | None = None,
    cache: ResponseCache | None = None,
) -> Explanation:
    """Explain a conflict report; falls back to the template on any AI issue."""
    lang = normalize_language(language)
    facts = conflict_facts(report, lang)
    return generate_or_fallback(
        provider or get_provider(),
        operation="conflict_explanation",
        prompt_version=PROMPT_VERSION,
        language=lang,
        prompt=build_conflict_prompt(facts, lang),
        system_instruction=SYSTEM_INSTRUCTION,
        fallback_text=build_conflict_template(report, lang),
        facts=facts,
        max_chars=MAX_CONFLICT_EXPLANATION_CHARS,
        cache=cache,
    )


def explain_conflict_report(
    report: ConflictReport,
    language: str = "tr",
    provider: LLMProvider | None = None,
    cache: ResponseCache | None = None,
) -> ConflictReport:
    """Return a copy of ``report`` with only ``explanation`` filled in."""
    explanation = explain_conflict(report, language, provider, cache)
    return report.model_copy(update={"explanation": explanation.text})
