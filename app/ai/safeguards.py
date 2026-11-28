"""Output and input safeguards for the AI layer (M4, T35).

* ``find_unsupported_numbers``: rejects AI text that mentions numbers which
  are not present in the facts sent to the model (hallucination guard, NFR-01).
* ``sanitize_user_text`` / ``wrap_untrusted``: length limit and delimiters for
  free user text before it reaches a prompt (prompt-injection mitigation).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from typing import Any

MAX_USER_TEXT_CHARS = 2000  # api-contract.md: text is 1-2000 characters
MAX_PROMPT_CHARS = 8000

# Numbers that are always allowed: the 0-100 score scale.
ALWAYS_ALLOWED_NUMBERS = frozenset({0.0, 100.0})

_NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)*")
_UNTRUSTED_TAG_RE = re.compile(r"</?\s*user_text\s*>", re.IGNORECASE)


class InputTooLongError(ValueError):
    """Raised when user text exceeds ``MAX_USER_TEXT_CHARS``."""


# --- Hallucination guard -----------------------------------------------------


def _interpretations(token: str) -> set[float]:
    """Possible values of a number token in TR or EN notation.

    "1.500.000" / "1,500,000" -> 1500000; "4.5" / "4,5" -> 4.5 (and 45).
    """
    parts = re.split(r"[.,]", token)
    values = {float("".join(parts))}
    if len(parts) > 1:
        values.add(float(f"{''.join(parts[:-1])}.{parts[-1]}"))
    return values


def _numbers_in_text(text: str) -> Iterable[tuple[str, set[float]]]:
    for match in _NUMBER_RE.finditer(text):
        token = match.group().rstrip(".,")
        yield token, _interpretations(token)


def _normalize(value: float) -> float:
    return round(value, 1)


def allowed_numbers(facts: Any) -> set[float]:
    """Every number in ``facts`` (including numbers inside strings).

    Floats are also allowed rounded to an integer, since templates and models
    write 86.4 as "86".
    """
    allowed: set[float] = {_normalize(v) for v in ALWAYS_ALLOWED_NUMBERS}

    def add(value: float) -> None:
        allowed.add(_normalize(value))
        allowed.add(_normalize(round(value)))

    def walk(node: Any) -> None:
        if isinstance(node, bool) or node is None:
            return
        if isinstance(node, (int, float)):
            add(float(node))
        elif isinstance(node, str):
            for _, values in _numbers_in_text(node):
                for value in values:
                    add(value)
        elif isinstance(node, dict):
            for value in node.values():
                walk(value)
        elif isinstance(node, (list, tuple, set)):
            for value in node:
                walk(value)

    walk(facts)
    return allowed


def find_unsupported_numbers(text: str, facts: Any) -> list[str]:
    """Number tokens in ``text`` that do not appear anywhere in ``facts``."""
    allowed = allowed_numbers(facts)
    return [
        token
        for token, values in _numbers_in_text(text)
        if not any(_normalize(value) in allowed for value in values)
    ]


# --- Input safeguards --------------------------------------------------------


def sanitize_user_text(text: str, max_chars: int = MAX_USER_TEXT_CHARS) -> str:
    """Remove control characters, collapse whitespace and enforce a length limit."""
    cleaned = "".join(
        " " if unicodedata.category(char) == "Cc" else char for char in text
    )
    cleaned = " ".join(cleaned.split())
    if len(cleaned) > max_chars:
        raise InputTooLongError(
            f"Text is too long ({len(cleaned)} > {max_chars} characters)."
        )
    return cleaned


def wrap_untrusted(text: str) -> str:
    """Put user text between delimiters the model is told never to obey.

    Any delimiter tags inside the text are removed so the user cannot close
    the block early.
    """
    return f"<user_text>\n{_UNTRUSTED_TAG_RE.sub('', text)}\n</user_text>"
