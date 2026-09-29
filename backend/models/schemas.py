"""Pydantic schemas for API responses."""

from pydantic import BaseModel
from typing import Any


class UploadResponse(BaseModel):
    """Response after uploading two Excel files."""

    file_id_viejo: str
    file_id_nuevo: str
    sheets_viejo: list[str]
    sheets_nuevo: list[str]
    total_rows_viejo: int
    total_rows_nuevo: int
    preview_viejo: list[dict[str, Any]]
    preview_nuevo: list[dict[str, Any]]


class FileRef(BaseModel):
    """Reference to a stored file."""

    file_id: str
    filename: str


class ColumnListResponse(BaseModel):
    """Response listing columns and sample rows from a sheet."""

    columns: list[str]
    sample_rows: list[dict[str, Any]]
    total_rows: int
    has_header: bool


class PreviewResponse(BaseModel):
    """Response with preview data for a specific column."""

    column_name: str
    rows: list[Any]
    total_rows: int
    unique_values: list[Any]


class CompareRequest(BaseModel):
    """Request body for the comparison endpoint."""

    file_id_viejo: str
    file_id_nuevo: str
    column_viejo: str
    column_nuevo: str
    sheet_viejo: str | None = None
    sheet_nuevo: str | None = None
    thresholds: dict | None = None


class CompareItem(BaseModel):
    """A single comparison result row."""

    nombre_viejo: str
    nombre_nuevo: str
    similarity: float
    status: str


class CompareSummary(BaseModel):
    """Summary counts for a comparison result set."""

    total: int
    exacta: int
    probable: int
    revision: int
    no_encontrado: int
    solo_en_nuevo: int = 0
    descartados_viejo: int = 0
    descartados_nuevo: int = 0


class CompareResponse(BaseModel):
    """Response from the comparison endpoint."""

    results: list[CompareItem]
    summary: CompareSummary


class ErrorResponse(BaseModel):
    """Standard error response."""

    detail: str
