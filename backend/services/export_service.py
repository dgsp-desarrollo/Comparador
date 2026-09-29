"""Export service for generating Excel and CSV files from comparison results."""

import csv
import io
from typing import Any

import pandas as pd


def to_xlsx_bytes(results: list[dict[str, Any]], summary: dict[str, Any]) -> io.BytesIO:
    """Build an xlsx workbook with Resultados and Resumen sheets.

    Parameters
    ----------
    results : list[dict]
        Each dict has keys ``nombre_viejo``, ``nombre_nuevo``,
        ``similarity``, and ``status``.
    summary : dict
        Dict with keys ``total``, ``exacta``, ``probable``,
        ``revision``, ``no_encontrado``.

    Returns
    -------
    io.BytesIO
        A seekable byte stream containing the xlsx workbook.
    """
    output = io.BytesIO()

    # --- Sheet 1: Resultados ---
    columns = ["Sistema Viejo", "Sistema Nuevo", "% Similitud", "Estado"]
    if results:
        df_results = pd.DataFrame(results).rename(
            columns={
                "nombre_viejo": "Sistema Viejo",
                "nombre_nuevo": "Sistema Nuevo",
                "similarity": "% Similitud",
                "status": "Estado",
            }
        )
        df_results = df_results[columns]
    else:
        # An empty DataFrame has no columns to select, so build the headers
        # explicitly rather than raising a KeyError.
        df_results = pd.DataFrame(columns=columns)

    # --- Sheet 2: Resumen ---
    summary_rows = [
        {"Estado": "Total", "Cantidad": summary.get("total", 0)},
        {"Estado": "Coincidencia Exacta", "Cantidad": summary.get("exacta", 0)},
        {"Estado": "Coincidencia Probable", "Cantidad": summary.get("probable", 0)},
        {"Estado": "Revisión Manual", "Cantidad": summary.get("revision", 0)},
        {"Estado": "No Encontrado", "Cantidad": summary.get("no_encontrado", 0)},
        {"Estado": "Solo en Sistema Nuevo", "Cantidad": summary.get("solo_en_nuevo", 0)},
        {
            "Estado": "Descartados (vacíos) - Viejo",
            "Cantidad": summary.get("descartados_viejo", 0),
        },
        {
            "Estado": "Descartados (vacíos) - Nuevo",
            "Cantidad": summary.get("descartados_nuevo", 0),
        },
    ]
    df_summary = pd.DataFrame(summary_rows)

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_results.to_excel(writer, sheet_name="Resultados", index=False)
        df_summary.to_excel(writer, sheet_name="Resumen", index=False)

    output.seek(0)
    return output


def to_csv_string(results: list[dict[str, Any]]) -> str:
    """Build a CSV string with utf-8-sig BOM.

    The string starts with ``\\ufeff`` (BOM), making it Excel-compatible
    for files with Spanish characters.  Uses CRLF line terminators.

    Parameters
    ----------
    results : list[dict]
        Each dict has keys ``nombre_viejo``, ``nombre_nuevo``,
        ``similarity``, and ``status``.

    Returns
    -------
    str
        CSV string prefixed with utf-8-sig BOM.
    """
    output = io.StringIO()
    output.write("\ufeff")  # utf-8-sig BOM for Excel compatibility

    writer = csv.writer(output, lineterminator="\r\n")
    writer.writerow(["Sistema Viejo", "Sistema Nuevo", "% Similitud", "Estado"])

    for r in results:
        writer.writerow(
            [
                r.get("nombre_viejo", ""),
                r.get("nombre_nuevo", ""),
                r.get("similarity", 0.0),
                r.get("status", ""),
            ]
        )

    return output.getvalue()
