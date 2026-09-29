import { useState, useEffect, useCallback } from 'react';
import ResultsPanel from './ResultsPanel';

/* ------------------------------------------------------------------ */
/*  Types                                                             */
/* ------------------------------------------------------------------ */

interface UploadResult {
  file_id_viejo: string;
  file_id_nuevo: string;
  sheets_viejo: string[];
  sheets_nuevo: string[];
  total_rows_viejo: number;
  total_rows_nuevo: number;
  preview_viejo: Record<string, unknown>[];
  preview_nuevo: Record<string, unknown>[];
}

interface CompareItem {
  nombre_viejo: string;
  nombre_nuevo: string;
  similarity: number;
  status: string;
}

interface CompareSummary {
  total: number;
  exacta: number;
  probable: number;
  revision: number;
  no_encontrado: number;
  solo_en_nuevo: number;
  descartados_viejo: number;
  descartados_nuevo: number;
}

interface CompareResponse {
  results: CompareItem[];
  summary: CompareSummary;
}

type Status = 'idle' | 'uploading' | 'success' | 'error';
type CompareStatus = 'idle' | 'loading' | 'success' | 'error';

/* ------------------------------------------------------------------ */
/*  App component                                                     */
/* ------------------------------------------------------------------ */

function App() {
  const [fileViejo, setFileViejo] = useState<File | null>(null);
  const [fileNuevo, setFileNuevo] = useState<File | null>(null);
  const [status, setStatus] = useState<Status>('idle');
  const [result, setResult] = useState<UploadResult | null>(null);
  const [error, setError] = useState<string>('');

  // Column state
  const [columnsViejo, setColumnsViejo] = useState<string[]>([]);
  const [columnsNuevo, setColumnsNuevo] = useState<string[]>([]);
  const [columnViejo, setColumnViejo] = useState<string>('');
  const [columnNuevo, setColumnNuevo] = useState<string>('');

  // Compare state
  const [compareStatus, setCompareStatus] = useState<CompareStatus>('idle');
  const [compareResult, setCompareResult] = useState<CompareResponse | null>(null);
  const [compareError, setCompareError] = useState<string>('');

  // Fetch columns after upload succeeds
  useEffect(() => {
    if (!result) return;
    const sheetViejo = result.sheets_viejo[0];
    const sheetNuevo = result.sheets_nuevo[0];

    Promise.all([
      fetch(`/api/columns/${result.file_id_viejo}?sheet=${encodeURIComponent(sheetViejo)}`).then(
        (r) => (r.ok ? r.json() : Promise.resolve({ columns: [] }))
      ),
      fetch(`/api/columns/${result.file_id_nuevo}?sheet=${encodeURIComponent(sheetNuevo)}`).then(
        (r) => (r.ok ? r.json() : Promise.resolve({ columns: [] }))
      ),
    ]).then(([dataViejo, dataNuevo]) => {
      const colsV = dataViejo.columns ?? [];
      const colsN = dataNuevo.columns ?? [];
      setColumnsViejo(colsV);
      setColumnsNuevo(colsN);
      if (colsV.length > 0) setColumnViejo(colsV[0]);
      if (colsN.length > 0) setColumnNuevo(colsN[0]);
    });
  }, [result]);

  const handleUpload = async () => {
    if (!fileViejo || !fileNuevo) {
      setError('Please select both files before uploading.');
      return;
    }

    setStatus('uploading');
    setError('');
    setResult(null);
    setCompareResult(null);
    setCompareStatus('idle');

    const formData = new FormData();
    formData.append('file_viejo', fileViejo);
    formData.append('file_nuevo', fileNuevo);

    try {
      const res = await fetch('/api/upload', {
        method: 'POST',
        body: formData,
      });

      if (!res.ok) {
        const body = await res.json().catch(() => null);
        const detail = body?.detail ?? `Upload failed (HTTP ${res.status})`;
        throw new Error(detail);
      }

      const data: UploadResult = await res.json();
      setResult(data);
      setStatus('success');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
      setStatus('error');
    }
  };

  const handleCompare = useCallback(async () => {
    if (!result) return;

    setCompareStatus('loading');
    setCompareError('');
    setCompareResult(null);

    try {
      const res = await fetch('/api/compare', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          file_id_viejo: result.file_id_viejo,
          file_id_nuevo: result.file_id_nuevo,
          column_viejo: columnViejo,
          column_nuevo: columnNuevo,
          sheet_viejo: result.sheets_viejo[0],
          sheet_nuevo: result.sheets_nuevo[0],
        }),
      });

      if (!res.ok) {
        const body = await res.json().catch(() => null);
        const detail = body?.detail ?? `Compare failed (HTTP ${res.status})`;
        throw new Error(detail);
      }

      const data: CompareResponse = await res.json();
      setCompareResult(data);
      setCompareStatus('success');
    } catch (err) {
      setCompareError(err instanceof Error ? err.message : 'Unknown error');
      setCompareStatus('error');
    }
  }, [result, columnViejo, columnNuevo]);

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="mx-auto max-w-5xl">
        {/* Header */}
        <div className="mb-8 text-center">
          <h1 className="text-4xl font-bold text-gray-800 mb-2">
            Comparador de Personal
          </h1>
          <p className="text-lg text-gray-600">
            Compare y analice listas de personal entre archivos Excel del
            sistema viejo y el nuevo de forma rápida y precisa.
          </p>
        </div>

        {/* Upload form */}
        <div className="rounded-lg bg-white p-6 shadow-md mb-8">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">
            Subir Archivos Excel
          </h2>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-sm font-medium text-gray-700">
                Sistema Viejo (.xlsx)
              </label>
              <input
                type="file"
                accept=".xlsx,.xls"
                onChange={(e) => setFileViejo(e.target.files?.[0] ?? null)}
                className="block w-full text-sm text-gray-600 file:mr-4 file:rounded file:border-0 file:bg-blue-50 file:px-4 file:py-2 file:text-sm file:font-semibold file:text-blue-700 hover:file:bg-blue-100"
              />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-gray-700">
                Sistema Nuevo (.xlsx)
              </label>
              <input
                type="file"
                accept=".xlsx,.xls"
                onChange={(e) => setFileNuevo(e.target.files?.[0] ?? null)}
                className="block w-full text-sm text-gray-600 file:mr-4 file:rounded file:border-0 file:bg-blue-50 file:px-4 file:py-2 file:text-sm file:font-semibold file:text-blue-700 hover:file:bg-blue-100"
              />
            </div>
          </div>

          <button
            onClick={handleUpload}
            disabled={status === 'uploading'}
            className="mt-4 rounded bg-blue-600 px-6 py-2 text-white font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {status === 'uploading' ? 'Subiendo...' : 'Subir Archivos'}
          </button>

          {error && (
            <div className="mt-4 rounded border border-red-200 bg-red-50 p-3 text-red-700 text-sm">
              {error}
            </div>
          )}
        </div>

        {/* Upload result — file info + column selection + compare */}
        {result && (
          <div className="space-y-6">
            {/* File info summary */}
            <div className="rounded-lg bg-white p-6 shadow-md">
              <h2 className="text-xl font-semibold text-gray-800 mb-4">
                Archivos Subidos
              </h2>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <FileInfoCard
                  label="Sistema Viejo"
                  fileId={result.file_id_viejo}
                  sheets={result.sheets_viejo}
                  totalRows={result.total_rows_viejo}
                />
                <FileInfoCard
                  label="Sistema Nuevo"
                  fileId={result.file_id_nuevo}
                  sheets={result.sheets_nuevo}
                  totalRows={result.total_rows_nuevo}
                />
              </div>
            </div>

            {/* Column selection + Compare */}
            <div className="rounded-lg bg-white p-6 shadow-md">
              <h2 className="text-xl font-semibold text-gray-800 mb-4">
                Seleccionar Columnas para Comparar
              </h2>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">
                    Columna — Sistema Viejo
                  </label>
                  <select
                    value={columnViejo}
                    onChange={(e) => setColumnViejo(e.target.value)}
                    className="block w-full rounded border border-gray-300 bg-white px-3 py-2 text-sm text-gray-700 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  >
                    {columnsViejo.length === 0 && (
                      <option value="">Cargando...</option>
                    )}
                    {columnsViejo.map((col) => (
                      <option key={col} value={col}>
                        {col}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">
                    Columna — Sistema Nuevo
                  </label>
                  <select
                    value={columnNuevo}
                    onChange={(e) => setColumnNuevo(e.target.value)}
                    className="block w-full rounded border border-gray-300 bg-white px-3 py-2 text-sm text-gray-700 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  >
                    {columnsNuevo.length === 0 && (
                      <option value="">Cargando...</option>
                    )}
                    {columnsNuevo.map((col) => (
                      <option key={col} value={col}>
                        {col}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <button
                onClick={handleCompare}
                disabled={
                  compareStatus === 'loading' ||
                  !columnViejo ||
                  !columnNuevo
                }
                className="mt-4 rounded bg-indigo-600 px-6 py-2 text-white font-medium hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                {compareStatus === 'loading' ? 'Comparando...' : 'Comparar'}
              </button>

              {compareError && (
                <div className="mt-4 rounded border border-red-200 bg-red-50 p-3 text-red-700 text-sm">
                  {compareError}
                </div>
              )}
            </div>

            {/* Preview tables */}
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2">
              <PreviewTable
                title="Sistema Viejo — Vista Previa"
                rows={result.preview_viejo}
              />
              <PreviewTable
                title="Sistema Nuevo — Vista Previa"
                rows={result.preview_nuevo}
              />
            </div>

            {/* Compare results */}
            {compareStatus === 'loading' && (
              <div className="flex items-center justify-center rounded-lg border border-dashed border-gray-300 bg-white py-16">
                <div className="text-center">
                  <div className="mx-auto mb-3 h-8 w-8 animate-spin rounded-full border-4 border-gray-200 border-t-indigo-600" />
                  <p className="text-sm text-gray-500">Comparando archivos...</p>
                </div>
              </div>
            )}

            {compareResult && compareStatus === 'success' && (
              <ResultsPanel
                results={compareResult.results}
                summary={compareResult.summary}
                exportParams={result ? {
                  file_id_viejo: result.file_id_viejo,
                  file_id_nuevo: result.file_id_nuevo,
                  column_viejo: columnViejo,
                  column_nuevo: columnNuevo,
                  sheet_viejo: result.sheets_viejo[0],
                  sheet_nuevo: result.sheets_nuevo[0],
                } : null}
              />
            )}

            {compareStatus === 'error' && compareError && (
              <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-red-700 text-sm">
                {compareError}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function FileInfoCard({
  label,
  fileId,
  sheets,
  totalRows,
}: {
  label: string;
  fileId: string;
  sheets: string[];
  totalRows: number;
}) {
  return (
    <div className="rounded border border-gray-200 p-4">
      <h3 className="font-medium text-gray-800 mb-2">{label}</h3>
      <p className="text-xs text-gray-500 font-mono mb-1">
        ID: {fileId}
      </p>
      <p className="text-sm text-gray-700">
        Sheets: {sheets.length > 0 ? sheets.join(', ') : 'N/A'}
      </p>
      <p className="text-sm text-gray-700">Rows: {totalRows}</p>
    </div>
  );
}

function PreviewTable({
  title,
  rows,
}: {
  title: string;
  rows: Record<string, unknown>[];
}) {
  if (rows.length === 0) {
    return (
      <div className="rounded-lg bg-white p-4 shadow">
        <h3 className="font-medium text-gray-800 mb-2">{title}</h3>
        <p className="text-sm text-gray-500">No data available.</p>
      </div>
    );
  }

  const columns = Object.keys(rows[0]);

  return (
    <div className="rounded-lg bg-white p-4 shadow overflow-x-auto">
      <h3 className="font-medium text-gray-800 mb-2">{title}</h3>
      <table className="min-w-full text-xs text-left">
        <thead>
          <tr className="border-b border-gray-200">
            {columns.map((col) => (
              <th key={col} className="px-2 py-1 font-medium text-gray-600">
                {col}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i} className="border-b border-gray-100 hover:bg-gray-50">
              {columns.map((col) => (
                <td key={col} className="px-2 py-1 text-gray-700">
                  {String(row[col] ?? '')}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default App;
