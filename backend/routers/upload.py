"""Router for file upload endpoint."""

from fastapi import APIRouter, UploadFile, File, HTTPException

from backend.models.schemas import UploadResponse, ErrorResponse
from backend.services.file_service import store_file, validate_file
from backend.services.excel_service import get_sheet_names, parse_sheet

router = APIRouter(prefix="/api", tags=["upload"])


@router.post(
    "/upload",
    response_model=UploadResponse,
    responses={422: {"model": ErrorResponse}, 413: {"model": ErrorResponse}},
)
async def upload_files(
    file_viejo: UploadFile = File(..., description="Excel file from the old system"),
    file_nuevo: UploadFile = File(
        ..., description="Excel file from the new system"
    ),
):
    """Upload two Excel files (old and new system) for comparison.

    Returns file IDs, sheet names, row counts, and a preview of each file.
    """
    # --- Validate and store file_viejo ---
    content_viejo = await file_viejo.read()
    _validate_or_raise(file_viejo.filename, content_viejo)

    file_id_viejo = store_file(file_viejo.filename, content_viejo)

    # --- Parse file_viejo ---
    try:
        sheets_viejo = get_sheet_names(content_viejo)
        rows_viejo = []
        preview_viejo: list[dict] = []
        if sheets_viejo:
            rows_viejo, _, _ = parse_sheet(content_viejo, sheets_viejo[0])
            preview_viejo = rows_viejo[:10]
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Could not read file_viejo: {exc}",
        )

    # --- Validate and store file_nuevo ---
    content_nuevo = await file_nuevo.read()
    _validate_or_raise(file_nuevo.filename, content_nuevo)

    file_id_nuevo = store_file(file_nuevo.filename, content_nuevo)

    # --- Parse file_nuevo ---
    try:
        sheets_nuevo = get_sheet_names(content_nuevo)
        rows_nuevo = []
        preview_nuevo: list[dict] = []
        if sheets_nuevo:
            rows_nuevo, _, _ = parse_sheet(content_nuevo, sheets_nuevo[0])
            preview_nuevo = rows_nuevo[:10]
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Could not read file_nuevo: {exc}",
        )

    return UploadResponse(
        file_id_viejo=file_id_viejo,
        file_id_nuevo=file_id_nuevo,
        sheets_viejo=sheets_viejo,
        sheets_nuevo=sheets_nuevo,
        total_rows_viejo=len(rows_viejo),
        total_rows_nuevo=len(rows_nuevo),
        preview_viejo=preview_viejo,
        preview_nuevo=preview_nuevo,
    )


def _validate_or_raise(filename: str | None, content: bytes) -> None:
    """Validate a file and raise HTTPException on failure."""
    if filename is None:
        raise HTTPException(status_code=422, detail="Filename is required")
    try:
        validate_file(filename, content)
    except ValueError as exc:
        msg = str(exc)
        if "exceeds maximum size" in msg:
            raise HTTPException(status_code=413, detail=msg)
        raise HTTPException(status_code=422, detail=msg)
