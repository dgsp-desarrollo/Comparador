# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Comparador de Personal** — a tool for comparing personnel name lists between two Excel files ("Sistema Viejo" vs "Sistema Nuevo"). Files are uploaded, columns are selected, names are normalized and fuzzy-matched, and results are exported as Excel or CSV.

No authentication, no database, no persistent state — uploaded files are held in a Python in-memory dict keyed by UUID; they are lost on server restart.

## Development Commands

### Backend (FastAPI — Python 3.12+)

```bash
# Install dependencies (from repo root)
pip install -r backend/requirements.txt

# Run dev server (reload on save)
python -m uvicorn backend.main:app --reload --port 8001

# Or directly
python backend/main.py
```

### Frontend (React + Vite + TypeScript)

```bash
cd frontend
npm install
npm run dev        # dev server at http://localhost:5174
npm run build      # type-check then bundle
npm run lint       # ESLint
```

Vite proxies all `/api/*` requests to `http://localhost:8001`, so both servers must be running during development.

## Architecture

```
comparador/
├── backend/
│   ├── main.py                  # FastAPI app, CORS, router registration
│   ├── models/schemas.py        # Pydantic request/response models
│   ├── routers/
│   │   ├── upload.py            # POST /api/upload
│   │   ├── columns.py           # GET /api/columns/{file_id}
│   │   ├── preview.py           # GET /api/preview/{file_id}
│   │   ├── compare.py           # POST /api/compare
│   │   └── export.py            # GET /api/export/{xlsx|csv}
│   └── services/
│       ├── file_service.py      # In-memory file store (uuid → bytes)
│       ├── excel_service.py     # openpyxl: sheet names, parse_sheet
│       ├── normalizer_service.py # Name normalization pipeline
│       ├── comparison_service.py # Exact + RapidFuzz fuzzy matching
│       └── export_service.py    # pandas → xlsx / csv response
└── frontend/
    ├── vite.config.ts           # /api proxy to :8001
    └── src/
        ├── App.tsx              # Main component — upload, column select, compare flow
        └── ResultsPanel.tsx     # Results table, filters, search, export buttons
```

### Data flow

1. **Upload** — two `.xlsx`/`.xls` files POSTed to `/api/upload`; each stored in `file_service._store` by UUID. Returns file IDs, sheet names, row counts, and a 10-row preview.
2. **Column selection** — `GET /api/columns/{file_id}?sheet=...` returns column names for the selected sheet.
3. **Compare** — `POST /api/compare` with both file IDs and chosen column names. The backend pulls the column with `excel_service.extract_column_values()`, then `comparison_service.compare()` normalizes, discards non-names, and matches (exact first, then fuzzy). Scores ≥ 50 are matched; below 50 → "No Encontrado".
4. **Export** — `GET /api/export/xlsx` or `/api/export/csv` re-runs the comparison and streams the file.

### Comparison thresholds (configurable per request)

| Score    | Status               |
|----------|----------------------|
| ≥ 90     | Coincidencia Exacta  |
| ≥ 80     | Coincidencia Probable|
| ≥ 60     | Revisión Manual      |
| < 60     | No Encontrado        |

Thresholds can be overridden in the `POST /api/compare` request body via `thresholds: { exacta, probable, revision }`. The match floor tracks the `revision` threshold, so lowering it actually widens the search.

There is a fifth status that is not score-based: **`Solo en Sistema Nuevo`**, for names present only in the new list (`nombre_viejo` is empty).

### Matching strategy

`comparison_service.compare()` returns `{"results": [...], "summary": {...}}` and is **one-to-one** (each name in *list_nuevo* can only be claimed once):

0. **Discard non-names** — blank cells and placeholders (`N/A`, `XXX`, `nan`) are dropped from both lists first. Without this, two blank cells normalize to the same empty string and match each other at 100%. Counted in `summary.descartados_viejo` / `descartados_nuevo`.
1. Exact matches on normalized forms are assigned first, via a hash index.
2. Remaining names are scored with `comparison_service.similarity()` and sorted descending so the best match claims each target. The score matrix is built with `rapidfuzz.process.cdist` (vectorized, multi-threaded) rather than a Python loop.
3. Unmatched *list_viejo* names become "No Encontrado"; unclaimed *list_nuevo* names are appended as "Solo en Sistema Nuevo".

`similarity()` combines two scorers: `token_sort_ratio` (handles reordered names) and `token_set_ratio` discounted by `SET_RATIO_WEIGHT` (handles a missing second surname — the most common discrepancy between two payroll systems). The set ratio is only trusted when **both** names have ≥ 2 tokens, since for a single token it would match almost anything.

Note that two names differing only in surname order (`MARIA LOPEZ RUIZ` / `MARIA RUIZ LOPEZ`) score 100. That is deliberate — it is what makes `APELLIDO, NOMBRE` columns work.

### Normalization pipeline (`normalizer_service.normalize`)

`to_upper → remove_accents (unidecode) → remove_special_chars → collapse_spaces → trim → remove_titles → remove_particles → expand_nicknames`

The last three steps are Spanish-name-aware, driven by vocabularies in the same module:

- `TITLES` — `LIC`, `ING`, `DRA`, `SRA`… dropped while ≥ 1 real token remains.
- `PARTICLES` — `DE`, `DEL`, `LA`, `VAN`… dropped while ≥ 2 tokens remain (protects names like `DE LA O`).
- `NICKNAMES` — hypocorisms and payroll abbreviations (`PEPE`→`JOSE`, `MA`→`MARIA`, `GPE`→`GUADALUPE`).
- `PLACEHOLDERS` — values that mean "no data"; `is_placeholder()` tests a *normalized* string against it.

`remove_punctuation` is **dead code** kept only for backwards compatibility — `remove_special_chars` already strips every character it targeted. It is no longer in the pipeline.

## Key Constraints

- File size limit: **10 MB** per file (`file_service.MAX_FILE_SIZE`).
- Accepted types: `.xlsx`, `.xls` only.
- Files are stored **in process memory** — no persistence across restarts.
- `parse_sheet` yields `float('nan')` for blank cells, **not** `None`. Always pull columns with `excel_service.extract_column_values()`, which handles that (a bare `is not None` check lets NaN through and it becomes the literal string `"nan"`).
- On Windows, `uvicorn --reload` can leave orphaned worker processes bound to port 8001 that keep serving stale code. If edits don't seem to take effect, check `Get-CimInstance Win32_Process -Filter "Name='python.exe'"` for leftover workers before debugging further.
- The frontend currently uses only the **first sheet** of each file; multi-sheet support is not wired.
