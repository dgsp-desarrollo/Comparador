# Proposal: Fase 6 — Exportación de Resultados

## Intent

Users need to download comparison results to share with stakeholders, archive audits, or process outside the app. Currently results are only visible in the browser table — no persistable output.

## Scope

### In Scope
- Excel export (.xlsx) — formatted table matching UI columns, plus a summary sheet with counts
- CSV export (.csv) — simple comma-separated, using Python `csv` module
- Two backend REST endpoints: `GET /api/export/xlsx` and `GET /api/export/csv`
- Both endpoints accept the same `file_id`/`sheet`/`column` params as `POST /api/compare`
- Download buttons in `ResultsPanel` after comparison completes
- New `export_service.py` — reusable, keeps export logic separate from comparison

### Out of Scope
- PDF export
- Email/scheduled/batch export
- Export of raw uploaded files (only comparison results)
- Custom column selection for export (exports all result columns)

## Capabilities

### New Capabilities
- `data-export`: Export comparison results to Excel (.xlsx) and CSV (.csv) formats from the API and UI

### Modified Capabilities
None

## Approach

**Backend**: Create `backend/services/export_service.py` with two functions — `to_xlsx_bytes(results, summary)` and `to_csv_string(results)`. `to_xlsx_bytes` uses pandas + openpyxl to build a multi-sheet workbook: one sheet with the result rows (formatted as a table), one summary sheet. `to_csv_string` uses Python's built-in `csv` module (no pandas) for a lightweight text export.

Create `backend/routers/export.py` with two endpoints: `GET /api/export/xlsx` and `GET /api/export/csv`. Both accept query params (`file_id_viejo`, `file_id_nuevo`, `column_viejo`, `column_nuevo`, `sheet_viejo`, `sheet_nuevo`), run the comparison via `comparison_service.compare()`, then return the file as a `StreamingResponse` with the correct `Content-Type` and `Content-Disposition` headers.

Register the router in `main.py`.

**Frontend**: Add two download buttons in `ResultsPanel` that call the export URLs with the current comparison params. Use a simple `window.open()` or an `<a>` tag — no need for fetch + blob since the endpoints return files directly.

## Affected Areas

| Area | Impact | Description |
|------|--------|-------------|
| `backend/services/export_service.py` | New | Excel and CSV generation logic |
| `backend/routers/export.py` | New | Two GET endpoints for download |
| `backend/main.py` | Modified | Register new export router |
| `frontend/src/ResultsPanel.tsx` | Modified | Add download buttons |
| `frontend/src/App.tsx` | Possibly Modified | Pass comparison params to ResultsPanel for export URLs |

## Risks

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Large result sets cause OOM during file generation | Low | Stream CSV row-by-row; for Excel, cap at reasonable rows initially |
| Character encoding issues in CSV (accents, ñ) | Low | Always use `utf-8-sig` (BOM) so Excel opens Spanish characters correctly |
| File download breaks if user navigates away | Low | Use direct URL download, not fetch + blob — survives navigation |

## Rollback Plan

- Remove export router registration from `main.py` and delete `export.py`
- Revert `ResultsPanel.tsx` to remove download buttons
- Delete `export_service.py` — only one file to remove

## Dependencies

- pandas and openpyxl already installed (used for Excel parsing — reuse for writing)
- Python `csv` module (stdlib — no new dependency)

## Success Criteria

- [ ] `GET /api/export/xlsx` returns a valid `.xlsx` with results sheet + summary sheet
- [ ] `GET /api/export/csv` returns a valid `.csv` with headers and all result rows
- [ ] Both files show correct data matching the current comparison filters
- [ ] Download buttons appear in the UI after comparison completes
- [ ] CSV opens correctly in Excel with Spanish characters (accents, ñ)
