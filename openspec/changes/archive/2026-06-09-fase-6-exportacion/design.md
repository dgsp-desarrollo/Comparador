# Design: Fase 6 — Exportación de Resultados

## Technical Approach

Stateless export service: two GET endpoints (`/api/export/xlsx`, `/api/export/csv`) that accept the same comparison params as query strings, re-run the comparison via `comparison_service.compare()`, and return the file as a `StreamingResponse`. The frontend constructs direct download URLs using `<a>` tags — no fetch+blob.

Maps to proposal approach exactly. Refer to spec `export-api` and `export-ui` domains.

## Architecture Decisions

### Decision: Two separate endpoints vs single format-param endpoint

| Option | Tradeoff | Decision |
|--------|----------|----------|
| `GET /api/export?format=xlsx` | One route, but URL doesn't signal file type. Cached proxies may confuse Content-Type. | **Two endpoints** — cleaner URLs, explicit Content-Disposition per route, no format branching. |
| `GET /api/export/xlsx` + `/csv` | More routes, but self-documenting URLs, easier to test, no branching logic. | ✅ Chosen |

### Decision: Re-run comparison vs cache results

| Option | Tradeoff | Decision |
|--------|----------|----------|
| Cache `CompareResponse` in memory | Adds complexity (cache invalidation, TTL). Breaks if server restarts between compare and export. | ❌ Rejected |
| Re-run comparison on export call | Stateless, no new infra. Files are already in memory (file_service). Slightly slower but fine for MVP. | ✅ Chosen |

### Decision: `<a>` tag download vs fetch+blob

| Option | Tradeoff | Decision |
|--------|----------|----------|
| fetch + blob | Requires JS download logic, breaks on navigation. More code for same result. | ❌ Rejected |
| `<a href="...">` or `window.open()` | Direct browser download, survives navigation. No JS blob overhead. | ✅ Chosen — matches spec |

### Decision: pandas `to_excel()` vs openpyxl directly

| Option | Tradeoff | Decision |
|--------|----------|----------|
| openpyxl Workbook | Requires manual cell formatting, column widths, row creation. More code. | ❌ Rejected |
| pandas `DataFrame.to_excel()` | Same dependency already used for reading. One-liner to write. Good enough formatting. | ✅ Chosen |

## Data Flow

```
User clicks "Descargar Excel"
         │
         ▼
  <a href="/api/export/xlsx?file_id_viejo=...&file_id_nuevo=...&...">
         │
         ▼
  export.py router
         │
         ├─ validate files exist (file_service.get_file)
         ├─ validate sheets exist (excel_service.get_sheet_names)
         ├─ validate columns exist (excel_service.parse_sheet)
         ├─ extract column values (same logic as compare.py)
         ├─ comparison_service.compare(list_viejo, list_nuevo)
         │
         ├─ XLSX path:
         │   export_service.to_xlsx_bytes(results, summary)
         │   → BytesIO → StreamingResponse(content_type=...xlsx...)
         │
         └─ CSV path:
             export_service.to_csv_string(results)
             → str → StreamingResponse(content_type=text/csv)
```

## File Changes

| File | Action | Description |
|------|--------|-------------|
| `backend/services/export_service.py` | Create | `to_xlsx_bytes(results, summary) -> BytesIO` and `to_csv_string(results) -> str` |
| `backend/routers/export.py` | Create | Two GET endpoints with query params, validation, and StreamingResponse |
| `backend/main.py` | Modify | Add `from backend.routers.export import router as export_router` + `app.include_router(export_router)` |
| `frontend/src/ResultsPanel.tsx` | Modify | Accept `exportParams` prop, add download buttons with loading state |
| `frontend/src/App.tsx` | Modify | Pass comparison params as `exportParams` to ResultsPanel |

## Interfaces / Contracts

### API Endpoints

```
GET /api/export/xlsx?file_id_viejo={str}&file_id_nuevo={str}
                    &column_viejo={str}&column_nuevo={str}
                    &sheet_viejo={str}&sheet_nuevo={str}
                    &thresholds={json?}

→ 200: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet
  Content-Disposition: attachment; filename="comparacion-resultados.xlsx"
  Body: binary .xlsx with sheets "Resultados" and "Resumen"

GET /api/export/csv?<same params>

→ 200: text/csv; charset=utf-8
  Content-Disposition: attachment; filename="comparacion-resultados.csv"
  Body: BOM + CSV with columns: Sistema Viejo, Sistema Nuevo, % Similitud, Estado
```

Error responses reuse same 404/422 pattern as `compare.py` — files not found → 404, invalid sheet/column → 422.

### Export Service

```python
def to_xlsx_bytes(results: list[dict], summary: dict) -> io.BytesIO:
    """Build xlsx with Resultados and Resumen sheets. Returns BytesIO stream."""

def to_csv_string(results: list[dict]) -> str:
    """Build CSV string with utf-8-sig BOM. Returns str."""
```

### XLSX Structure

**Sheet "Resultados"**: Columns — Sistema Viejo, Sistema Nuevo, % Similitud, Estado. Formatted as table with bold headers.

**Sheet "Resumen"**: Rows — Total, Coincidencia Exacta, Coincidencia Probable, Revisión Manual, No Encontrado with corresponding counts.

### Frontend Props

```typescript
// New prop for ResultsPanel
interface ExportParams {
  file_id_viejo: string;
  file_id_nuevo: string;
  column_viejo: string;
  column_nuevo: string;
  sheet_viejo: string;
  sheet_nuevo: string;
}
```

## Testing Strategy

| Layer | What to Test | Approach |
|-------|-------------|----------|
| Manual | XLSX endpoint | `curl -o test.xlsx "http://localhost:8000/api/export/xlsx?file_id_viejo=...&file_id_nuevo=..."` — verify opens in Excel with 2 sheets |
| Manual | CSV endpoint | `curl -o test.csv "http://localhost:8000/api/export/csv?..."` — verify opens in Excel with correct characters |
| Manual | Error scenarios | Missing file → 404, invalid sheet → 422, empty results → valid file with headers only |
| Manual | UI download | Click buttons after comparison, verify browser downloads correctly |

## Migration / Rollout

No migration required. New endpoints and UI buttons — fully additive change.

## Open Questions

None.
