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
   otherwise that single field is dropped and reported as missing. The same goes for
   a value that is not a whole number (``NaN``, ``true``, "about 2 million").

``extract_text_preferences`` then fills a budget the model missed, and replaces a fuel,
body or usage value that contradicts the text, with what M2's parser read.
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
from app.preferences.rule_parser import detect_language, normalize_text, parse_preferences_text
from app.schemas.preference import PreferenceDraft, TextExtractionResult, UsageType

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
    "mil": 1_000_000,
    "mn": 1_000_000,
    "m": 1_000_000,
}
_NUMBER = r"(\d+(?:[.,]\d+)*)"
# Word multipliers may carry Turkish suffixes ("1,5 milyona", "800 binlik",
# "2 milyonluk"); short ones (k, m, mn, mil) must stand alone so that
# "5 kişilik", "2 metre" or "2 mile" are not read as thousands/millions.
_UNIT = r"(?:(milyon|million|thousand|bin)[a-zçğıöşü]*|(mil|mn|k|m)(?![a-zçğıöşü]))"
_AMOUNT_RE = re.compile(_NUMBER + r"\s*" + _UNIT + "?", re.IGNORECASE)
# A shared unit in a range: "1 and 1.5 million", "1-1,5 milyon", "1 ile 2 milyon".
_RANGE_RE = re.compile(
    _NUMBER + r"\s*(?:-|–|and|to|or|ile|ila|veya)\s*" + _NUMBER + r"\s*" + _UNIT,
    re.IGNORECASE,
)
_MILLION_THOUSAND_RE = re.compile(
    r"(?<![\d.,])(\d{1,3})\s*(?:milyon|million)\s+(\d{1,3})\s*(?:bin|thousand)", re.IGNORECASE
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
# Values for spelled-out amounts ("bir buçuk milyon", "yüz elli bin",
# "one and a half million", "a hundred thousand").
_WORD_VALUES = {
    **_NUMBER_WORDS,
    "bir": 1,
    "one": 1,
    "on": 10,
    "yirmi": 20,
    "otuz": 30,
    "kırk": 40,
    "elli": 50,
    "altmış": 60,
    "yetmiş": 70,
    "seksen": 80,
    "doksan": 90,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "fifteen": 15,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}
_HUNDREDS = {"yüz", "hundred"}
_HALVES = {"buçuk", "half"}
_CONNECTORS = {"and", "a"}
_MULTIPLIER_WORD_RE = re.compile(r"(milyon|million|thousand|bin)[a-zçğıöşü]*$|mil$|mn$")
_WORD_RE = re.compile(r"[a-zçğıöşü]+")
_CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


# --- Numeric grounding -------------------------------------------------------


def _token_values(token: str) -> set[float]:
    """TR/EN readings of a number token: "1,5" -> {1.5, 15}, "1.500.000" -> {1500000}."""
    parts = re.split(r"[.,]", token)
    values = {float("".join(parts))}
    if len(parts) == 2:
        values.add(float(f"{parts[0]}.{parts[1]}"))
    return values


def _word_run_value(words: list[str]) -> float | None:
    """Value of a run of number words, or ``None`` if it holds no number."""
    value, half, seen = 0.0, False, False
    for word in words:
        if word in _WORD_VALUES:
            value += _WORD_VALUES[word]
            seen = True
        elif word in _HUNDREDS:
            value = (value or 1) * 100
            seen = True
        elif word in _HALVES:
            half = seen = True
    if not seen:
        return None
    return value + 0.5 if half else value


def _spelled_amounts_to_digits(text: str) -> str:
    """Rewrite spelled-out amounts as digits: "yüz elli bin" -> "150 bin".

    Only runs followed by a multiplier, or made of two or more words, are
    rewritten, so a lone "bir"/"one" ("bir araba") is never read as 1.
    """
    words = list(_WORD_RE.finditer(text))
    pieces, last, i = [], 0, 0
    while i < len(words):
        j = i
        while j < len(words):
            word = words[j].group()
            known = word in _WORD_VALUES or word in _HUNDREDS or word in _HALVES
            if not known and word not in _CONNECTORS:
                break
            if j > i and text[words[j - 1].end() : words[j].start()].strip(" -"):
                break  # punctuation between the words ends the run
            j += 1
        run = [w.group() for w in words[i:j]]
        value = _word_run_value(run)
        follower = words[j].group() if j < len(words) else ""
        has_unit = bool(_MULTIPLIER_WORD_RE.match(follower))
        numeric = [w for w in run if w not in _CONNECTORS]
        if value is not None and (has_unit or len(numeric) >= 2):
            pieces.append(text[last : words[i].start()])
            pieces.append(f"{value:g}")
            last = words[j - 1].end()
        i = max(j, i + 1)
    pieces.append(text[last:])
    return "".join(pieces)


def numbers_mentioned(text: str) -> set[int]:
    """All integer amounts the text can mean ("1,5 milyona", "20 bin", "yedi kişilik")."""
    # Python lower-cases "İ" to "i" + a combining dot, which would hide "MİLYON".
    text = text.replace("İ", "i").lower()
    amounts: set[int] = set()
    for match in _NUMBER_WORD_RE.finditer(text):
        amounts.add(_NUMBER_WORDS[match.group(1)])
    # "2 buçuk milyon": a digit followed by the word for a half.
    text = re.sub(r"(?<![\d.,])(\d+)\s*bu[çc]uk(?![a-zçğıöşü])", r"\1.5", text)
    text = _spelled_amounts_to_digits(text)
    # Typing "milyon" without the dot ("mılyon", "bın") is common on phones.
    text = text.replace("ı", "i")
    for match in _AMOUNT_RE.finditer(text):
        _add_amounts(amounts, match.group(1), match.group(2) or match.group(3))
    for match in _RANGE_RE.finditer(text):
        # The first number of a range shares the unit of the second one.
        _add_amounts(amounts, match.group(1), match.group(3) or match.group(4))
    for match in _MILLION_THOUSAND_RE.finditer(text):
        # "2 milyon 750 binim var" is one amount.
        amounts.add(int(match.group(1)) * 1_000_000 + int(match.group(2)) * 1_000)
    return amounts


def _add_amounts(amounts: set[int], token: str, unit: str | None) -> None:
    multiplier = _MULTIPLIERS.get((unit or "").lower(), 1)
    for value in _token_values(token):
        amount = value * multiplier
        if amount.is_integer():
            amounts.add(int(amount))


_PERIOD_FACTORS = (
    (re.compile(r"\bay(da|l[ıi]k|l[ıi]k)?\b|\bmonth(ly)?\b|\ba month\b"), 12),
    (re.compile(r"\bhafta(da|l[ıi]k)?\b|\bweek(ly)?\b"), 52),
    (re.compile(r"\bg[üu]n(de|l[üu]k)?\b|\bday\b|\bdaily\b|\ba day\b"), 365),
)


def _km_periods(text: str) -> set[int]:
    """Factors that turn a per-month/week/day distance in ``text`` into a yearly one."""
    lowered = text.replace("İ", "i").lower()
    return {factor for pattern, factor in _PERIOD_FACTORS if pattern.search(lowered)}


# "arabamı 1 milyona sattım, üstüne 2 milyon koyacağım": the user adds two amounts up.
_ADDS_MONEY_RE = re.compile(r"\büst[üu]ne\b|\bdaha\b|\bekle|\bart[ıi]\b|\bplus\b|\badd\b|\bmore\b")
MIN_MONEY = 100_000
_CHILDREN_RE = re.compile(
    r"(?<![\w.,])(\d|bir|one|" + "|".join(_NUMBER_WORDS) + r")\s+(?:tane\s+)?"
    r"(?:çocu|cocu|evlat|evlad|kids?\b|child)"
)


def _money_sums(text: str, amounts: set[int]) -> set[int]:
    """Sums of two of the user's amounts, when the text says they are added up."""
    if not _ADDS_MONEY_RE.search(text.replace("İ", "i").lower()):
        return set()
    money = [n for n in amounts if n >= MIN_MONEY]
    return {a + b for a in money for b in money if a != b}


def _family_seats(text: str) -> set[int]:
    """Seats for the children the text counts plus one or two adults."""
    seats: set[int] = set()
    for match in _CHILDREN_RE.finditer(text.replace("İ", "i").lower()):
        word = match.group(1)
        children = int(word) if word.isdigit() else _NUMBER_WORDS.get(word, 1)
        seats |= {children + 1, children + 2}
    return seats


# --- Parsing and validation --------------------------------------------------


def _parse_json_object(raw: str) -> dict[str, Any] | None:
    text = _CODE_FENCE_RE.sub("", raw.strip())
    try:
        data = json.loads(text)
    except (ValueError, RecursionError):  # invalid JSON, a huge number, deep nesting
        return None
    return data if isinstance(data, dict) else None


def _whole_number(value: Any) -> int | None:
    """``value`` as an int, or ``None`` when it is not a whole number.

    Models sometimes quote numbers ("2000000"). They are converted here, before the
    grounding check, because Pydantic would convert them after it.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value) if value.is_integer() else None  # False for NaN and Infinity
    if isinstance(value, str) and re.fullmatch(r"[0-9]{1,12}", value.strip()):
        return int(value)
    return None


def _validate_draft(raw: str, user_text: str, language: str) -> PreferenceDraft | None:
    data = _parse_json_object(raw)
    if data is None:
        logger.info("AI extraction rejected: not a JSON object.")
        return None

    # Language comes from the request, never from the model.
    data.pop("language", None)
    # An unlimited budget switches the budget filter off, so only M2's text rules decide it.
    data.pop("budget_unlimited", None)

    # Drop numbers the user never wrote (the model must not invent them).
    mentioned = numbers_mentioned(user_text)
    # "ayda 2000 km" -> 24000: a yearly distance derived from the user's own number.
    yearly = {n * factor for n in mentioned for factor in _km_periods(user_text)}
    # "3 milyon 500 bin", "500 bin daha": sums of the user's own amounts, added up by M2.
    parsed = parse_preferences_text(user_text).preference
    budgets = mentioned | _money_sums(user_text, mentioned)
    budgets |= {n for n in (parsed.budget_min_try, parsed.budget_max_try) if n}
    allowed_numbers = {
        "budget_max_try": budgets,
        "budget_min_try": budgets,
        "annual_km": mentioned | yearly,
        "min_seats": mentioned | _family_seats(user_text),
    }
    for field in GROUNDED_NUMERIC_FIELDS:
        if data.get(field) is None:
            continue
        number = _whole_number(data[field])
        if number not in allowed_numbers[field]:
            logger.info("AI extraction: dropped ungrounded or invalid %s.", field)
            number = None
        data[field] = number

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

    def ask_model() -> str | None:
        try:
            raw = provider.generate(prompt, system_instruction=SYSTEM_INSTRUCTION, json_output=True)
        except LLMError as exc:
            logger.info("AI extraction unavailable, using rule parser: %s", exc)
            return None
        draft = _validate_draft(raw, clean_text, lang)
        return draft.model_dump_json() if draft else None

    answer = cache.get_or_create(key, ask_model)
    if answer is None:
        return None
    draft = PreferenceDraft.model_validate_json(answer)

    return TextExtractionResult(
        preference=draft,
        # Same rule as M2's rule parser (T13), so both methods report alike.
        missing_fields=draft.missing_required_fields(),
        method="ai",
    )


# --- Cross-check with the rule parser ----------------------------------------

# Only the explicit phrase counts: "şehirden uzağa gidiyorum" is not city use.
_CITY_USE_RE = re.compile(r"\bsehir\s*ici|\bcity\b|\burban\b")


def _money_mentions(text: str) -> int:
    """How many separate money amounts the text holds."""
    count = 0
    lowered = _spelled_amounts_to_digits(text.replace("İ", "i").lower()).replace("ı", "i")
    for match in _AMOUNT_RE.finditer(lowered):
        amounts: set[int] = set()
        _add_amounts(amounts, match.group(1), match.group(2) or match.group(3))
        count += any(n >= MIN_MONEY for n in amounts)
    return count


def _cross_check(text: str, draft: PreferenceDraft) -> PreferenceDraft:
    """Use M2's reading where the AI left the budget empty or contradicts the text.

    Kept narrow on purpose, because the AI understands indirect wording better:
    a filter is replaced only when the AI chose one single value the text does not
    name ("benzinli" -> diesel). "Dizelden bıktım" -> every other fuel is kept.
    """
    parsed = parse_preferences_text(text).preference
    updates: dict[str, Any] = {}

    # With two separate amounts ("1 milyona sattım, 2 milyon ekleyeceğim") the parser takes
    # the first one, which may be wrong: then the budget is asked instead.
    clear = parsed.budget_min_try is not None or _money_mentions(text) <= 1
    if draft.budget_max_try is None and parsed.budget_max_try is not None and clear:
        budget_min = draft.budget_min_try
        if budget_min is None:
            budget_min = parsed.budget_min_try
        if budget_min is None or budget_min <= parsed.budget_max_try:
            updates["budget_max_try"] = parsed.budget_max_try
            updates["budget_min_try"] = budget_min

    for field in ("fuel_types", "body_types"):
        chosen, named = getattr(draft, field), getattr(parsed, field)
        if len(chosen) == 1 and named and chosen[0] not in named:
            updates[field] = named

    swapped = {draft.usage_type, parsed.usage_type} == {UsageType.city, UsageType.highway}
    if swapped and (
        parsed.usage_type is UsageType.highway or _CITY_USE_RE.search(normalize_text(text))
    ):
        updates["usage_type"] = parsed.usage_type

    if updates:
        # Field names only: the values are the user's own data.
        logger.info("AI extraction: rule parser supplied %s.", ", ".join(updates))
    return draft.model_copy(update=updates)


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
        draft = _cross_check(text, ai_result.preference)
        return ai_result.model_copy(
            update={"preference": draft, "missing_fields": draft.missing_required_fields()}
        )

    rule_result = parse_preferences_text(text)
    draft = rule_result.preference.model_copy(update={"language": lang})
    return TextExtractionResult(
        preference=draft,
        missing_fields=rule_result.missing_fields,
        method="rule",
    )
