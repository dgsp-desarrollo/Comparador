"""Router for exporting comparison results as xlsx and csv files."""

import json

from fastapi import APIRouter, HTTPException, Query
from starlette.responses import StreamingResponse

from backend.services.file_service import get_file
from backend.services.excel_service import parse_sheet, get_sheet_names
from backend.services.comparison_service import compare as run_comparison
from backend.services.export_service import to_xlsx_bytes, to_csv_string

router = APIRouter(prefix="/api/export", tags=["export"])


def _build_summary(raw_results: list[dict]) -> dict:
    """Build a summary dict from raw comparison results."""
    total = len(raw_results)
    counts = {"exacta": 0, "probable": 0, "revision": 0, "no_encontrado": 0}
    for r in raw_results:
        if r["status"] == "Coincidencia Exacta":
            counts["exacta"] += 1
        elif r["status"] == "Coincidencia Probable":
            counts["probable"] += 1
        elif r["status"] == "Revisión Manual":
            counts["revision"] += 1
        else:
            counts["no_encontrado"] += 1

    return {
        "total": total,
        "exacta": counts["exacta"],
        "probable": counts["probable"],
        "revision": counts["revision"],
        "no_encontrado": counts["no_encontrado"],
    }


def _validate_and_compare(
    file_id_viejo: str,
    file_id_nuevo: str,
    column_viejo: str,
    column_nuevo: str,
    sheet_viejo: str | None = None,
    sheet_nuevo: str | None = None,
    thresholds: str | None = None,
) -> tuple[list[dict], dict]:
    """Shared validation and comparison logic for both export endpoints.

    Returns
    -------
    tuple[list[dict], dict]
        (raw_results, summary)
    """
    # --- Validate both files exist ---
    record_viejo = get_file(file_id_viejo)
    if record_viejo is None:
        raise HTTPException(
            status_code=404,
            detail=f"File '{file_id_viejo}' not found",
        )

    record_nuevo = get_file(file_id_nuevo)
    if record_nuevo is None:
        raise HTTPException(
            status_code=404,
            detail=f"File '{file_id_nuevo}' not found",
        )

    content_viejo: bytes = record_viejo["content"]
    content_nuevo: bytes = record_nuevo["content"]

    # --- Resolve sheet names (default to first sheet) ---
    sheets_viejo = get_sheet_names(content_viejo)
    resolved_sheet_viejo = sheet_viejo or (sheets_viejo[0] if sheets_viejo else None)
    if resolved_sheet_viejo is None or resolved_sheet_viejo not in sheets_viejo:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Sheet '{sheet_viejo or ''}' not found in file_viejo"
                f". Available: {', '.join(sheets_viejo)}"
            ),
        )

    sheets_nuevo = get_sheet_names(content_nuevo)
    resolved_sheet_nuevo = sheet_nuevo or (sheets_nuevo[0] if sheets_nuevo else None)
    if resolved_sheet_nuevo is None or resolved_sheet_nuevo not in sheets_nuevo:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Sheet '{sheet_nuevo or ''}' not found in file_nuevo"
                f". Available: {', '.join(sheets_nuevo)}"
            ),
        )

    # --- Parse sheets ---
    try:
        rows_viejo, cols_viejo, _ = parse_sheet(content_viejo, resolved_sheet_viejo)
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Could not parse sheet '{resolved_sheet_viejo}' from file_viejo: {exc}",
        )

    try:
        rows_nuevo, cols_nuevo, _ = parse_sheet(content_nuevo, resolved_sheet_nuevo)
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Could not parse sheet '{resolved_sheet_nuevo}' from file_nuevo: {exc}",
        )

    # --- Validate columns exist ---
    if column_viejo not in cols_viejo:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Column '{column_viejo}' not found in sheet"
                f" '{resolved_sheet_viejo}'. Available: {', '.join(cols_viejo)}"
            ),
        )

    if column_nuevo not in cols_nuevo:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Column '{column_nuevo}' not found in sheet"
                f" '{resolved_sheet_nuevo}'. Available: {', '.join(cols_nuevo)}"
            ),
        )

    # --- Extract column values (skip None/empty) ---
    list_viejo = [
        str(row[column_viejo])
        for row in rows_viejo
        if row.get(column_viejo) is not None
    ]
    list_nuevo = [
        str(row[column_nuevo])
        for row in rows_nuevo
        if row.get(column_nuevo) is not None
    ]

    # --- Parse optional thresholds ---
    thresholds_dict = None
    if thresholds:
        try:
            thresholds_dict = json.loads(thresholds)
        except json.JSONDecodeError:
            raise HTTPException(
                status_code=422,
                detail="Invalid thresholds JSON — must be a valid JSON object",
            )

    # --- Run comparison ---
    raw_results = run_comparison(list_viejo, list_nuevo, thresholds_dict)
    summary = _build_summary(raw_results)

    return raw_results, summary


@router.get("/xlsx")
async def export_xlsx(
    file_id_viejo: str = Query(..., description="File ID for the old system file"),
    file_id_nuevo: str = Query(..., description="File ID for the new system file"),
    column_viejo: str = Query(..., description="Column name in file_viejo"),
    column_nuevo: str = Query(..., description="Column name in file_nuevo"),
    sheet_viejo: str | None = Query(None, description="Sheet name in file_viejo (default: first sheet)"),
    sheet_nuevo: str | None = Query(None, description="Sheet name in file_nuevo (default: first sheet)"),
    thresholds: str | None = Query(None, description="Optional JSON thresholds override"),
):
    """Download comparison results as an Excel workbook (.xlsx).

    Re-runs the comparison using the provided parameters and returns a
    workbook with two sheets: Resultados (result rows) and Resumen
    (summary counts).
    """
    raw_results, summary = _validate_and_compare(
        file_id_viejo=file_id_viejo,
        file_id_nuevo=file_id_nuevo,
        column_viejo=column_viejo,
        column_nuevo=column_nuevo,
        sheet_viejo=sheet_viejo,
        sheet_nuevo=sheet_nuevo,
        thresholds=thresholds,
    )

    xlsx_bytes = to_xlsx_bytes(raw_results, summary)

    return StreamingResponse(
        iter([xlsx_bytes.getvalue()]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": 'attachment; filename="comparacion_resultados.xlsx"'
        },
    )


@router.get("/csv")
async def export_csv(
    file_id_viejo: str = Query(..., description="File ID for the old system file"),
    file_id_nuevo: str = Query(..., description="File ID for the new system file"),
    column_viejo: str = Query(..., description="Column name in file_viejo"),
    column_nuevo: str = Query(..., description="Column name in file_nuevo"),
    sheet_viejo: str | None = Query(None, description="Sheet name in file_viejo (default: first sheet)"),
    sheet_nuevo: str | None = Query(None, description="Sheet name in file_nuevo (default: first sheet)"),
    thresholds: str | None = Query(None, description="Optional JSON thresholds override"),
):
    """Download comparison results as a CSV file.

    Re-runs the comparison using the provided parameters and returns a
    CSV file with utf-8-sig BOM for Excel compatibility.
    """
    raw_results, summary = _validate_and_compare(
        file_id_viejo=file_id_viejo,
        file_id_nuevo=file_id_nuevo,
        column_viejo=column_viejo,
        column_nuevo=column_nuevo,
        sheet_viejo=sheet_viejo,
        sheet_nuevo=sheet_nuevo,
        thresholds=thresholds,
    )

    csv_str = to_csv_string(raw_results)

    return StreamingResponse(
        iter([csv_str]),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="comparacion_resultados.csv"'
        },
    )
