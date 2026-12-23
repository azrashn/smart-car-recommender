"""Rule-based free-text preference extractor (M2, T13) — Turkish and English.

``parse_preferences_text`` is the fallback used by ``POST /api/preferences/text``
when the AI layer is unavailable or fails (NFR-02, api-contract R2/R3).

Design rules
------------
- Pure and deterministic: no AI, no network, no DB. Same text → same result (NFR-01).
- Never raises: any problem yields an empty ``PreferenceDraft``.
- Never guesses: a field that cannot be read from the text stays empty.
- Matching works on *normalised* text: Turkish-aware lower-casing, then ASCII
  folding (ı→i, ş→s, ...), so "OTOMATİK", "otomatik" and "otomatık" look the same
  and dictionaries below are written in folded form.
"""

from __future__ import annotations

import re
import unicodedata
from decimal import Decimal
from enum import Enum
from typing import TypeVar

from app.schemas.preference import (
    BodyType,
    FuelType,
    PreferenceDraft,
    Priority,
    ScoringPriorities,
    TextExtractionResult,
    UsageType,
)

_E = TypeVar("_E", bound=Enum)

# ---------------------------------------------------------------------------
# Constants — normalisation and language detection
# ---------------------------------------------------------------------------

# Applied after lower-casing. "ı" must be folded to "i" too.
_TR_FOLD_TABLE = str.maketrans(
    {
        "ı": "i",
        "ş": "s",
        "ğ": "g",
        "ü": "u",
        "ö": "o",
        "ç": "c",
        "â": "a",
        "î": "i",
        "û": "u",
    }
)

# Characters kept after normalisation; everything else becomes a space.
# "." and "," stay for numbers (1.500.000 / 1,5), "-" for ranges, "+" for "900k+".
_DROP_CHARS_RE = re.compile(r"[^a-z0-9.,\-+₺$]+")

# Turkish letters that never appear in English text.
_TR_ONLY_CHARS = frozenset("çğıöşüÇĞİÖŞÜ")

# Folded stop-words used by the language heuristic.
_TR_WORDS = frozenset(
    {
        "bir", "ve", "ile", "icin", "arac", "araba", "butce", "butcem", "olsun",
        "olmasin", "istiyorum", "ariyorum", "arayisindayim", "kadar", "arasi",
        "arasinda", "az", "fazla", "vites", "vitesli", "otomatik", "manuel",
        "milyon", "sehir", "yakan", "kisilik", "aile", "bana", "gibi", "cok",
        "ama", "veya", "ya", "da", "benim", "olan", "yok", "etmez", "lazim",
    }
)  # fmt: skip
_EN_WORDS = frozenset(
    {
        "the", "a", "an", "and", "or", "under", "between", "up", "to", "for",
        "with", "car", "want", "need", "looking", "budget", "million",
        "thousand", "automatic", "manual", "at", "least", "most", "i", "my",
        "no", "not", "of", "please", "about", "around", "than", "less", "more",
        "over", "below", "above", "something", "preferably",
    }
)  # fmt: skip


# ---------------------------------------------------------------------------
# Text normalisation and language detection
# ---------------------------------------------------------------------------


def normalize_text(text: str) -> str:
    """Return ``text`` lower-cased the Turkish way, ASCII-folded and tidied.

    ``İ→i`` and ``I→ı`` are handled *before* ``str.lower()`` (plain ``"I".lower()``
    gives ``"i"``, which is wrong for Turkish). Apostrophes become spaces so
    "SUV'u" turns into "suv u". Only ``a-z 0-9 . , - + ₺ $`` and single spaces remain.
    """
    chars: list[str] = []
    for ch in text:
        if ch == "İ":
            chars.append("i")
        elif ch == "I":
            chars.append("ı")
        else:
            lowered = ch.lower()
            chars.append(lowered if len(lowered) == 1 else ch)
    folded = "".join(chars).translate(_TR_FOLD_TABLE)
    # Drop remaining accents (é → e); the dotted-i case was handled above.
    folded = "".join(
        c for c in unicodedata.normalize("NFKD", folded) if not unicodedata.combining(c)
    )
    folded = folded.replace("–", "-").replace("—", "-")
    return _DROP_CHARS_RE.sub(" ", folded).strip()


def detect_language(text: str) -> str:
    """Guess ``"tr"`` or ``"en"`` from ``text`` with a simple word/character count.

    Turkish-only letters count strongly towards Turkish. Ties (including empty or
    number-only text) return ``"tr"``, the schema default.
    """
    tr_score = 3 if any(ch in _TR_ONLY_CHARS for ch in text) else 0
    en_score = 0
    for word in re.findall(r"[a-z]+", normalize_text(text)):
        if word in _TR_WORDS:
            tr_score += 1
        if word in _EN_WORDS:
            en_score += 1
    return "en" if en_score > tr_score else "tr"


# ---------------------------------------------------------------------------
# Budget parsing
# ---------------------------------------------------------------------------
#
# Strategy
# 1. Find every number in the normalised text with its optional multiplier
#    (milyon / bin / million / thousand / M / k) and note currency words.
# 2. Drop numbers that are clearly not prices ("20 bin km", "7 kisilik", "3 yil")
#    BEFORE any range detection, so they can never pair with a price.
# 3. Two neighbouring numbers joined by "-", "ile", "to" (or "ve"/"and" together
#    with "arasi"/"between") form a range; a unit given only on the second number
#    ("1-1,5 milyon") is inherited by the first.
# 4. A single number is the maximum, unless a cue says otherwise ("en az", "at least").
# Before that, Turkish number words become digits ("uc bucuk milyon"), "3 milyon 500
# bin" becomes one amount and "500 bin daha" is added to the maximum.

_MILLION = 1_000_000
_THOUSAND = 1_000

# Plausibility limits. A bare number (no unit, no currency) must be >= _BARE_MIN to
# count as a price, so years ("2020") and counts are never read as budgets.
_BUDGET_FLOOR = 10_000
_BUDGET_CEILING = 100_000_000
_BARE_MIN = 100_000

_NUMBER_RE = re.compile(
    r"(?<![a-z\d])"
    r"(?P<num>\d+(?:[.,]\d+)*)"
    r"(?P<mult>"
    r"\s*(?:milyon(?:a|u|um|umu|uma|umuz|da|dan|la|luk|un)?|million|mn"
    r"|bin(?:e|i|im|imiz|den)?|thousand)\b"
    r"|[km]\b)?"
)

# What may follow a number to show it is NOT a price (after an optional multiplier).
_NOT_BUDGET_AFTER_RE = re.compile(
    r"^\s*-?\s*(?:km\b|kilometre|kilometer|kisilik|kisi\b|koltuk|seater|seats?\b"
    r"|yil|yilda|yillik|year|yr\b|sene|kapi|door|hp\b|bg\b|beygir|litre|liter"
    r"|lt\b|cc\b|ay\b|month|gun\b|day\b|saat|hour)"
)
_CURRENCY_AFTER_RE = re.compile(r"^\s*(?:tl\b|try\b|lira\w*|₺)")

# Cues placed right BEFORE the number (checked against the text ending at it).
_MAX_BEFORE_RE = re.compile(
    r"\b(?:en\s+fazla|en\s+cok|maksimum|maks|max|maximum|at\s+most|under|below"
    r"|up\s*to|less\s+than|not\s+more\s+than|no\s+more\s+than|within)"
    r"\s*(?:of\s+|about\s+|around\s+)?[₺$]?\s*$"
)
_MIN_BEFORE_RE = re.compile(
    r"\b(?:en\s+az|minimum|min|at\s+least|over|above|more\s+than"
    r"|not\s+less\s+than|no\s+less\s+than)"
    r"\s*(?:of\s+|about\s+|around\s+)?[₺$]?\s*$"
)
# Cues placed right AFTER the number (and its optional currency word).
_MAX_AFTER_RE = re.compile(
    r"^\s*(?:(?:tl|try|lira|₺)\s*)?(?:ve\s+)?"
    r"(?:kadar|altinda|altina|alti|asmasin|gecmesin|or\s+less|or\s+under|or\s+below)\b"
)
_MIN_AFTER_RE = re.compile(
    r"^\s*(?:(?:tl|try|lira|₺)\s*)?(?:(?:ve|or|and)\s+)?"
    r"(?:ustu|ustunde|uzeri|uzerinde|fazla|more|up|above|plus)\b|^\s*\+"
)

# Text allowed between the two numbers of a range.
_STRONG_JOINER_RE = re.compile(r"^\s*(?:tl\s*|try\s*|lira\s*|₺\s*)?(?:-|ile|ila|to)\s*$")
_WEAK_JOINER_RE = re.compile(r"^\s*(?:tl\s*|try\s*|lira\s*|₺\s*)?(?:ve|and)\s*$")
# "arasi" after the second number / "between" before the first one makes "ve"/"and" a range.
_RANGE_WORD_AFTER_RE = re.compile(r"^\s*(?:(?:tl|try|lira|₺)\s*)?(?:arasi|arasinda|araliginda)\b")
_RANGE_WORD_BEFORE_RE = re.compile(r"\bbetween\s*[₺$]?\s*$")


# Cue-joined range: "en az 2 en fazla 3 milyon".
_CUE_JOINER_RE = re.compile(
    r"^\s*(?:(?:tl|try|lira|₺)\s*)?(?:(?:ve|and)\s+|,\s*)?"
    r"(?:en\s+fazla|en\s+cok|maksimum|maks|max|maximum|at\s+most)\s*[₺$]?\s*$"
)
# "500 bin daha" raises the maximum; "daha ucuz" / "daha cikamam" do not.
_EXTRA_AFTER_RE = re.compile(
    r"^\s*(?:(?:tl|try|lira|₺)\s*)?daha\b(?!\s+(?:ucuz|az\b|dusuk|uygun|iyi))"
)
_EXTRA_REFUSED_RE = re.compile(r"\b(?:cikamam|cikmam|veremem|vermem|odeyemem|olmaz|istemiyorum)\b")

_UNIT_WORDS = {
    "bir": 1, "iki": 2, "uc": 3, "dort": 4, "bes": 5,
    "alti": 6, "yedi": 7, "sekiz": 8, "dokuz": 9,
}  # fmt: skip
_TEN_WORDS = {
    "on": 10, "yirmi": 20, "otuz": 30, "kirk": 40, "elli": 50,
    "altmis": 60, "yetmis": 70, "seksen": 80, "doksan": 90,
}  # fmt: skip
_NUMBER_WORD = "|".join([*_UNIT_WORDS, *_TEN_WORDS, "yuz", "bucuk", "yarim"])
# Only words in front of a unit are numbers: "bir araba" stays as it is.
_SPELLED_RE = re.compile(
    rf"\b(?:(?:{_NUMBER_WORD}|\d+)\s+)*(?:{_NUMBER_WORD})(?=\s+(?:milyon|bin))"
)


def _spelled_to_digits(match: re.Match[str]) -> str:
    total = 0.0
    for word in match.group().split():
        if word.isdigit():
            total += int(word)
        elif word == "yuz":
            total = (total or 1) * 100
        elif word in ("bucuk", "yarim"):
            total += 0.5
        else:
            total += _UNIT_WORDS.get(word) or _TEN_WORDS[word]
    return f"{total:g}"


class _Amount:
    """One number found in the text, with its surroundings already analysed."""

    __slots__ = ("start", "end", "num", "mult", "currency", "kind")

    def __init__(
        self,
        start: int,
        end: int,
        num: str,
        mult: int | None,
        currency: bool,
        kind: str,
    ) -> None:
        self.start = start
        self.end = end
        self.num = num
        self.mult = mult
        self.currency = currency
        self.kind = kind  # "min" or "max" (cue-based; "max" when no cue)


def _multiplier_of(raw: str | None) -> int | None:
    if not raw:
        return None
    word = raw.strip()
    if word.startswith(("milyon", "million")) or word in ("m", "mn"):
        return _MILLION
    return _THOUSAND


def _numeric_value(num: str, mult: int | None) -> int | None:
    """Read the digits ``num`` (with optional unit ``mult``) as a whole number."""
    if mult is not None:
        # With a unit a single separator is the decimal point: "1,5 milyon", "1.2M".
        if len(re.findall(r"[.,]", num)) > 1:
            return None
        return int(Decimal(num.replace(",", ".")) * mult)
    # Without a unit separators must be thousands groups: "1.500.000".
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", num):
        return int(re.sub(r"[.,]", "", num))
    if num.isdigit():
        return int(num)
    return None


def _to_int(num: str, mult: int | None, currency: bool) -> int | None:
    """Turn the digits ``num`` into a TRY amount, or ``None`` when not a plausible price."""
    amount = _numeric_value(num, mult)
    if amount is None:
        return None
    if mult is None and not currency and amount < _BARE_MIN:
        return None
    if not _BUDGET_FLOOR <= amount <= _BUDGET_CEILING:
        return None
    return amount


def _find_amounts(norm: str) -> list[_Amount]:
    """Collect price-like numbers, dropping km / seats / years etc. up front."""
    found: list[_Amount] = []
    for m in _NUMBER_RE.finditer(norm):
        tail = norm[m.end() :]
        if _NOT_BUDGET_AFTER_RE.match(tail):
            continue
        before = norm[max(0, m.start() - 40) : m.start()]
        currency = bool(_CURRENCY_AFTER_RE.match(tail)) or before.rstrip().endswith("₺")
        is_min = bool(_MIN_BEFORE_RE.search(before) or _MIN_AFTER_RE.match(tail))
        is_max = bool(_MAX_BEFORE_RE.search(before) or _MAX_AFTER_RE.match(tail))
        kind = "min" if is_min and not is_max else "max"
        found.append(
            _Amount(
                m.start(), m.end(), m.group("num"), _multiplier_of(m.group("mult")),
                currency, kind,
            )
        )  # fmt: skip
    return found


def _try_range(norm: str, a: _Amount, b: _Amount) -> tuple[int, int] | None:
    """Return ``(low, high)`` when ``a`` and ``b`` form a plausible range."""
    between = norm[a.end : b.start]
    if _STRONG_JOINER_RE.match(between) or (a.kind == "min" and _CUE_JOINER_RE.match(between)):
        pass
    elif _WEAK_JOINER_RE.match(between):
        word_after = _RANGE_WORD_AFTER_RE.match(norm[b.end :])
        word_before = _RANGE_WORD_BEFORE_RE.search(norm[max(0, a.start - 20) : a.start])
        if not (word_after or word_before):
            return None
    else:
        return None

    high = _to_int(b.num, b.mult, b.currency)
    if high is None:
        return None
    # "1-1,5 milyon": the first number may borrow the second one's unit.
    unit_options = [b.mult, a.mult] if a.mult is None and b.mult is not None else [a.mult]
    for unit in unit_options:
        low = _to_int(a.num, unit, a.currency)
        if low is None:
            continue
        if unit is not a.mult and low > high:
            continue  # the borrowed unit gave a nonsense range
        return (low, high) if low <= high else (high, low)
    return None


def _merge_compounds(norm: str, amounts: list[_Amount]) -> list[_Amount]:
    """Join "3 milyon 500 bin" into one amount."""
    merged: list[_Amount] = []
    for a in amounts:
        prev = merged[-1] if merged else None
        if (
            prev is not None
            and prev.mult == _MILLION
            and a.mult == _THOUSAND
            and norm[prev.end : a.start].strip() in ("", "ve")
            and not _EXTRA_AFTER_RE.match(norm[a.end :])
        ):
            millions = _numeric_value(prev.num, prev.mult)
            thousands = _numeric_value(a.num, a.mult)
            if millions is not None and thousands is not None and thousands < _MILLION:
                merged[-1] = _Amount(
                    prev.start, a.end, str(millions + thousands), None, True, prev.kind
                )
                continue
        merged.append(a)
    return merged


def _split_extras(norm: str, amounts: list[_Amount]) -> tuple[list[_Amount], int]:
    """Take the "500 bin daha" amounts out and return their sum."""
    base: list[_Amount] = []
    extra = 0
    for a in amounts:
        value = _to_int(a.num, a.mult, a.currency)
        tail = norm[a.end :]
        if base and value is not None and _EXTRA_AFTER_RE.match(tail):
            if not _EXTRA_REFUSED_RE.search(re.split(r"[.,]|\bama\b", tail)[0]):
                extra += value
            continue
        base.append(a)
    return base, extra


def parse_budget(norm: str) -> tuple[int | None, int | None]:
    """Return ``(budget_min_try, budget_max_try)`` read from normalised text.

    A range gives both; a single number is the maximum unless it carries an
    "at least" cue, in which case only the minimum is set.
    """
    norm = _SPELLED_RE.sub(_spelled_to_digits, norm)
    amounts, extra = _split_extras(norm, _merge_compounds(norm, _find_amounts(norm)))
    low, high = _read_budget(norm, amounts)
    if high is not None and extra:
        high = min(high + extra, _BUDGET_CEILING)
    return low, high


def _is_composed_budget(norm: str) -> bool:
    """Is the budget something an extractor has to calculate, not just copy?"""
    if _SPELLED_RE.search(norm):
        return True
    amounts = _find_amounts(norm)
    merged = _merge_compounds(norm, amounts)
    if len(merged) != len(amounts) or _split_extras(norm, merged)[1]:
        return True
    return any(
        a.kind == "min" and _CUE_JOINER_RE.match(norm[a.end : b.start])
        for a, b in zip(amounts, amounts[1:], strict=False)
    )


def _read_budget(norm: str, amounts: list[_Amount]) -> tuple[int | None, int | None]:
    for a, b in zip(amounts, amounts[1:], strict=False):
        found = _try_range(norm, a, b)
        if found is not None:
            return found

    low: int | None = None
    high: int | None = None
    for a in amounts:
        value = _to_int(a.num, a.mult, a.currency)
        if value is None:
            continue
        if a.kind == "min":
            low = value if low is None else low
        else:
            high = value if high is None else high
    if low is not None and high is not None and low > high:
        low, high = high, low
    return low, high


# "butce sinirim yok", "sinirsiz butce", "no budget limit". Counts only when no
# maximum amount is written.
_UNLIMITED_BUDGET_RE = re.compile(
    r"\b(?:(?:butce\w*|fiyat)\s+(?:ust\s+)?(?:sinir\w*|limit\w*)\s+(?:yok\w*|olmasin)"
    r"|butce\w*\s+(?:sinirsiz\w*|limitsiz\w*|sorun\s+degil|fark\s*etmez)"
    r"|(?:sinirsiz|limitsiz)\s+(?:bir\s+)?butce\w*|para\s+sorun\s+degil"
    r"|no\s+(?:budget|price)\s+limit|unlimited\s+budget|budget\s+is\s+unlimited)"
)


def is_budget_unlimited(norm: str) -> bool:
    """Does ``norm`` say there is no budget limit?"""
    return bool(_UNLIMITED_BUDGET_RE.search(norm)) and parse_budget(norm)[1] is None


# ---------------------------------------------------------------------------
# Transmission parsing
# ---------------------------------------------------------------------------
#
# "otomatik" / "automatic" / "auto"  -> "automatic"
# "manuel" / "manual" / "duz vites"  -> "manual"
# Both wanted, or "vites fark etmez" / "any transmission" -> None.
# Negation flips the meaning: "manuel olmasin" -> automatic, "no automatic" -> manual.
# A bare "duz" is NOT manual ("duz yolda"); only "duz vites" is.

_AUTOMATIC_RE = re.compile(r"\b(?:otomatik\w*|automatic\w*|auto\b)")
_MANUAL_RE = re.compile(r"\b(?:manuel\w*|manual\w*|duz\s+vites\w*)")

# "vites fark etmez", "vites onemli degil", "any transmission", "don't care about the gearbox".
_TRANSMISSION_WORD = r"(?:vites\w*|transmission|gearbox|gear)"
_INDIFFERENT_WORD = (
    r"(?:fark\s*et\w*|farki\s+yok|onemli\s+degil|onemsiz|doesn\s+t\s+matter"
    r"|does\s+not\s+matter|not\s+important|don\s+t\s+care|dont\s+care|no\s+preference)"
)
_TRANSMISSION_INDIFFERENT_RE = re.compile(
    rf"\b{_TRANSMISSION_WORD}\b[^,.]{{0,40}}?\b{_INDIFFERENT_WORD}"
    rf"|\b(?:any|either)\s+(?:kind\s+of\s+)?{_TRANSMISSION_WORD}\b"
    rf"|\b(?:don\s+t|dont|do\s+not)\s+care\s+(?:about|for)\s+(?:the\s+)?{_TRANSMISSION_WORD}\b"
)

# Negation right after the term ("olmasin", "istemiyorum", "degil", "haric") — at most
# two filler words in between, so "otomatik olsun, bagaj onemli degil" is not negated.
_NEGATION_WORD = (
    r"(?:olmasin\w*|olmamali\w*|olmayan|olmayacak|olmaz|istemiyor\w*|istemem|istemeyiz"
    r"|sevmiyor\w*|sevmem|hoslanmiyor\w*|hoslanmam|tercih\s+etmiyor\w*|tercih\s+etmem"
    r"|dusunmuyor\w*|almam|almayacagim|bik(?:tim|tik|kinim)|sikildim|yoruldum"
    r"|nefret\s+ediyor\w*|degil|haric|disinda)\b"
)
_FILLER = (
    r"(?:vites\w*|arac\w*|araba\w*|motor\w*|yakit\w*|olarak|bir|de|da|ise"
    r"|kesinlikle|asla|hic)"
)
_NEGATED_AFTER_RE = re.compile(rf"^\s*(?:{_FILLER}\s+){{0,2}}" + _NEGATION_WORD)
# "otomatik sart degil", "SUV olmasa da olur": neither wanted nor rejected.
_OPTIONAL_AFTER_RE = re.compile(
    r"^(?:\s+(?:vites\w*|arac\w*|araba\w*|motor\w*|yakit\w*|olmasi|olmasina|bir|de|da"
    r"|cok|pek|o\s+kadar))*\s+(?:sart\s+degil|onemli\s+degil|onemsiz|onemi\s+yok|gerek\s+yok"
    r"|gerekli\s+degil|gerekmiyor|gerekmez|lazim\s+degil|sorun\s+degil|sorun\s+olmaz"
    r"|olmasa\s+da\s+(?:olur|olabilir|idare\s+eder|yeter)|umurumda\s+degil)\b"
)
# Negation right before the term ("no manual", "not automatic", "non-automatic").
_ENGLISH_REJECT = (
    r"no|not|without|never|avoid|hate|except|excluding|don\s+t\s+want|dont\s+want"
    r"|do\s+not\s+want|don\s+t\s+like|dont\s+like|not\s+interested\s+in"
)
_NEGATED_BEFORE_RE = re.compile(
    rf"\b(?:{_ENGLISH_REJECT})\s+(?:a\s+|an\s+|the\s+)?$"
    r"|\bnon-?$"
)
# List-aware variants for fuel / body type lists, where one negation covers several
# items: "dizel ve benzinli olmasin", "no diesel or petrol".
_LIST_JOINER = r"(?:ve|veya|ya\s+da|ile|or|and|nor)"
_NEGATED_AFTER_LIST_RE = re.compile(
    rf"^(?:\s+{_LIST_JOINER}\s+[a-z]+)*"
    rf"\s*(?:{_FILLER}\s+){{0,2}}" + _NEGATION_WORD
)
_NEGATED_BEFORE_LIST_RE = re.compile(
    rf"\b(?:{_ENGLISH_REJECT})\s+(?:a\s+|an\s+|the\s+)?"
    rf"(?:[a-z]+\s+{_LIST_JOINER}\s+)*$|\bnon-?$"
)


# "dizeldi", "benzinliydi", "hibritti" (but not the accusative "hibriti").
_PAST_SUFFIX_RE = re.compile(r"(?:liydi|luydu|eldi|rikti|tikti|britti|andi|vdu)(?:m|k)?$")
_OLD_CAR_RE = re.compile(r"\b(?:eski|onceki|simdiki|mevcut|su\s*anki)\s+(?:arabam|aracim)\w*")
_NOW_RE = re.compile(r"\b(?:artik|simdi|yeni|yerine)\b")


def _is_about_the_old_car(norm: str, match: re.Match[str]) -> bool:
    """Does ``match`` describe a car the user had, not the one they want?"""
    if _PAST_SUFFIX_RE.search(match.group()):
        return True
    clause = _CLAUSE_SPLIT_RE.split(norm[: match.start()])[-1]
    old = _OLD_CAR_RE.search(clause)
    return bool(old) and not _NOW_RE.search(clause[old.end() :])


def _classify_matches(
    norm: str, pattern: re.Pattern[str], *, list_aware: bool = False
) -> list[tuple[int, bool]]:
    """Return ``(position, is_negated)`` for every match of ``pattern`` in ``norm``.

    Mentions that are only optional ("sart degil") or about the old car are left out.
    """
    after_re = _NEGATED_AFTER_LIST_RE if list_aware else _NEGATED_AFTER_RE
    before_re = _NEGATED_BEFORE_LIST_RE if list_aware else _NEGATED_BEFORE_RE
    window = 40 if list_aware else 20
    result: list[tuple[int, bool]] = []
    for m in pattern.finditer(norm):
        if _OPTIONAL_AFTER_RE.match(norm[m.end() :]) or _is_about_the_old_car(norm, m):
            continue
        before = norm[max(0, m.start() - window) : m.start()]
        negated = bool(after_re.match(norm[m.end() :]) or before_re.search(before))
        result.append((m.start(), negated))
    return result


def _term_polarity(norm: str, pattern: re.Pattern[str]) -> tuple[bool, bool]:
    """Return ``(mentioned_positively, mentioned_negatively)`` for ``pattern``."""
    matches = _classify_matches(norm, pattern)
    return any(not neg for _, neg in matches), any(neg for _, neg in matches)


# NOTE: unlike fuel/body types, transmission negation is NOT list-aware. In a mixed
# sentence such as "dizel ve otomatik olmasin" the negation is not spread over the
# conjunction. Accepted limitation for now; revisit if real inputs need it.
def parse_transmission(norm: str) -> str | None:
    """Return ``"automatic"``, ``"manual"`` or ``None`` (no/unclear preference)."""
    if _TRANSMISSION_INDIFFERENT_RE.search(norm):
        return None
    auto_pos, auto_neg = _term_polarity(norm, _AUTOMATIC_RE)
    manual_pos, manual_neg = _term_polarity(norm, _MANUAL_RE)
    wants_automatic = auto_pos or manual_neg
    wants_manual = manual_pos or auto_neg
    if wants_automatic and not wants_manual:
        return "automatic"
    if wants_manual and not wants_automatic:
        return "manual"
    return None


# ---------------------------------------------------------------------------
# Fuel types and body types
# ---------------------------------------------------------------------------
#
# Every wanted mention becomes one list entry, in order of first appearance, without
# duplicates. When the text only rejects values ("dizel olmasin", "no diesel"), the
# list holds every OTHER value, so the rejected ones are really filtered out.
# Terms use a word-start match plus suffix tolerance (``\w*``) so "benzinliyi" and
# "SUV'u" are found; very short abbreviations are matched as whole words only.

_FUEL_TERMS: dict[FuelType, re.Pattern[str]] = {
    FuelType.petrol: re.compile(r"\b(?:benzin\w*|petrol\w*|gasoline\w*)"),
    FuelType.diesel: re.compile(r"\b(?:dizel\w*|diesel\w*|mazot\w*)"),
    FuelType.hybrid: re.compile(r"\b(?:hibrit\w*|hybrid\w*)"),
    FuelType.electric: re.compile(r"\b(?:elektrik\w*|electric\w*)"),
}
# "ev" means "house" in Turkish ("ev icin araba"), so it only counts as "electric
# vehicle" when the text is detected as English.
_EV_RE = re.compile(r"\bevs?\b")
# "hibrit elektrik" / "hybrid electric" is ONE fuel type (hybrid), not two.
_HYBRID_ELECTRIC_RE = re.compile(r"\b(hibrit|hybrid)\s+(?:elektrik\w*|electric\w*)")

_BODY_TERMS: dict[BodyType, re.Pattern[str]] = {
    BodyType.suv: re.compile(r"\bsuv\w*"),
    BodyType.sedan: re.compile(r"\bsedan\w*"),
    BodyType.hatchback: re.compile(r"\b(?:hatchback\w*|hecbek\w*|hatch\b|hb\b)"),
    # English spellings only. "kombi" is deliberately NOT an alias: in Turkish it is
    # also a boiler, so it would give false positives.
    BodyType.wagon: re.compile(r"\b(?:station\s*wagon\w*|wagon\w*|estate\b|sw\b)"),
    BodyType.mpv: re.compile(r"\b(?:mpv\b|mini\s*van\w*)"),
}


def _collect_enums(
    norm: str,
    terms: dict[_E, re.Pattern[str]],
    extra: list[tuple[_E, re.Pattern[str]]],
) -> list[_E]:
    """Return the accepted enum members.

    Wanted members come first-appearance ordered. With rejections only, every
    member that was not rejected is returned.
    """
    first_seen: dict[_E, int] = {}
    rejected: set[_E] = set()
    for member, pattern in [*terms.items(), *extra]:
        for pos, negated in _classify_matches(norm, pattern, list_aware=True):
            if negated:
                rejected.add(member)
            elif pos < first_seen.get(member, pos + 1):
                first_seen[member] = pos
    if first_seen or not rejected:
        return sorted(first_seen, key=first_seen.__getitem__)
    return [member for member in type(next(iter(rejected))) if member not in rejected]


def parse_fuel_types(norm: str, language: str) -> list[FuelType]:
    """Return the fuel types mentioned in ``norm`` (``language`` enables the "ev" term)."""
    norm = _HYBRID_ELECTRIC_RE.sub(r"\1", norm)
    extra = [(FuelType.electric, _EV_RE)] if language == "en" else []
    return _collect_enums(norm, _FUEL_TERMS, extra)


def parse_body_types(norm: str) -> list[BodyType]:
    """Return the body types mentioned in ``norm``."""
    return _collect_enums(norm, _BODY_TERMS, [])


# ---------------------------------------------------------------------------
# Usage type
# ---------------------------------------------------------------------------
#
# city:    "sehir ici", "sehirde", "city", "urban"
# highway: "uzun yol", "otoyol", "highway", "sehir disi", "sehirlerarasi"
# mixed:   "karisik", "mixed", or city AND highway mentioned together
# family:  "aile", "family"
# usage_type holds one value, so when "aile"/"family" appears it wins over every
# other usage wording ("aile icin, sehir ici" -> family).

_USAGE_TERMS: dict[UsageType, re.Pattern[str]] = {
    # "sehir" must not be "sehirler(arasi)" (intercity) or "sehir disi" (outside city).
    UsageType.city: re.compile(r"\b(?:sehir(?!ler)(?!\s*disi)\w*|city\b|urban\b)"),
    UsageType.highway: re.compile(
        r"\b(?:uzun\s+yol\w*|otoyol\w*|highway\w*|motorway\w*|freeway\w*"
        r"|sehir\s*disi\w*|sehirler\s*arasi\w*|intercity|long[\s-]+(?:distance|trips?"
        r"|drives?|journeys?|roads?))"
    ),
    UsageType.mixed: re.compile(r"\b(?:karisik\w*|karma\b|mixed\b)"),
    UsageType.family: re.compile(r"\b(?:aile\w*|famil(?:y|ies)\b)"),
}


def parse_usage_type(norm: str) -> UsageType | None:
    """Return the usage type described in ``norm``, or ``None`` when unclear."""
    present = {
        usage
        for usage, pattern in _USAGE_TERMS.items()
        if any(not neg for _, neg in _classify_matches(norm, pattern))
    }
    if UsageType.family in present:
        return UsageType.family  # family wins over any other usage wording
    if UsageType.mixed in present:
        return UsageType.mixed
    driving = present & {UsageType.city, UsageType.highway}
    if len(driving) == 2:
        return UsageType.mixed
    return next(iter(driving), None)


# ---------------------------------------------------------------------------
# Minimum seats
# ---------------------------------------------------------------------------
# "7 kisilik", "7 koltuk", "7-seater", "at least 5 seats", "yedi kisilik".
# The first mention inside the schema range (2-9) wins.

_SEAT_WORDS = {
    "iki": 2, "uc": 3, "dort": 4, "bes": 5, "alti": 6, "yedi": 7, "sekiz": 8, "dokuz": 9,
    "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
}  # fmt: skip
_SEATS_RE = re.compile(
    r"(?<![a-z\d.,])(\d{1,2}|" + "|".join(_SEAT_WORDS) + r")\s*-?\s*"
    r"(?:kisilik|koltuk\w*|seater|seats?\b|passengers?\b|people\b|kisi\b)"
)


def parse_min_seats(norm: str) -> int | None:
    """Return the required seat count mentioned in ``norm`` (2-9), or ``None``."""
    for m in _SEATS_RE.finditer(norm):
        token = m.group(1)
        seats = _SEAT_WORDS.get(token) or int(token)
        if _MIN_SEATS <= seats <= _MAX_SEATS:
            return seats
    return None


# ---------------------------------------------------------------------------
# Annual kilometres
# ---------------------------------------------------------------------------
# A "<number> km" counts as yearly mileage only with a per-year word next to it:
# "yilda 20 bin km", "20.000 km/yil", "15k km a year", "20000 km per year".
# A plain "150.000 km yapmis" (odometer) is NOT annual mileage.

_MIN_SEATS, _MAX_SEATS = 2, 9
_MIN_ANNUAL_KM, _MAX_ANNUAL_KM = 1_000, 200_000  # same limits as PreferenceDraft

_KM_AFTER_RE = re.compile(r"^\s*(?:km\b|kilometres?\b|kilometers?\b)")
_PER_YEAR_BEFORE_RE = re.compile(
    r"\b(?:yilda|yillik|yearly|annual\w*|per\s+year|a\s+year|each\s+year"
    r"|every\s+year|her\s+yil|sene\w*)\b[^,.]{0,25}$"
)
_PER_YEAR_AFTER_RE = re.compile(
    r"^\s*(?:(?:per|a|each|every)\s+)?(?:yil\w*|year\w*|yr\b|annual\w*|sene\w*)"
)


def parse_annual_km(norm: str) -> int | None:
    """Return yearly mileage in km mentioned in ``norm``, or ``None``."""
    for m in _NUMBER_RE.finditer(norm):
        km = _KM_AFTER_RE.match(norm[m.end() :])
        if km is None:
            continue
        value = _numeric_value(m.group("num"), _multiplier_of(m.group("mult")))
        if value is None or not _MIN_ANNUAL_KM <= value <= _MAX_ANNUAL_KM:
            continue
        before = norm[max(0, m.start() - 40) : m.start()]
        after = norm[m.end() + km.end() :]
        if _PER_YEAR_BEFORE_RE.search(before) or _PER_YEAR_AFTER_RE.match(after):
            return value
    return None


# ---------------------------------------------------------------------------
# Priorities
# ---------------------------------------------------------------------------
#
# "sadece / yalnizca <criterion>" makes every criterion that is not named "none".
# Each criterion has a list of cue words. A mention makes the criterion "high"; a
# mention followed (or preceded) by an "indifference" cue ("onemli degil",
# "istemiyorum", "don't care about") makes it "none" (weight 0). Criteria that are
# not mentioned stay "medium". "orta / ortalama" keeps it "medium" and "kucuk olsa
# da olur" makes it "low". When a criterion is mentioned several times, the LAST
# mention wins ("guclu olsun ama performans onemli degil" -> none).
#
# Decisions
# - "ekonomik" / "economical" is ambiguous (fuel or price). It is read as
#   fuel_economy only; price intent needs "ucuz", "uygun fiyatli", "butce dostu"...
# - "ucuz" / "cheap" only raises budget_fit; it never produces a budget number.
# - Indifference only counts inside the same clause (split at "," "." "ama" "but"),
#   so "otomatik olsun, bagaj onemli degil" does not leak across the comma.

_PRIORITY_TERMS: dict[str, re.Pattern[str]] = {
    "fuel_economy": re.compile(
        r"\b(?:az\s+yak\w*|yakit\s+tasarruf\w*|tasarruflu\w*|dusuk\s+tuketim\w*"
        r"|yakit\w*\s+az\s+(?:olsun|olan)|yakit\w*\s+(?:cok\s+)?onemli(?!\s+degil)"
        r"|ekonomik\w*|fuel[\s-]+efficien\w*|fuel\s+econom\w*|economical\b"
        r"|low\s+consumption|good\s+mileage|low\s+fuel\s+consumption)"
    ),
    "interior_space": re.compile(
        r"\b(?:genis\w*|ferah\w*|bagaj\w*|spacious\w*|roomy\b|luggage\b|trunk\b"
        r"|boot\s+space|(?:big|large|huge)\s+boot\w*|cargo\b|legroom\b|interior\s+space)"
    ),
    "performance": re.compile(
        r"\b(?:guclu\w*|hizli\w*|hiz\b|performans\w*|powerful\b|performance\b|fast\b"
        r"|sportif\w*|sporty\b|seri\b|motor\s+gucu\w*|beygir\w*|cekis\w*"
        r"|(?<!alim\s)(?:gucte\b|gucu\b|guc\b))"
    ),
    "safety": re.compile(r"\b(?:guvenli\w*|guvenlik\w*|safe(?:ty|r|st)?\b)"),
    "budget_fit": re.compile(
        r"\b(?:ucuz\w*|uygun\s+fiyat\w*|butce\s+dostu|budget[\s-]+friendly|affordabl\w*"
        r"|cheap\w*|inexpensive\b|low\s+price)"
    ),
}

_CLAUSE_SPLIT_RE = re.compile(r"\s*(?:(?<!\d)[.,]|[.,](?!\d)|\b(?:ama|fakat|but|however)\b)\s*")
# "Not important / not wanted", one phrase per entry (folded text), said AFTER the
# criterion. Add new wordings here.
_INDIFFERENT_PHRASES = (
    # onemli / onem
    r"onemli\s+degil", r"onemsiz", r"onemsemiyor\w*", r"onemsemem", r"onemi\s+yok",
    r"onem\s+vermiyor\w*", r"onem\s+vermem", r"onemli\s+bulmuyor\w*", r"muhim\s+degil",
    r"oncelik\s+degil", r"onceligim\s+degil",
    # umursamamak
    r"umurumda\s+degil", r"umursam\w*", r"takmiyor\w*", r"takmam", r"bakmiyor\w*",
    r"bakmam", r"ilgilenmiyor\w*", r"ilgilendirmiyor\w*", r"ilgilendirmez",
    r"derdim\s+degil", r"derdinde\s+degil\w*", r"pesinde\s+degil\w*",
    r"merakli(?:si)?\s+degil\w*", r"bos\s*ver\w*",
    # fark / sorun
    r"fark\s*etmez", r"fark\s*etmiyor", r"farki\s+yok", r"sorun\s+degil",
    r"sorun\s+olmaz", r"dert\s+degil",
    # gerek / sart / ihtiyac
    r"gerek\s+yok", r"gerek\s+degil", r"sart\s+yok", r"sart\s+degil", r"gerekli\s+degil",
    r"gerekmiyor", r"gerekmez", r"lazim\s+degil", r"ihtiyac(?:im|imiz)?\s+yok",
    r"beklentim\s+yok", r"olmasa\s+da\s+(?:olur|olabilir|idare\s+eder|yeter)",
    # istememek
    r"istemiyor\w*", r"istemem", r"istemeyiz", r"aramiyor\w*", r"beklemiyor\w*",
    r"dusunmuyor\w*", r"sevmiyor\w*", r"sevmem", r"hoslanmiyor\w*", r"hoslanmam",
    r"tercih\s+etmiyor\w*", r"tercih\s+etmem", r"almam", r"almayacagim",
    # English
    r"not\s+(?:that\s+|very\s+|really\s+)?important", r"unimportant", r"irrelevant",
    r"doesn\s+t\s+matter", r"does\s+not\s+matter", r"not\s+a\s+priority", r"no\s+priority",
    r"not\s+needed", r"not\s+necessary", r"not\s+required", r"not\s+a\s+concern",
    r"not\s+a\s+big\s+deal", r"no\s+big\s+deal",
)  # fmt: skip
_INDIFFERENT_CORE = "(?:" + "|".join(_INDIFFERENT_PHRASES) + ")"
_INDIFFERENT_RE = re.compile(rf"\b{_INDIFFERENT_CORE}\b")
# Words that only count when they are ruled out ("fiyat onemsiz", "yakit onemli degil").
_RULED_OUT_ONLY_TERMS: dict[str, re.Pattern[str]] = {
    "fuel_economy": re.compile(r"\byakit\w*(?!\s+(?:tip|tur|fark))"),
    "budget_fit": re.compile(r"\b(?:fiyat\w*|price\b)"),
}
# At most this many words may sit between a term and its indifference cue.
_MAX_GAP_WORDS = 3
# Any of these between the two means the cue is about something else, or that the
# sentence asks FOR the criterion ("guvenlikten odun vermek istemiyorum").
_GAP_STOP_RE = re.compile(
    r"\b(?:olsun|olmali|istiyorum|ariyorum|lazim|odun|taviz|vazgec\w*|kaybet\w*"
    r"|kucuk|dar|yavas|zayif|dusuk|yetersiz|pahali|olmayan\w*|olmazsa|olmadan|benzin\w*|dizel\w*|mazot\w*|hibrit\w*"
    r"|elektrik\w*|suv\w*|sedan\w*|hatchback\w*|wagon\w*|mpv|otomatik\w*|manuel\w*)\b"
)
# "kucuk bagaj istemiyorum" rejects a SMALL boot, so the criterion still matters.
_DIMINISHED_BEFORE_RE = re.compile(r"\b(?:kucuk|dar|yavas|zayif|dusuk|yetersiz|az)\s+(?:bir\s+)?$")
_LIST_WORDS = frozenset({"ve", "veya", "and", "or"})
# English puts these BEFORE the criterion.
_INDIFFERENT_BEFORE_PHRASES = (
    r"don\s+t\s+care", r"dont\s+care", r"do\s+not\s+care", r"couldn\s+t\s+care\s+less",
    r"no\s+need\s+for", r"don\s+t\s+need", r"dont\s+need", r"do\s+not\s+need",
    r"don\s+t\s+want", r"dont\s+want", r"do\s+not\s+want", r"not\s+looking\s+for",
    r"not\s+interested\s+in", r"not\s+(?:very\s+|that\s+)?(?:worried|concerned|bothered|fussed)",
)  # fmt: skip
_INDIFFERENT_BEFORE_RE = re.compile(
    rf"\b(?:{'|'.join(_INDIFFERENT_BEFORE_PHRASES)})\s+(?:about\s+|for\s+|with\s+|in\s+)?"
    r"(?:(?:the|a|an|any|good|great)\s+)?(?:\w+\s+(?:and|or)\s+)*$"
)


def _is_ruled_out(clause: str, start: int, end: int) -> bool:
    """Is the term at ``clause[start:end]`` said to be unimportant or unwanted?"""
    if _INDIFFERENT_BEFORE_RE.search(clause[:start]):
        return True
    cue = _INDIFFERENT_RE.search(clause, end)
    if cue is None or _DIMINISHED_BEFORE_RE.search(clause[:start]):
        return False
    gap = clause[end : cue.start()]
    if _GAP_STOP_RE.search(gap):
        return False
    words = gap.split()
    # "guclu ve hizli onemli degil": list items share the cue and do not count.
    while len(words) >= 2 and words[0] in _LIST_WORDS:
        words = words[2:]
    # The rest of a two-word term ("yakit tasarrufu", "luggage space") is allowed.
    return len(words) <= _MAX_GAP_WORDS


# Must sit right before a criterion, so "sadece benzinli" or "sadece otomatik"
# (filters) leave the priorities alone.
_ONLY_BEFORE_RE = re.compile(r"\b(?:sadece|yalnizca)\s+(?:(?:cok|daha|biraz|en|yakit\w*)\s+){0,2}$")


def _says_only(norm: str) -> bool:
    """Does ``norm`` say that only the named criteria matter?"""
    for clause in _CLAUSE_SPLIT_RE.split(norm):
        for name, pattern in _PRIORITY_TERMS.items():
            for m in pattern.finditer(clause):
                if (
                    _ONLY_BEFORE_RE.search(clause[: m.start()])
                    and _level_of(name, clause, m.start(), m.end()) is Priority.high
                    and not re.search(r"\bdegil\b", clause[m.end() :])  # "sadece ucuz degil"
                ):
                    return True
    return False


# "performans orta olsun", "guvenligi ortalama olsa da yeterli": medium, not high.
# Only listed words may sit between, and "orta boy" / "orta segment" do not count.
_MIDDLING = r"(?:orta|ortalama|normal|makul|standart)"
_MEDIUM_AFTER_RE = re.compile(
    r"^(?:\s+(?:ve|veya)\s+\w+)?"
    r"(?:\s+(?:space|alani|hacmi|seviyesi|duzeyi|da|de|biraz|sadece))*"
    rf"\s+{_MIDDLING}(?=\s*$|\s+(?:olsun|olsa|olmasi|olabilir|yeter\w*|kalsin|da\b|de\b"
    r"|bir\s+(?:seviye|duzey|derece)\w*|seviye\w*|duzey\w*|derece\w*))"
)
_MEDIUM_BEFORE_RE = re.compile(
    rf"\b(?:{_MIDDLING}|average|moderate|medium)\s+"
    r"(?:(?:seviyede|duzeyde|derecede|bir)\s+){0,2}$"
)
# English puts it after: "performance can be average".
_MEDIUM_AFTER_EN_RE = re.compile(
    r"^\s+(?:(?:can|could|may)\s+be|is\s+(?:fine\s+if\s+)?)\s*(?:just\s+)?"
    r"(?:average|moderate|medium|ok|okay)\b"
)
# "cok hizli olmasina gerek yok" waives only the EXTRA amount: low, not none.
_DEGREE = r"(?:cok|asiri|fazla|o\s+kadar)"
_BIG = r"(?:buyuk|genis|guclu|hizli|yuksek)"
_DEGREE_BEFORE_RE = re.compile(rf"\b{_DEGREE}\s+(?:{_BIG}\s+(?:bir\s+)?)?$")
_DEGREE_AFTER_RE = re.compile(rf"^\s+{_DEGREE}\s+{_BIG}\b")
_NOT_TOO_RE = re.compile(rf"^(?:\s+{_DEGREE}\s+{_BIG})?\s+(?:olmasin|olmamali)\b")
# "bagaj kucuk olsa da olur": a weak value is acceptable, so the criterion is low.
_WEAK = r"(?:kucuk|dar|dusuk|zayif|yavas|az)"
_ACCEPTABLE = (
    r"(?:(?:olsa\s+)?(?:da|de)\s+(?:olur|olabilir|yeter\w*|idare\s+eder)"
    r"|olsa\s+(?:da\s+)?(?:sorun|dert)\s+(?:degil|olmaz|yok)|olabilir)\b"
)
_LOW_AFTER_RE = re.compile(
    r"^(?:\s+(?:space|alani|hacmi|seviyesi|duzeyi|biraz|cok|daha))*"
    rf"\s+{_WEAK}\s+{_ACCEPTABLE}"
)
_LOW_BEFORE_RE = re.compile(rf"\b{_WEAK}\s+(?:bir\s+)?$")
_ACCEPTABLE_AFTER_RE = re.compile(rf"^\s+{_ACCEPTABLE}")


def _level_of(name: str, clause: str, start: int, end: int) -> Priority:
    """How much does the text say the term at ``clause[start:end]`` matters?"""
    before, after = clause[:start], clause[end:]
    by_degree = bool(_DEGREE_BEFORE_RE.search(before) or _DEGREE_AFTER_RE.match(after))
    if _is_ruled_out(clause, start, end):
        return Priority.low if by_degree else Priority.none
    # "cok hizli olmasin", "hizli olmasin" (but "bagaj kucuk olmasin" asks for space).
    if (by_degree or name == "performance") and _NOT_TOO_RE.match(after):
        return Priority.low
    if _LOW_AFTER_RE.match(after) or (
        _LOW_BEFORE_RE.search(before) and _ACCEPTABLE_AFTER_RE.match(after)
    ):
        return Priority.low
    if (
        _MEDIUM_AFTER_RE.match(after)
        or _MEDIUM_AFTER_EN_RE.match(after)
        or _MEDIUM_BEFORE_RE.search(before)
    ):
        return Priority.medium
    return Priority.high


def _priority_levels(norm: str) -> dict[str, Priority]:
    """Return only the criteria that ``norm`` says something about."""
    levels: dict[str, Priority] = {}
    for clause in _CLAUSE_SPLIT_RE.split(norm):
        for name, pattern in _PRIORITY_TERMS.items():
            for m in pattern.finditer(clause):
                levels[name] = _level_of(name, clause, m.start(), m.end())
        for name, pattern in _RULED_OUT_ONLY_TERMS.items():
            if any(_is_ruled_out(clause, m.start(), m.end()) for m in pattern.finditer(clause)):
                levels[name] = Priority.none
    if _says_only(norm):
        for name in _PRIORITY_TERMS:
            levels.setdefault(name, Priority.none)
    return levels


def parse_priorities(norm: str) -> ScoringPriorities:
    """Return importance levels read from ``norm``; unmentioned ones stay medium."""
    return ScoringPriorities(**_priority_levels(norm))


# ---------------------------------------------------------------------------
# Explicit statements, applied on top of any extraction
# ---------------------------------------------------------------------------

_FILTER_TERMS: dict[str, tuple[re.Pattern[str], ...]] = {
    "transmission": (_AUTOMATIC_RE, _MANUAL_RE),
    "fuel_types": tuple(_FUEL_TERMS.values()),
    "body_types": tuple(_BODY_TERMS.values()),
}


def _rules_out_or_waives(norm: str, pattern: re.Pattern[str]) -> bool:
    """Is any mention of ``pattern`` rejected or only optional?"""
    if any(_OPTIONAL_AFTER_RE.match(norm[m.end() :]) for m in pattern.finditer(norm)):
        return True
    return any(negated for _, negated in _classify_matches(norm, pattern, list_aware=True))


def apply_text_rules(text: str, result: TextExtractionResult) -> TextExtractionResult:
    """Return ``result`` with what ``text`` states explicitly enforced.

    The AI and the rule parser must agree on plain statements, so these are
    decided in code: ruled-out, "low" and "medium" priorities, "sadece ...", and
    rejected or optional filters. A criterion the text stresses but the extractor
    left at "medium" becomes "high"; other judgements of the extractor are kept.
    """
    norm = normalize_text(text)
    parsed = parse_preferences_text(text).preference
    draft = result.preference
    updates: dict[str, object] = {}

    # Sums and shared units are calculated here: the AI layer drops any number the
    # user did not literally write.
    read_budget = (parsed.budget_min_try, parsed.budget_max_try) != (None, None)
    if _is_composed_budget(norm) and read_budget:
        updates["budget_min_try"] = parsed.budget_min_try
        updates["budget_max_try"] = parsed.budget_max_try
    if parsed.budget_unlimited:
        updates["budget_unlimited"] = True
        updates["budget_max_try"] = None

    levels = _priority_levels(norm)
    if not _says_only(norm):
        levels = {
            name: level
            for name, level in levels.items()
            if level is not Priority.high or getattr(draft.priorities, name) is Priority.medium
        }
    if levels:
        updates["priorities"] = draft.priorities.model_copy(update=levels)
    for field, patterns in _FILTER_TERMS.items():
        if any(_rules_out_or_waives(norm, pattern) for pattern in patterns):
            updates[field] = getattr(parsed, field)

    preference = draft.model_copy(update=updates)
    return result.model_copy(
        update={
            "preference": preference,
            "missing_fields": preference.missing_required_fields(),
        }
    )


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def _build_draft(text: str) -> PreferenceDraft:
    if not isinstance(text, str):
        return PreferenceDraft()
    norm = normalize_text(text)
    language = detect_language(text)
    budget_min, budget_max = parse_budget(norm)
    fields: dict[str, object] = {
        "language": language,
        "budget_min_try": budget_min,
        "budget_max_try": budget_max,
        "budget_unlimited": is_budget_unlimited(norm),
        "transmission": parse_transmission(norm),
        "fuel_types": parse_fuel_types(norm, language),
        "body_types": parse_body_types(norm),
        "usage_type": parse_usage_type(norm),
        "min_seats": parse_min_seats(norm),
        "annual_km": parse_annual_km(norm),
        "priorities": parse_priorities(norm),
    }
    return PreferenceDraft(**fields)


def parse_preferences_text(text: str) -> TextExtractionResult:
    """Extract a ``PreferenceDraft`` from Turkish or English free text.

    Never raises. Empty, meaningless or non-string input gives an empty draft with
    ``missing_fields == ["budget_max_try"]``. The result is always ``method="rule"``.
    """
    try:
        draft = _build_draft(text)
    except Exception:  # noqa: BLE001 - the fallback parser must never fail
        draft = PreferenceDraft()
    return TextExtractionResult(
        preference=draft,
        missing_fields=draft.missing_required_fields(),
        method="rule",
    )
