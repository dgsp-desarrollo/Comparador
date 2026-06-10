# Data Export Specification

## Purpose

Enable users to download comparison results in Excel (.xlsx) and CSV (.csv) for sharing, archiving, and external processing outside the application.

## Domain: export-api

### Requirement: XLSX Export Endpoint

The system MUST expose `GET /api/export/xlsx` with required query params `file_id_viejo`, `file_id_nuevo`, `column_viejo`, `column_nuevo` and optional `sheet_viejo`, `sheet_nuevo`, `thresholds`.

#### Scenario: Valid request returns workbook
- GIVEN two valid file IDs with matching sheets and columns
- WHEN GET /api/export/xlsx with valid params
- THEN status 200, Content-Type `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`, Content-Disposition `attachment`
- AND workbook contains "Resultados" sheet (columns: Sistema Viejo, Sistema Nuevo, % Similitud, Estado) and "Resumen" sheet with summary counts

#### Scenario: Missing file → 404
- GIVEN a non-existent file_id
- WHEN GET /api/export/xlsx
- THEN status 404 with detail explaining which file is missing

#### Scenario: Invalid sheet/column → 422
- GIVEN a valid file but non-existent sheet or column name
- WHEN GET /api/export/xlsx with invalid params
- THEN status 422 with detail listing available options

#### Scenario: Empty results
- GIVEN files with no overlapping or matching data
- WHEN GET /api/export/xlsx
- THEN status 200, Resultados sheet has headers only, Resumen shows zero counts

### Requirement: CSV Export Endpoint

The system MUST expose `GET /api/export/csv` with the same query params as XLSX. The response MUST be `text/csv; charset=utf-8` with `utf-8-sig` BOM and the same four columns.

#### Scenario: Valid request downloads CSV
- GIVEN valid file IDs, sheets, and columns
- WHEN GET /api/export/csv
- THEN status 200, Content-Type `text/csv; charset=utf-8`, Content-Disposition `attachment`
- AND file starts with utf-8-sig BOM, columns: Sistema Viejo, Sistema Nuevo, % Similitud, Estado

#### Scenario: Error handling matches XLSX
- GIVEN invalid parameters (missing file, missing sheet, missing column)
- WHEN GET /api/export/csv
- THEN error responses MUST use the same status codes as XLSX (404/422)

## Domain: export-ui

### Requirement: Download Buttons

The UI MUST display download buttons for Excel and CSV after a successful comparison.

#### Scenario: Buttons appear after comparison
- GIVEN compareStatus === 'success' and compareResult has data
- THEN "Descargar Excel" and "Descargar CSV" buttons MUST be visible in ResultsPanel

#### Scenario: Click triggers direct download
- GIVEN a download button is visible
- WHEN the user clicks it
- THEN the download MUST use window.open or `<a>` tag (not fetch+blob)
- AND the download MUST survive page navigation

#### Scenario: No buttons without results
- GIVEN no comparison results exist
- THEN download buttons MUST be absent or disabled

### Requirement: Download State Feedback

The system SHOULD show loading state during download and prevent double-clicks.

#### Scenario: Loading while downloading
- GIVEN the user clicks a download button
- WHEN the request is pending
- THEN the button SHOULD show "Descargando..." and be disabled

#### Scenario: Download completes
- GIVEN the download finishes
- THEN the browser save dialog appears and the button returns to default state

### Requirement: Export URL Construction

The UI MUST construct download URLs using the same comparison parameters used in the comparison request.

#### Scenario: Params match comparison request
- GIVEN a comparison was performed with file_id_viejo=X, file_id_nuevo=Y, column_viejo=A, column_nuevo=B, sheet_viejo=S1, sheet_nuevo=S2
- WHEN constructing the export URL
- THEN all six params MUST be included as query parameters
