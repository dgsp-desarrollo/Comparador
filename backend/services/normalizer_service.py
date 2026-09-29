"""Name normalization pipeline for person name comparison.

Provides a composable pipeline of pure functions that transform
person names into a canonical uppercase form suitable for fuzzy
matching. Each step is independently reusable; normalize() composes
them in the prescribed order.

Beyond generic string cleaning, the pipeline is aware of how Spanish
personal names are written in payroll records: professional titles
(``LIC``, ``ING``), surname particles (``DE LA``, ``DEL``) and the
abbreviations and hypocorisms the same person is recorded under in
different systems (``MA`` / ``MARIA``, ``PEPE`` / ``JOSE``).
"""

import re
from typing import Optional

from unidecode import unidecode

# ---------------------------------------------------------------------------
# Compiled regex patterns
# ---------------------------------------------------------------------------

_RE_SPECIAL = re.compile(r"[^A-Z0-9 ]")
_RE_SPACES = re.compile(r"\s+")
_RE_PUNCTUATION = re.compile(r"""[.,;:!?¡¿'"()\[\]{}<>@#$%^&*_~`´¨]""")

# ---------------------------------------------------------------------------
# Domain vocabularies
# ---------------------------------------------------------------------------

#: Professional titles and honorifics that prefix a name in payroll exports.
#: They carry no identity information, so they are dropped before matching.
TITLES: frozenset[str] = frozenset(
    {
        "LIC", "LICDA", "LICENCIADO", "LICENCIADA",
        "ING", "INGA", "INGENIERO", "INGENIERA",
        "DR", "DRA", "DOCTOR", "DOCTORA",
        "MTRO", "MTRA", "MAESTRO", "MAESTRA",
        "PROF", "PROFA", "PROFR", "PROFRA", "PROFESOR", "PROFESORA",
        "CP", "CPA", "CONTADOR", "CONTADORA",
        "ARQ", "ARQUITECTO", "ARQUITECTA",
        "SR", "SRA", "SRTA", "DON", "DONA",
        "TEC", "TSU", "MVZ", "QFB", "LAE", "LI", "LAI",
    }
)

#: Surname particles. They are extremely common and highly repetitive, so
#: they inflate the similarity between unrelated people while adding almost
#: no discriminating power. Dropped only when enough real tokens remain.
PARTICLES: frozenset[str] = frozenset(
    {
        "DE", "DEL", "LA", "LAS", "LOS", "Y", "E",
        "DA", "DAS", "DO", "DOS", "DI", "DELLA",
        "VAN", "VON", "VANDER",
    }
)

#: Hypocorisms and standard abbreviations -> canonical given name.
#: Applied token by token so ``MA GPE`` and ``MARIA GUADALUPE`` converge.
NICKNAMES: dict[str, str] = {
    # Abbreviations common in Mexican / Latin American payroll records
    "MA": "MARIA",
    "GPE": "GUADALUPE",
    "FCO": "FRANCISCO",
    "ANTO": "ANTONIO",
    "RDO": "RICARDO",
    "MGL": "MIGUEL",
    # Hypocorisms
    "PEPE": "JOSE",
    "CHEPE": "JOSE",
    "PACO": "FRANCISCO",
    "PANCHO": "FRANCISCO",
    "MEMO": "GUILLERMO",
    "LUPE": "GUADALUPE",
    "LUPITA": "GUADALUPE",
    "TONO": "ANTONIO",
    "BETO": "ALBERTO",
    "CHUY": "JESUS",
    "LALO": "EDUARDO",
    "NACHO": "IGNACIO",
    "CHAVA": "SALVADOR",
    "MOY": "MOISES",
    "RAFA": "RAFAEL",
    "MANOLO": "MANUEL",
    "CHELO": "CONSUELO",
    "CHARO": "ROSARIO",
    "PILI": "PILAR",
    "ALEX": "ALEJANDRO",
}

#: Placeholder tokens that mean "no data" rather than a person's name.
#: Without this, two blank or filler cells normalize to the same value and
#: match each other as a perfect hit.
PLACEHOLDERS: frozenset[str] = frozenset(
    {
        "NA", "N A", "NAN", "ND", "N D", "NULL", "NONE", "NIL",
        "SIN NOMBRE", "SIN DATO", "SIN DATOS", "VACIO", "DESCONOCIDO",
        "XXX", "XXXX", "XXXXX", "0", "00", "000",
    }
)


# ---------------------------------------------------------------------------
# Pipeline steps
# ---------------------------------------------------------------------------


def to_upper(text: str) -> str:
    """Convert all lowercase characters to uppercase."""
    return text.upper()


def remove_accents(text: str) -> str:
    """Replace accented characters using unidecode (e -> e, n -> n)."""
    return unidecode(text)


def remove_special_chars(text: str) -> str:
    """Replace characters that are not letters, digits, or spaces with a space.

    Replacing with a space (rather than removing) prevents merged tokens:
    ``Juan-Perez`` -> ``JUAN PEREZ`` instead of ``JUANPEREZ``.
    """
    return _RE_SPECIAL.sub(" ", text)


def collapse_spaces(text: str) -> str:
    """Replace multiple consecutive whitespace characters with a single space."""
    return _RE_SPACES.sub(" ", text)


def remove_punctuation(text: str) -> str:
    """Remove punctuation characters, keeping only letters, numbers, and spaces.

    .. deprecated::
        Kept for backwards compatibility only. ``remove_special_chars``
        already strips every character this pattern targets, so running it
        afterwards is a no-op. It is no longer part of ``normalize``.
    """
    return _RE_PUNCTUATION.sub("", text)


def trim(text: str) -> str:
    """Strip leading and trailing whitespace."""
    return text.strip()


def remove_titles(text: str) -> str:
    """Drop professional titles and honorifics (``LIC``, ``ING``, ``SRA``).

    A title is never part of a person's identity, so it is dropped as long as
    at least one real token survives; a record consisting of nothing but a
    title is left untouched rather than emptied out.
    """
    tokens = text.split()
    kept = [t for t in tokens if t not in TITLES]
    return " ".join(kept) if kept else text


def remove_particles(text: str) -> str:
    """Drop surname particles (``DE``, ``DE LA``, ``DEL``, ``VAN``).

    Applied identically to both sides of a comparison, so ``JOSE DE LA CRUZ``
    and ``JOSE CRUZ`` converge. Particles are only removed while at least two
    tokens remain, protecting short names built from particles such as
    ``DE LA O``.
    """
    tokens = text.split()
    kept = [t for t in tokens if t not in PARTICLES]
    return " ".join(kept) if len(kept) >= 2 else text


def expand_nicknames(text: str) -> str:
    """Map hypocorisms and abbreviations to their canonical given name."""
    tokens = text.split()
    return " ".join(NICKNAMES.get(t, t) for t in tokens)


def is_placeholder(text: str) -> bool:
    """Return True when a *normalized* value is a "no data" marker, not a name.

    Catches blank cells, filler dashes and sentinels like ``N/A`` or ``XXX``
    that would otherwise normalize to the same value and match each other
    as a perfect hit.
    """
    return not text or text in PLACEHOLDERS


# ---------------------------------------------------------------------------
# Composed pipeline
# ---------------------------------------------------------------------------


def normalize(name: Optional[str]) -> str:
    """Apply the full normalization pipeline to a name string.

    Pipeline order::

        to_upper -> remove_accents -> remove_special_chars -> collapse_spaces
        -> trim -> remove_titles -> remove_particles -> expand_nicknames

    ``remove_punctuation`` is no longer applied: ``remove_special_chars``
    already removes every character it targeted.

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

    s = to_upper(name)
    s = remove_accents(s)
    s = remove_special_chars(s)
    s = collapse_spaces(s)
    s = trim(s)
    s = remove_titles(s)
    s = remove_particles(s)
    s = expand_nicknames(s)
    return s
