"""Follow-up question suggestions for missing preference fields (T14, FR-05).

``build_follow_up_questions`` looks at a ``PreferenceDraft`` and proposes up to
``MAX_QUESTIONS`` extra questions, in a fixed priority order, for fields the
text left empty (``None`` or ``[]``). ``with_follow_up`` attaches them to a
``TextExtractionResult``; it works for both the AI and the rule path.

The ``"any"`` option value means "no preference": the frontend sends ``null``
(single-value fields) or ``[]`` (list fields) for it.
"""

from __future__ import annotations

from typing import Literal

from app.schemas.preference import (
    BodyType,
    FollowUpOption,
    FollowUpQuestion,
    FuelType,
    PreferenceDraft,
    TextExtractionResult,
    UsageType,
)

MAX_QUESTIONS = 3
ANY_VALUE = "any"

_ANY = FollowUpOption(value=ANY_VALUE, label_tr="Fark etmez", label_en="No preference")


def _opts(pairs: list[tuple[str, str, str]]) -> list[FollowUpOption]:
    return [FollowUpOption(value=v, label_tr=tr, label_en=en) for v, tr, en in pairs] + [_ANY]


# (field, input_type, question_tr, question_en, options) in priority order.
_SPECS: list[tuple[str, str, str, str, list[FollowUpOption]]] = [
    (
        "budget_max_try",
        "number",
        "Maksimum bütçeniz nedir (TL)?",
        "What is your maximum budget (TL)?",
        [],
    ),
    (
        "usage_type",
        "choice",
        "Aracı çoğunlukla nasıl kullanacaksınız?",
        "How will you mainly use the car?",
        _opts(
            [
                (UsageType.city.value, "Şehir içi", "City"),
                (UsageType.highway.value, "Uzun yol", "Highway"),
                (UsageType.mixed.value, "Karma", "Mixed"),
                (UsageType.family.value, "Aile", "Family"),
            ]
        ),
    ),
    (
        "transmission",
        "choice",
        "Vites tipi tercihiniz var mı?",
        "Do you have a transmission preference?",
        _opts([("manual", "Manuel", "Manual"), ("automatic", "Otomatik", "Automatic")]),
    ),
    (
        "fuel_types",
        "multi_choice",
        "Yakıt tipi tercihiniz var mı?",
        "Do you have a fuel type preference?",
        _opts(
            [
                (FuelType.petrol.value, "Benzin", "Petrol"),
                (FuelType.diesel.value, "Dizel", "Diesel"),
                (FuelType.hybrid.value, "Hibrit", "Hybrid"),
                (FuelType.electric.value, "Elektrik", "Electric"),
            ]
        ),
    ),
    (
        "body_types",
        "multi_choice",
        "Hangi kasa tipini tercih edersiniz?",
        "Which body type do you prefer?",
        _opts(
            [
                (BodyType.hatchback.value, "Hatchback", "Hatchback"),
                (BodyType.sedan.value, "Sedan", "Sedan"),
                (BodyType.suv.value, "SUV", "SUV"),
                (BodyType.wagon.value, "Station wagon", "Station wagon"),
                (BodyType.mpv.value, "MPV", "MPV"),
            ]
        ),
    ),
    (
        "annual_km",
        "number",
        "Yılda yaklaşık kaç km yapıyorsunuz?",
        "Roughly how many km do you drive per year?",
        [],
    ),
]


def build_follow_up_questions(
    draft: PreferenceDraft, language: Literal["tr", "en"] | None = None
) -> list[FollowUpQuestion]:
    """Return up to 3 questions for empty fields of ``draft``, by priority.

    ``question`` is in ``language`` (default: ``draft.language``); both
    ``question_tr`` and ``question_en`` are always filled.
    """
    lang = language or draft.language
    questions: list[FollowUpQuestion] = []
    for field, input_type, q_tr, q_en, options in _SPECS:
        value = getattr(draft, field)
        if value is not None and value != []:
            continue
        if field == "budget_max_try" and draft.budget_unlimited:
            continue
        questions.append(
            FollowUpQuestion(
                field=field,
                question=q_en if lang == "en" else q_tr,
                question_tr=q_tr,
                question_en=q_en,
                input_type=input_type,
                options=[o.model_copy() for o in options],
            )
        )
        if len(questions) == MAX_QUESTIONS:
            break
    return questions


def with_follow_up(result: TextExtractionResult) -> TextExtractionResult:
    """Return a copy of ``result`` with ``follow_up_questions`` filled (idempotent).

    The language comes from ``result.preference.language``.
    """
    questions = build_follow_up_questions(result.preference, result.preference.language)
    return result.model_copy(update={"follow_up_questions": questions})
