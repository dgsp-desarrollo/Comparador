"""Name normalization pipeline for person name comparison.

Provides a composable pipeline of pure functions that transform
person names into a canonical uppercase form suitable for fuzzy
matching. Each step is independently reusable; normalize() composes
all six in the prescribed order.
"""

import re
from typing import Optional

from unidecode import unidecode

# ---------------------------------------------------------------------------
# Compiled regex patterns
# ---------------------------------------------------------------------------

_RE_SPECIAL = re.compile(r"[^A-Z0-9 ]")
_RE_SPACES = re.compile(r"\s+")
_RE_PUNCTUATION = re.compile(
    r"""[.,;:!?¡¿'"()\[\]{}<>@#\$%^&*_~`´¨]"""
)

# ---------------------------------------------------------------------------
# Pipeline steps
# ---------------------------------------------------------------------------


def to_upper(text: str) -> str:
    """Convert all lowercase characters to uppercase."""
    return text.upper()


def remove_accents(text: str) -> str:
    """Replace accented characters using unidecode (é → e, ñ → n)."""
    return unidecode(text)


def remove_special_chars(text: str) -> str:
    """Replace characters that are not letters, digits, or spaces with a space.

    Replacing with a space (rather than removing) prevents merged tokens:
    ``Juan-Pérez`` → ``JUAN PEREZ`` instead of ``JUANPEREZ``.
    """
    return _RE_SPECIAL.sub(" ", text)


def collapse_spaces(text: str) -> str:
    """Replace multiple consecutive whitespace characters with a single space."""
    return _RE_SPACES.sub(" ", text)


def remove_punctuation(text: str) -> str:
    """Remove punctuation characters, keeping only letters, numbers, and spaces."""
    return _RE_PUNCTUATION.sub("", text)


def trim(text: str) -> str:
    """Strip leading and trailing whitespace."""
    return text.strip()


# ---------------------------------------------------------------------------
# Composed pipeline
# ---------------------------------------------------------------------------


def normalize(name: Optional[str]) -> str:
    """Apply the full normalization pipeline to a name string.

    Pipeline order:
        to_upper → remove_accents → remove_special_chars →
        collapse_spaces → remove_punctuation → trim

    Parameters
    ----------
    name : str or None
        The name string to normalize.

    Returns
    -------
    str
        The normalized canonical form. Returns ``""`` for ``None`` or
        blank input.
    """
    if name is None:
        return ""

    s = name
    s = to_upper(s)
    s = remove_accents(s)
    s = remove_special_chars(s)
    s = collapse_spaces(s)
    s = remove_punctuation(s)
    s = trim(s)
    return s
