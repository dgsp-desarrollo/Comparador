"""Name comparison engine using exact and fuzzy matching.

Provides a two-phase comparison strategy: first attempt exact matching on
normalized names, then fall back to fuzzy matching. Results are classified
into status tiers based on configurable similarity thresholds.

The report is a full reconciliation of both lists: every name in
*list_viejo* produces a row, and every name in *list_nuevo* that was never
claimed produces a ``Solo en Sistema Nuevo`` row, so additions to the new
system are as visible as removals from the old one.
"""

from typing import Optional

import numpy as np
from rapidfuzz import fuzz, process

from .normalizer_service import is_placeholder, normalize

# ---------------------------------------------------------------------------
# Defaults and constants
# ---------------------------------------------------------------------------

DEFAULT_THRESHOLDS = {
    "exacta": 90,
    "probable": 80,
    "revision": 60,
}

#: Floor below which a candidate is not considered a match at all. Kept in
#: sync with the ``revision`` threshold so lowering that threshold actually
#: widens the search instead of being silently capped.
DEFAULT_MIN_SCORE = 50

#: ``token_set_ratio`` scores a subset match as a perfect 100 ("JUAN PEREZ"
#: inside "JUAN PEREZ GOMEZ"). That is the behaviour we want for a missing
#: second surname, but it must not outrank a genuine full match, so it is
#: discounted slightly.
SET_RATIO_WEIGHT = 0.95

STATUS_EXACTA = "Coincidencia Exacta"
STATUS_PROBABLE = "Coincidencia Probable"
STATUS_REVISION = "Revisión Manual"
STATUS_NO_ENCONTRADO = "No Encontrado"
STATUS_SOLO_NUEVO = "Solo en Sistema Nuevo"


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------


def _has_multiple_tokens(text: str) -> bool:
    """True when a normalized name has at least two tokens."""
    return len(text.split()) >= 2


def similarity(a: str, b: str) -> float:
    """Score two *already normalized* names in the range [0, 100].

    Combines two RapidFuzz scorers:

    * ``token_sort_ratio`` handles reordered names
      (``PEREZ JUAN`` vs ``JUAN PEREZ``).
    * ``token_set_ratio`` handles names where one side carries extra tokens
      (``JUAN PEREZ`` vs ``JUAN PEREZ GOMEZ``) — by far the most common
      discrepancy between two payroll systems, since one may store both
      surnames and the other only the first.

    The set ratio is only trusted when both names have at least two tokens;
    for a single token it would match almost anything sharing that token.
    """
    if not a or not b:
        return 0.0
    if a == b:
        return 100.0

    sort_score = fuzz.token_sort_ratio(a, b)
    if _has_multiple_tokens(a) and _has_multiple_tokens(b):
        set_score = fuzz.token_set_ratio(a, b) * SET_RATIO_WEIGHT
        return max(sort_score, set_score)
    return sort_score


def _score_matrix(rows: list[str], cols: list[str]) -> np.ndarray:
    """Build the full ``rows x cols`` similarity matrix.

    Uses ``process.cdist``, which evaluates the scorers in vectorized,
    multi-threaded C rather than a Python loop.
    """
    if not rows or not cols:
        return np.zeros((len(rows), len(cols)), dtype=np.float32)

    sort_m = process.cdist(
        rows, cols, scorer=fuzz.token_sort_ratio, workers=-1, dtype=np.float32
    )
    set_m = process.cdist(
        rows, cols, scorer=fuzz.token_set_ratio, workers=-1, dtype=np.float32
    )

    # Only trust the set ratio where both sides have >= 2 tokens.
    rows_multi = np.array([_has_multiple_tokens(r) for r in rows])[:, None]
    cols_multi = np.array([_has_multiple_tokens(c) for c in cols])[None, :]
    trust_set = rows_multi & cols_multi

    return np.where(trust_set, np.maximum(sort_m, set_m * SET_RATIO_WEIGHT), sort_m)


# ---------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------


def _classify(similarity_score: float, thresholds: Optional[dict] = None) -> str:
    """Map a similarity score to a human-readable status label."""
    t = thresholds or DEFAULT_THRESHOLDS
    if similarity_score >= t["exacta"]:
        return STATUS_EXACTA
    if similarity_score >= t["probable"]:
        return STATUS_PROBABLE
    if similarity_score >= t["revision"]:
        return STATUS_REVISION
    return STATUS_NO_ENCONTRADO


def build_summary(results: list[dict], descartados: Optional[dict] = None) -> dict:
    """Count results by status. Shared by the compare and export endpoints."""
    counts = {
        STATUS_EXACTA: 0,
        STATUS_PROBABLE: 0,
        STATUS_REVISION: 0,
        STATUS_NO_ENCONTRADO: 0,
        STATUS_SOLO_NUEVO: 0,
    }
    for r in results:
        if r["status"] in counts:
            counts[r["status"]] += 1
        else:
            counts[STATUS_NO_ENCONTRADO] += 1

    d = descartados or {}
    return {
        "total": len(results),
        "exacta": counts[STATUS_EXACTA],
        "probable": counts[STATUS_PROBABLE],
        "revision": counts[STATUS_REVISION],
        "no_encontrado": counts[STATUS_NO_ENCONTRADO],
        "solo_en_nuevo": counts[STATUS_SOLO_NUEVO],
        "descartados_viejo": d.get("viejo", 0),
        "descartados_nuevo": d.get("nuevo", 0),
    }


# ---------------------------------------------------------------------------
# Main comparison
# ---------------------------------------------------------------------------


def compare(
    list_viejo: list[str],
    list_nuevo: list[str],
    thresholds: Optional[dict] = None,
) -> dict:
    """Compare two name lists using exact then fuzzy matching.

    Strategy:

    1. **Discard non-names** — blank cells and placeholders (``N/A``,
       ``XXX``, ``---``) are dropped from both lists before matching. Two
       blank cells normalize to the same empty string and would otherwise
       be reported as a perfect match.
    2. **Exact first (one-to-one)** — exact matches on normalized forms are
       assigned first. Each name from *list_nuevo* can be claimed only once,
       so duplicates in *list_viejo* will not steal another person's match.
    3. **Fuzzy on the rest** — remaining names are scored against the unused
       pool with :func:`similarity`, best matches claiming their target first.
    4. **Leftovers** — unmatched *list_viejo* names become ``No Encontrado``;
       unclaimed *list_nuevo* names become ``Solo en Sistema Nuevo``.

    Parameters
    ----------
    list_viejo, list_nuevo : list[str]
        The legacy list and the new list to reconcile against it.
    thresholds : dict or None
        Optional overrides for ``exacta``, ``probable`` and ``revision``.

    Returns
    -------
    dict
        ``{"results": list[dict], "summary": dict}``. Each result row has
        ``nombre_viejo``, ``nombre_nuevo``, ``similarity`` and ``status``.
    """
    t = thresholds or DEFAULT_THRESHOLDS
    min_score = min(DEFAULT_MIN_SCORE, t.get("revision", DEFAULT_MIN_SCORE))

    # --- Phase 0: normalize and discard non-names ---------------------------
    viejo: list[tuple[str, str]] = []  # (original, normalized)
    descartados_viejo = 0
    for raw in list_viejo:
        norm = normalize(raw)
        if is_placeholder(norm):
            descartados_viejo += 1
        else:
            viejo.append((raw, norm))

    nuevo: list[tuple[str, str]] = []
    descartados_nuevo = 0
    for raw in list_nuevo:
        norm = normalize(raw)
        if is_placeholder(norm):
            descartados_nuevo += 1
        else:
            nuevo.append((raw, norm))

    descartados = {"viejo": descartados_viejo, "nuevo": descartados_nuevo}

    if not viejo and not nuevo:
        return {"results": [], "summary": build_summary([], descartados)}

    n, m = len(viejo), len(nuevo)
    used: set[int] = set()
    result: list[Optional[dict]] = [None] * n

    # --- Phase 1: exact matches (one-to-one) --------------------------------
    # Index the new list by normalized form so this is O(n + m) rather than
    # a nested scan.
    by_norm: dict[str, list[int]] = {}
    for j, (_, norm) in enumerate(nuevo):
        by_norm.setdefault(norm, []).append(j)

    for i, (raw_v, norm_v) in enumerate(viejo):
        bucket = by_norm.get(norm_v)
        while bucket:
            j = bucket.pop(0)
            if j in used:
                continue
            used.add(j)
            result[i] = {
                "nombre_viejo": raw_v,
                "nombre_nuevo": nuevo[j][0],
                "similarity": 100.0,
                "status": _classify(100.0, thresholds),
            }
            break

    # --- Phase 2: fuzzy-match the rest (one-to-one on the remaining pool) ---
    pending_v = [i for i in range(n) if result[i] is None]
    pending_n = [j for j in range(m) if j not in used]

    if pending_v and pending_n:
        matrix = _score_matrix(
            [viejo[i][1] for i in pending_v],
            [nuevo[j][1] for j in pending_n],
        )

        # Every pair above the floor, best first — the best match claims its
        # target, and losers fall through to the next-best available one.
        hits = np.argwhere(matrix >= min_score)
        if hits.size:
            scores = matrix[hits[:, 0], hits[:, 1]]
            for k in np.argsort(-scores, kind="stable"):
                ri, ci = hits[k]
                i, j = pending_v[ri], pending_n[ci]
                if result[i] is not None or j in used:
                    continue
                score = float(scores[k])
                used.add(j)
                result[i] = {
                    "nombre_viejo": viejo[i][0],
                    "nombre_nuevo": nuevo[j][0],
                    "similarity": round(score, 1),
                    "status": _classify(score, thresholds),
                }

    # --- Phase 3: unmatched rows from the old list --------------------------
    for i in range(n):
        if result[i] is None:
            result[i] = {
                "nombre_viejo": viejo[i][0],
                "nombre_nuevo": "",
                "similarity": 0.0,
                "status": STATUS_NO_ENCONTRADO,
            }

    results: list[dict] = [r for r in result if r is not None]

    # --- Phase 4: names that exist only in the new system -------------------
    for j in range(m):
        if j not in used:
            results.append(
                {
                    "nombre_viejo": "",
                    "nombre_nuevo": nuevo[j][0],
                    "similarity": 0.0,
                    "status": STATUS_SOLO_NUEVO,
                }
            )

    return {"results": results, "summary": build_summary(results, descartados)}
