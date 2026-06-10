# Tasks: Fase 6 — Exportación de Resultados

## Review Workload Forecast

| Field | Value |
|-------|-------|
| Estimated changed lines | ~100-150 |
| 400-line budget risk | Low |
| Chained PRs recommended | No |
| Suggested split | Single PR |
| Delivery strategy | single-pr |
| Chain strategy | pending |

Decision needed before apply: No
Chained PRs recommended: No
Chain strategy: pending
400-line budget risk: Low

### Suggested Work Units

| Unit | Goal | Likely PR | Notes |
|------|------|-----------|-------|
| 1 | Export service + API + UI download | PR 1 | Single PR — standalone, fully additive change |

## Phase 1: Backend Export Service

- [x] 1.1 Create `backend/services/export_service.py` with `to_xlsx_bytes(results, summary)` building a multi-sheet xlsx (Resultados + Resumen) and `to_csv_string(results)` returning utf-8-sig CSV string
- [x] 1.2 Export both functions from `backend/services/__init__.py`

## Phase 2: Export API Router

- [x] 2.1 Create `backend/routers/export.py` with `GET /api/export/xlsx` and `GET /api/export/csv` — validate files/sheets/columns (same pattern as compare.py), re-run comparison, return StreamingResponse with proper Content-Type and Content-Disposition
- [x] 2.2 Register export router in `backend/main.py` (`app.include_router(export_router)`)

## Phase 3: Frontend Download Buttons

- [x] 3.1 Modify `frontend/src/ResultsPanel.tsx` — add `ExportParams` prop, render "Descargar Excel" and "Descargar CSV" buttons with `descargando` loading state
- [x] 3.2 Modify `frontend/src/App.tsx` — pass `{ file_id_viejo, file_id_nuevo, column_viejo, column_nuevo, sheet_viejo, sheet_nuevo }` from current state as `exportParams` to ResultsPanel

## Phase 4: Verification

- [x] 4.1 Verify: `GET /api/export/xlsx` returns valid .xlsx with Resultados + Resumen sheets
- [x] 4.2 Verify: `GET /api/export/csv` returns valid CSV with utf-8-sig BOM and correct columns
- [x] 4.3 Verify: 404/422 error cases return proper status codes (missing file, invalid sheet/column)
- [x] 4.4 Verify: download buttons render after comparison and trigger browser downloads
