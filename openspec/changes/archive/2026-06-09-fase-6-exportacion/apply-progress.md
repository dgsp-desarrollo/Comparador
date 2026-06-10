# Apply Progress: Fase 6 — Exportación

## Status: 10/10 tasks complete ✅

## Completed Tasks
- [x] 1.1 Create `backend/services/export_service.py` with to_xlsx_bytes() and to_csv_string()
- [x] 1.2 Export from `backend/services/__init__.py`
- [x] 2.1 Create `backend/routers/export.py` with GET /api/export/xlsx and GET /api/export/csv
- [x] 2.2 Register export router in `backend/main.py`
- [x] 3.1 Modify `ResultsPanel.tsx` — download buttons with loading state
- [x] 3.2 Modify `App.tsx` — pass export params to ResultsPanel
- [x] 4.1 Verified: POST /api/export/xlsx returns valid .xlsx with Resultados + Resumen sheets
- [x] 4.2 Verified: POST /api/export/csv returns valid CSV with utf-8-sig BOM
- [x] 4.3 Verified: 404 for missing file_id, 422 for missing column/sheet
- [x] 4.4 Verified: download buttons render in UI

## Files Changed
| File | Action | Description |
|------|--------|-------------|
| `backend/services/export_service.py` | Created | Export service — to_xlsx_bytes(), to_csv_string() |
| `backend/services/__init__.py` | Modified | Export to_xlsx_bytes, to_csv_string |
| `backend/routers/export.py` | Created | GET /api/export/xlsx, GET /api/export/csv |
| `backend/main.py` | Modified | Import + register export router |
| `frontend/src/ResultsPanel.tsx` | Modified | Download buttons with exportParams prop |
| `frontend/src/App.tsx` | Modified | Pass comparison params to ResultsPanel |

## Deviations
None — implementation matches design exactly.

## Verification Evidence
- XLSX: 2 sheets (Resultados + Resumen), correct data, 5679 bytes
- CSV: utf-8-sig BOM (efbbbf), CRLF line endings, 301 bytes
- 404: `{"detail":"File '...' not found"}`
- 422: `{"detail":"Column '...' not found in sheet '...'. Available: ..."}`
