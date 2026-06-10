"""Name comparison engine using exact and fuzzy matching.

Provides a two-phase comparison strategy: first attempt exact matching on
normalized names, then fall back to fuzzy matching via RapidFuzz
token_sort_ratio. Results are classified into four status tiers based on
configurable similarity thresholds.
"""

from typing import Optional

from rapidfuzz import fuzz

from .normalizer_service import normalize

# ---------------------------------------------------------------------------
# Default thresholds
# ---------------------------------------------------------------------------

DEFAULT_THRESHOLDS = {
    "exacta": 90,
    "probable": 80,
    "revision": 60,
}

# ---------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------


def _classify(similarity: float, thresholds: Optional[dict] = None) -> str:
    """Map a similarity score to a human-readable status label.

    Parameters
    ----------
    similarity : float
        Score in the range [0.0, 100.0].
    thresholds : dict or None
        Override thresholds dict with ``exacta``, ``probable``, and
        ``revision`` keys. Falls back to ``DEFAULT_THRESHOLDS`` when None.

    Returns
    -------
    str
        One of ``"Coincidencia Exacta"``, ``"Coincidencia Probable"``,
        ``"Revisión Manual"``, or ``"No Encontrado"``.
    """
    t = thresholds or DEFAULT_THRESHOLDS
    if similarity >= t["exacta"]:
        return "Coincidencia Exacta"
    if similarity >= t["probable"]:
        return "Coincidencia Probable"
    if similarity >= t["revision"]:
        return "Revisión Manual"
    return "No Encontrado"


# ---------------------------------------------------------------------------
# Main comparison
# ---------------------------------------------------------------------------


def compare(
    list_viejo: list[str],
    list_nuevo: list[str],
    thresholds: Optional[dict] = None,
) -> list[dict]:
    """Compare two name lists using exact then fuzzy matching.

    Strategy:

    1. **Exact first (one-to-one)** — all exact matches on normalized forms
       are assigned first. Each normalized name from *list_nuevo* can be
       claimed only once, so duplicates in *list_viejo* won't steal a match
       from another person.
    2. **Fuzzy on remaining** — remaining *list_viejo* names are matched
       against the unused *list_nuevo* pool via
       ``rapidfuzz.fuzz.token_sort_ratio``, also one-to-one.
    3. **Leftovers** — *list_viejo* names that cannot be matched score ≥ 50
       are marked ``"No Encontrado"``.

    Only candidates with a score ≥ 50 are reported as a match; others are
    marked ``"No Encontrado"``.

    Parameters
    ----------
    list_viejo : list[str]
        The legacy / reference name list.
    list_nuevo : list[str]
        The new name list to match against.
    thresholds : dict or None
        Optional threshold overrides (see ``_classify``).

    Returns
    -------
    list[dict]
        Each dict has keys ``nombre_viejo``, ``nombre_nuevo``,
        ``similarity``, and ``status``.
    """
    if not list_viejo or not list_nuevo:
        return []

    norm_viejo = [normalize(n) for n in list_viejo]
    norm_nuevo = [normalize(n) for n in list_nuevo]

    n = len(list_viejo)
    m = len(list_nuevo)
    used: set[int] = set()
    result: list[dict | None] = [None] * n

    # --- Phase 1: assign all exact matches (one-to-one) ---
    for i, nv in enumerate(norm_viejo):
        for j, nn in enumerate(norm_nuevo):
            if j in used:
                continue
            if nv == nn:
                used.add(j)
                result[i] = {
                    "nombre_viejo": list_viejo[i],
                    "nombre_nuevo": list_nuevo[j],
                    "similarity": 100.0,
                    "status": _classify(100.0, thresholds),
                }
                break

    # --- Phase 2: fuzzy-match the rest (one-to-one on remaining pool) ---
    # Collect (score, viejo_idx, nuevo_idx) for every remaining pair
    candidates: list[tuple[float, int, int]] = []
    for i in range(n):
        if result[i] is not None:
            continue
        nv = norm_viejo[i]
        for j in range(m):
            if j in used:
                continue
            score = fuzz.token_sort_ratio(nv, norm_nuevo[j])
            if score >= 50:
                candidates.append((score, i, j))

    # Sort by score descending — best matches claim their target first
    candidates.sort(key=lambda x: -x[0])

    for score, i, j in candidates:
        if result[i] is not None:
            continue  # already assigned
        if j in used:
            continue  # snatched by a better match
        used.add(j)
        result[i] = {
            "nombre_viejo": list_viejo[i],
            "nombre_nuevo": list_nuevo[j],
            "similarity": round(score, 1),
            "status": _classify(score, thresholds),
        }

    # --- Phase 3: fill unassigned rows ---
    for i in range(n):
        if result[i] is None:
            result[i] = {
                "nombre_viejo": list_viejo[i],
                "nombre_nuevo": "",
                "similarity": 0.0,
                "status": "No Encontrado",
            }

    return result  # type: ignore[return-value]
