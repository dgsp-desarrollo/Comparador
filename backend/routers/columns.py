"""Router for column listing endpoint."""

from fastapi import APIRouter, HTTPException, Query

from backend.models.schemas import ColumnListResponse, ErrorResponse
from backend.services.file_service import get_file
from backend.services.excel_service import get_columns, get_sheet_names

router = APIRouter(prefix="/api", tags=["columns"])


@router.get(
    "/columns/{file_id}",
    response_model=ColumnListResponse,
    responses={404: {"model": ErrorResponse}},
)
async def list_columns(
    file_id: str,
    sheet: str = Query(..., description="Sheet name to inspect"),
):
    """List column names and sample rows for a given file and sheet."""
    record = get_file(file_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"File '{file_id}' not found")

    content: bytes = record["content"]

    sheets = get_sheet_names(content)
    if sheet not in sheets:
        raise HTTPException(
            status_code=404,
            detail=f"Sheet '{sheet}' not found. Available: {', '.join(sheets)}",
        )

    column_names, sample_rows, total_rows, has_header = get_columns(content, sheet)

    return ColumnListResponse(
        columns=column_names,
        sample_rows=sample_rows,
        total_rows=total_rows,
        has_header=has_header,
    )
