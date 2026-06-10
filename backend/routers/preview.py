"""Router for data preview endpoint."""

from fastapi import APIRouter, HTTPException, Query

from backend.models.schemas import PreviewResponse, ErrorResponse
from backend.services.file_service import get_file
from backend.services.excel_service import get_preview, get_sheet_names

router = APIRouter(prefix="/api", tags=["preview"])


@router.get(
    "/preview/{file_id}",
    response_model=PreviewResponse,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
async def preview_column(
    file_id: str,
    sheet: str = Query(..., description="Sheet name"),
    column: str = Query(..., description="Column name"),
):
    """Preview data from a specific column in an uploaded file.

    Returns the first 20 values, total row count, and unique values.
    """
    record = get_file(file_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"File '{file_id}' not found")

    content: bytes = record["content"]

    # Validate sheet exists
    sheets = get_sheet_names(content)
    if sheet not in sheets:
        raise HTTPException(
            status_code=404,
            detail=f"Sheet '{sheet}' not found. Available: {', '.join(sheets)}",
        )

    try:
        rows_preview, total_rows, unique_values = get_preview(content, sheet, column)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    return PreviewResponse(
        column_name=column,
        rows=rows_preview,
        total_rows=total_rows,
        unique_values=unique_values,
    )
