"""Router for the comparison endpoint."""

from fastapi import APIRouter, HTTPException

from backend.models.schemas import (
    CompareRequest,
    CompareResponse,
    CompareItem,
    CompareSummary,
    ErrorResponse,
)
from backend.services.file_service import get_file
from backend.services.excel_service import parse_sheet, get_sheet_names
from backend.services.comparison_service import compare as run_comparison

router = APIRouter(prefix="/api", tags=["compare"])


@router.post(
    "/compare",
    response_model=CompareResponse,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
async def compare(req: CompareRequest):
    """Compare a column from two uploaded Excel files.

    Accepts file IDs (returned by POST /api/upload), sheet names, and column
    names. Returns a list of comparison results with a summary of counts.
    """
    # --- Validate both files exist ---
    record_viejo = get_file(req.file_id_viejo)
    if record_viejo is None:
        raise HTTPException(
            status_code=404,
            detail=f"File '{req.file_id_viejo}' not found",
        )

    record_nuevo = get_file(req.file_id_nuevo)
    if record_nuevo is None:
        raise HTTPException(
            status_code=404,
            detail=f"File '{req.file_id_nuevo}' not found",
        )

    content_viejo: bytes = record_viejo["content"]
    content_nuevo: bytes = record_nuevo["content"]

    # --- Resolve sheet names (default to first sheet) ---
    sheets_viejo = get_sheet_names(content_viejo)
    sheet_viejo = req.sheet_viejo or (sheets_viejo[0] if sheets_viejo else None)
    if sheet_viejo is None or sheet_viejo not in sheets_viejo:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Sheet '{req.sheet_viejo or ''}' not found in file_viejo"
                f". Available: {', '.join(sheets_viejo)}"
            ),
        )

    sheets_nuevo = get_sheet_names(content_nuevo)
    sheet_nuevo = req.sheet_nuevo or (sheets_nuevo[0] if sheets_nuevo else None)
    if sheet_nuevo is None or sheet_nuevo not in sheets_nuevo:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Sheet '{req.sheet_nuevo or ''}' not found in file_nuevo"
                f". Available: {', '.join(sheets_nuevo)}"
            ),
        )

    # --- Parse sheets ---
    try:
        rows_viejo, cols_viejo, _ = parse_sheet(content_viejo, sheet_viejo)
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Could not parse sheet '{sheet_viejo}' from file_viejo: {exc}",
        )

    try:
        rows_nuevo, cols_nuevo, _ = parse_sheet(content_nuevo, sheet_nuevo)
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Could not parse sheet '{sheet_nuevo}' from file_nuevo: {exc}",
        )

    # --- Validate columns exist ---
    if req.column_viejo not in cols_viejo:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Column '{req.column_viejo}' not found in sheet"
                f" '{sheet_viejo}'. Available: {', '.join(cols_viejo)}"
            ),
        )

    if req.column_nuevo not in cols_nuevo:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Column '{req.column_nuevo}' not found in sheet"
                f" '{sheet_nuevo}'. Available: {', '.join(cols_nuevo)}"
            ),
        )

    # --- Extract column values (skip None/empty) ---
    list_viejo = [
        str(row[req.column_viejo])
        for row in rows_viejo
        if row.get(req.column_viejo) is not None
    ]
    list_nuevo = [
        str(row[req.column_nuevo])
        for row in rows_nuevo
        if row.get(req.column_nuevo) is not None
    ]

    # --- Run comparison ---
    raw_results = run_comparison(list_viejo, list_nuevo, req.thresholds)

    # --- Build summary counts ---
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

    items = [
        CompareItem(
            nombre_viejo=r["nombre_viejo"],
            nombre_nuevo=r["nombre_nuevo"],
            similarity=r["similarity"],
            status=r["status"],
        )
        for r in raw_results
    ]

    return CompareResponse(
        results=items,
        summary=CompareSummary(
            total=total,
            exacta=counts["exacta"],
            probable=counts["probable"],
            revision=counts["revision"],
            no_encontrado=counts["no_encontrado"],
        ),
    )
