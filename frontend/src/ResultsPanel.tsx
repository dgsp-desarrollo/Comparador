import { useState, useMemo } from 'react';

/* ------------------------------------------------------------------ */
/*  Types                                                             */
/* ------------------------------------------------------------------ */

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

interface ExportParams {
  file_id_viejo: string;
  file_id_nuevo: string;
  column_viejo: string;
  column_nuevo: string;
  sheet_viejo: string;
  sheet_nuevo: string;
}

interface ResultsPanelProps {
  results: CompareItem[];
  summary: CompareSummary;
  exportParams: ExportParams | null;
}

/* ------------------------------------------------------------------ */
/*  Status label helpers                                              */
/* ------------------------------------------------------------------ */

const STATUS_SOLO_NUEVO = 'Solo en Sistema Nuevo';

const STATUS_LABELS: Record<string, string> = {
  'Coincidencia Exacta': 'Coincidencia Exacta',
  'Coincidencia Probable': 'Coincidencia Probable',
  'Revisión Manual': 'Revisión Manual',
  'No Encontrado': 'No Encontrado',
  [STATUS_SOLO_NUEVO]: 'Solo en Sistema Nuevo',
};

const STATUS_BADGE_COLORS: Record<string, string> = {
  'Coincidencia Exacta': 'bg-green-100 text-green-800',
  'Coincidencia Probable': 'bg-teal-100 text-teal-800',
  'Revisión Manual': 'bg-amber-100 text-amber-800',
  'No Encontrado': 'bg-red-100 text-red-800',
  [STATUS_SOLO_NUEVO]: 'bg-violet-100 text-violet-800',
};

/* ------------------------------------------------------------------ */
/*  Sub-components                                                    */
/* ------------------------------------------------------------------ */

function StatusBadge({ status }: { status: string }) {
  const colorClass = STATUS_BADGE_COLORS[status] ?? 'bg-gray-100 text-gray-800';
  return (
    <span
      className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold ${colorClass}`}
    >
      {STATUS_LABELS[status] ?? status}
    </span>
  );
}

function SummaryBar({
  summary,
  filteredCount,
  totalAfterFilter,
}: {
  summary: CompareSummary;
  filteredCount: CompareSummary;
  totalAfterFilter: number;
}) {
  const descartados = summary.descartados_viejo + summary.descartados_nuevo;
  return (
    <div className="rounded-lg bg-white p-4 shadow-sm border border-gray-200">
      <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-sm">
        <span className="font-semibold text-gray-800">
          Total: {summary.total} resultados
        </span>

        {totalAfterFilter !== summary.total && (
          <span className="text-gray-500">
            Mostrando {totalAfterFilter} de {summary.total}
          </span>
        )}

        <div className="flex flex-wrap gap-3 ml-auto">
          <CountBadge label="Exacta" count={filteredCount.exacta} color="green" />
          <CountBadge label="Probable" count={filteredCount.probable} color="teal" />
          <CountBadge label="Revisión" count={filteredCount.revision} color="amber" />
          <CountBadge label="No Encontrado" count={filteredCount.no_encontrado} color="red" />
          <CountBadge label="Solo en Nuevo" count={filteredCount.solo_en_nuevo} color="violet" />
        </div>
      </div>

      {descartados > 0 && (
        <p className="mt-3 border-t border-gray-100 pt-2 text-xs text-gray-500">
          Se descartaron <strong>{descartados}</strong>{' '}
          {descartados === 1 ? 'fila vacía o sin nombre' : 'filas vacías o sin nombre'}
          {' '}({summary.descartados_viejo} en Sistema Viejo, {summary.descartados_nuevo} en
          Sistema Nuevo). No se cuentan como coincidencias.
        </p>
      )}
    </div>
  );
}

function CountBadge({
  label,
  count,
  color,
}: {
  label: string;
  count: number;
  color: 'green' | 'teal' | 'amber' | 'red' | 'violet';
}) {
  const dotColors: Record<string, string> = {
    green: 'bg-green-500',
    teal: 'bg-teal-500',
    amber: 'bg-amber-500',
    red: 'bg-red-500',
    violet: 'bg-violet-500',
  };
  return (
    <span className="inline-flex items-center gap-1.5 text-xs text-gray-600">
      <span className={`inline-block h-2 w-2 rounded-full ${dotColors[color]}`} />
      {label}: <strong>{count}</strong>
    </span>
  );
}

function StatusFilters({
  active,
  onChange,
  counts,
}: {
  active: string;
  onChange: (status: string) => void;
  counts: Record<string, number>;
}) {
  const filters = [
    { key: 'all', label: 'Todos' },
    { key: 'Coincidencia Exacta', label: 'Exacta' },
    { key: 'Coincidencia Probable', label: 'Probable' },
    { key: 'Revisión Manual', label: 'Revisión' },
    { key: 'No Encontrado', label: 'No Encontrado' },
    { key: STATUS_SOLO_NUEVO, label: 'Solo en Nuevo' },
  ];

  return (
    <div className="flex flex-wrap gap-2">
      {filters.map((f) => (
        <button
          key={f.key}
          onClick={() => onChange(f.key)}
          className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition-colors ${
            active === f.key
              ? 'bg-blue-600 text-white shadow-sm'
              : 'bg-white text-gray-600 border border-gray-300 hover:bg-gray-50'
          }`}
        >
          {f.label}
          {counts[f.key] !== undefined && (
            <span className="ml-1.5 opacity-70">({counts[f.key]})</span>
          )}
        </button>
      ))}
    </div>
  );
}

function SearchInput({
  value,
  onChange,
}: {
  value: string;
  onChange: (v: string) => void;
}) {
  return (
    <div className="relative">
      <input
        type="text"
        placeholder="Buscar por nombre..."
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="w-full rounded-lg border border-gray-300 bg-white py-2 pl-9 pr-3 text-sm text-gray-700 placeholder-gray-400 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
      />
      {/* Search icon */}
      <svg
        className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400"
        fill="none"
        stroke="currentColor"
        viewBox="0 0 24 24"
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={2}
          d="M21 21l-4.35-4.35M11 19a8 8 0 100-16 8 8 0 000 16z"
        />
      </svg>
    </div>
  );
}

function SimilarityBar({ value }: { value: number }) {
  const barColor =
    value >= 90 ? 'bg-green-500' : value >= 80 ? 'bg-teal-500' : value >= 60 ? 'bg-amber-500' : 'bg-red-500';
  return (
    <div className="flex items-center gap-2">
      <div className="h-2 w-16 overflow-hidden rounded-full bg-gray-200">
        <div
          className={`h-full rounded-full transition-all ${barColor}`}
          style={{ width: `${Math.max(value, 0)}%` }}
        />
      </div>
      <span className="text-xs font-medium text-gray-600 tabular-nums">
        {value.toFixed(0)}%
      </span>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  ResultsTable                                                      */
/* ------------------------------------------------------------------ */

function ResultsTable({ results }: { results: CompareItem[] }) {
  if (results.length === 0) {
    return (
      <div className="flex items-center justify-center rounded-lg border border-dashed border-gray-300 bg-white py-16">
        <p className="text-sm text-gray-500">No se encontraron resultados</p>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-gray-200 bg-white shadow-sm">
      <table className="min-w-full text-sm">
        <thead>
          <tr className="border-b border-gray-200 bg-gray-50">
            <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider text-gray-600">
              Sistema Viejo
            </th>
            <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider text-gray-600">
              Sistema Nuevo
            </th>
            <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider text-gray-600">
              % Similitud
            </th>
            <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider text-gray-600">
              Estado
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {results.map((item, idx) => (
            <tr key={idx} className="hover:bg-gray-50 transition-colors">
              <td className="px-4 py-2.5 text-gray-800 max-w-[200px] truncate">
                {item.nombre_viejo || '—'}
              </td>
              <td className="px-4 py-2.5 text-gray-800 max-w-[200px] truncate">
                {item.nombre_nuevo || '—'}
              </td>
              <td className="px-4 py-2.5">
                {/* A row that exists only in the new system has nothing to
                    score against, so a 0% bar would read as a bad match. */}
                {item.status === STATUS_SOLO_NUEVO ? (
                  <span className="text-xs text-gray-400">—</span>
                ) : (
                  <SimilarityBar value={item.similarity} />
                )}
              </td>
              <td className="px-4 py-2.5">
                <StatusBadge status={item.status} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Main component                                                    */
/* ------------------------------------------------------------------ */

export default function ResultsPanel({ results, summary, exportParams }: ResultsPanelProps) {
  const [statusFilter, setStatusFilter] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [descargandoXlsx, setDescargandoXlsx] = useState(false);
  const [descargandoCsv, setDescargandoCsv] = useState(false);

  const filtered = useMemo(() => {
    const q = searchQuery.toLowerCase().trim();
    return results.filter((r) => {
      // Status filter
      if (statusFilter !== 'all' && r.status !== statusFilter) return false;
      // Search filter
      if (q) {
        return (
          r.nombre_viejo.toLowerCase().includes(q) ||
          r.nombre_nuevo.toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [results, statusFilter, searchQuery]);

  const filteredCounts = useMemo(() => {
    const c: Record<string, number> = { all: filtered.length };
    for (const r of filtered) {
      c[r.status] = (c[r.status] ?? 0) + 1;
    }
    return c;
  }, [filtered]);

  const filteredSummary = useMemo(() => {
    return {
      total: filtered.length,
      exacta: filteredCounts['Coincidencia Exacta'] ?? 0,
      probable: filteredCounts['Coincidencia Probable'] ?? 0,
      revision: filteredCounts['Revisión Manual'] ?? 0,
      no_encontrado: filteredCounts['No Encontrado'] ?? 0,
      solo_en_nuevo: filteredCounts[STATUS_SOLO_NUEVO] ?? 0,
      // Discards are a property of the source files, not of the current
      // filter, so they are passed through unchanged.
      descartados_viejo: summary.descartados_viejo,
      descartados_nuevo: summary.descartados_nuevo,
    };
  }, [filtered, filteredCounts, summary]);

  const buildExportUrl = (format: 'xlsx' | 'csv'): string => {
    if (!exportParams) return '#';
    const p = new URLSearchParams({
      file_id_viejo: exportParams.file_id_viejo,
      file_id_nuevo: exportParams.file_id_nuevo,
      column_viejo: exportParams.column_viejo,
      column_nuevo: exportParams.column_nuevo,
      sheet_viejo: exportParams.sheet_viejo,
      sheet_nuevo: exportParams.sheet_nuevo,
    });
    return `/api/export/${format}?${p.toString()}`;
  };

  const handleDownload = (format: 'xlsx' | 'csv') => {
    const setter = format === 'xlsx' ? setDescargandoXlsx : setDescargandoCsv;
    setter(true);
    window.open(buildExportUrl(format), '_blank');
    // Reset after 3s — the browser handles the actual download dialog
    setTimeout(() => setter(false), 3000);
  };

  return (
    <div className="space-y-4">
      <h2 className="text-xl font-semibold text-gray-800">Resultados de Comparación</h2>

      <SummaryBar
        summary={summary}
        filteredCount={filteredSummary}
        totalAfterFilter={filtered.length}
      />

      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={() => handleDownload('xlsx')}
          disabled={!exportParams || descargandoXlsx}
          className="rounded bg-green-600 px-4 py-2 text-sm font-medium text-white hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {descargandoXlsx ? 'Descargando...' : 'Descargar Excel'}
        </button>
        <button
          type="button"
          onClick={() => handleDownload('csv')}
          disabled={!exportParams || descargandoCsv}
          className="rounded bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {descargandoCsv ? 'Descargando...' : 'Descargar CSV'}
        </button>
      </div>

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <StatusFilters
          active={statusFilter}
          onChange={setStatusFilter}
          counts={filteredCounts}
        />
        <div className="w-full sm:w-64">
          <SearchInput value={searchQuery} onChange={setSearchQuery} />
        </div>
      </div>

      <ResultsTable results={filtered} />
    </div>
  );
}
