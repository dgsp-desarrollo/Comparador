"""Excel reading and parsing service using pandas and openpyxl."""

import io
from typing import Any

import pandas as pd


def get_sheet_names(content: bytes) -> list[str]:
    """Return all sheet names in the workbook."""
    excel_file = io.BytesIO(content)
    xls = pd.ExcelFile(excel_file, engine="openpyxl")
    return xls.sheet_names


def parse_sheet(
    content: bytes, sheet: str
) -> tuple[list[dict[str, Any]], list[str], bool]:
    """Parse a sheet and detect whether the first row is a header.

    Returns a tuple of (rows, column_names, has_header):
    - rows: list of dicts with column names as keys
    - column_names: the detected or generated column names
    - has_header: True if first row was treated as a header
    """
    excel_file = io.BytesIO(content)
    df = pd.read_excel(
        excel_file, sheet_name=sheet, engine="openpyxl", dtype=str, header=None
    )
    df = df.where(pd.notna(df), None)
    raw_rows = df.to_dict(orient="records")

    if not raw_rows:
        return [], [], False

    first_values = _get_row_values(raw_rows[0])

    # Heuristic: first row is a header if all values are non-empty strings
    # and they are all unique.
    is_header = _looks_like_header(first_values)

    if is_header:
        column_names = [str(v) for v in first_values]
        data_rows = raw_rows[1:]
    else:
        column_names = [
            f"Columna {chr(65 + i)}" for i in range(len(first_values))
        ]
        data_rows = raw_rows

    result = _rows_to_dicts(data_rows, column_names)
    return result, column_names, is_header


def get_columns(
    content: bytes, sheet: str
) -> tuple[list[str], list[dict[str, Any]], int, bool]:
    """Get column names and sample rows (up to 5) for a sheet.

    Returns (column_names, sample_rows, total_rows, has_header).
    """
    rows, column_names, has_header = parse_sheet(content, sheet)
    sample = rows[:5]
    return column_names, sample, len(rows), has_header


def get_preview(
    content: bytes, sheet: str, column: str
) -> tuple[list[Any], int, list[Any]]:
    """Get preview data for a specific column.

    Returns (rows_preview, total_rows, unique_values) where rows_preview
    contains the first 20 values from the column.
    """
    rows, _columns, _ = parse_sheet(content, sheet)

    if column not in _columns:
        raise ValueError(f"Column '{column}' not found in sheet '{sheet}'")

    column_data = []
    for row in rows:
        column_data.append(row.get(column))

    total = len(column_data)
    preview = column_data[:20]

    unique = list(dict.fromkeys(v for v in column_data if v is not None))

    return preview, total, unique


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _get_row_values(row: dict[Any, Any]) -> list[Any]:
    """Extract values from a row dict in column order."""
    return list(row.values())


def _looks_like_header(values: list[Any]) -> bool:
    """Heuristic: first row is a header if all values are non-empty strings
    and every value is unique."""
    if not values:
        return False
    str_values = [str(v) for v in values]
    # All must be non-empty strings
    if not all(isinstance(v, str) and v.strip() != "" for v in values):
        return False
    # All must be unique
    if len(set(str_values)) != len(str_values):
        return False
    return True


def _rows_to_dicts(
    rows: list[dict[Any, Any]], column_names: list[str]
) -> list[dict[str, Any]]:
    """Convert raw rows (with integer keys) to dicts keyed by column_names."""
    result = []
    for row in rows:
        vals = _get_row_values(row)
        row_dict: dict[str, Any] = {}
        for i, col in enumerate(column_names):
            row_dict[col] = vals[i] if i < len(vals) else None
        result.append(row_dict)
    return result


def extract_column_values(
    rows: list[dict[str, Any]], column: str
) -> list[str]:
    """Pull one column out of parsed rows as clean strings.

    ``parse_sheet`` yields ``float('nan')`` for blank cells rather than
    ``None``, so a plain ``is not None`` check lets them through and they
    end up as the literal string ``"nan"``. Blank cells of either kind are
    emitted as ``""`` so that the comparison engine stays the single place
    that decides what counts as a real name — and can report an accurate
    number of discarded rows.

    Whole numbers are rendered without the float tail, so a payroll number
    stored as a number (``1023.0``) matches the same number stored as text
    (``1023``).
    """
    values: list[str] = []
    for row in rows:
        value = row.get(column)
        # NaN is the only value that is not equal to itself.
        if value is None or (isinstance(value, float) and value != value):
            values.append("")
        elif isinstance(value, float) and value.is_integer():
            values.append(str(int(value)))
        else:
            values.append(str(value))
    return values
