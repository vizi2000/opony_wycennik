import { useMemo } from 'react';
import { AgGridReact } from 'ag-grid-react';
import type { ColDef } from 'ag-grid-community';
import 'ag-grid-community/styles/ag-grid.css';
import 'ag-grid-community/styles/ag-theme-quartz.css';
import { PricingResultRow } from '../types/pricing';

interface ResultsTableProps {
  results: PricingResultRow[];
  onExport: (format: 'csv' | 'excel') => void;
}

const statusChipClass: Record<PricingResultRow['status'], string> = {
  matched: 'bg-green-100 text-green-700',
  similar: 'bg-amber-100 text-amber-700',
  not_found: 'bg-red-100 text-red-700',
  error: 'bg-red-100 text-red-700'
};

const ResultsTable = ({ results, onExport }: ResultsTableProps) => {
  const columnDefs = useMemo<ColDef<PricingResultRow>[]>(
    () => [
      { headerName: 'EAN', field: 'ean', flex: 1, minWidth: 140 },
      { headerName: 'Marka', field: 'brand', flex: 1, minWidth: 120 },
      { headerName: 'Model', field: 'model', flex: 1.2, minWidth: 160 },
      { headerName: 'Rozmiar', field: 'size', flex: 1, minWidth: 120 },
      {
        headerName: 'Cena zakupu',
        field: 'purchasePrice',
        valueFormatter: params => (params.value != null ? `${Number(params.value).toFixed(2)} PLN` : '—'),
        flex: 0.9,
        minWidth: 130
      },
      {
        headerName: 'Cena sugerowana',
        field: 'suggestedPrice',
        valueFormatter: params => (params.value != null ? `${Number(params.value).toFixed(2)} PLN` : '—'),
        flex: 0.9,
        minWidth: 150
      },
      {
        headerName: 'Marża',
        field: 'margin',
        valueFormatter: params => (params.value != null ? `${Number(params.value).toFixed(2)} PLN` : '—'),
        flex: 0.8,
        minWidth: 110
      },
      {
        headerName: 'Marża %',
        field: 'marginPercent',
        valueFormatter: params => (params.value != null ? `${Number(params.value).toFixed(1)}%` : '—'),
        flex: 0.8,
        minWidth: 110
      },
      {
        headerName: 'Status',
        field: 'status',
        cellRenderer: params => {
          const status = params.value as PricingResultRow['status'];
          const labelMap: Record<PricingResultRow['status'], string> = {
            matched: 'Dopasowana',
            similar: 'Podobna',
            not_found: 'Brak dopasowania',
            error: 'Błąd'
          };
          return `<span class="px-2 py-1 rounded-full text-xs font-medium ${statusChipClass[status]}">${labelMap[status]}</span>`;
        },
        flex: 0.8,
        minWidth: 140
      },
      {
        headerName: 'Powód',
        field: 'reason',
        valueFormatter: params => params.value ?? '—',
        flex: 1.2,
        minWidth: 180
      }
    ],
    []
  );

  return (
    <div className="mt-6">
      <div className="flex justify-between items-center mb-3">
        <h2 className="text-lg font-semibold">Wyniki wyceny</h2>
        <div className="inline-flex gap-2">
          <button
            className="px-3 py-2 text-sm bg-white border border-gray-200 rounded-lg hover:border-gray-300"
            onClick={() => onExport('csv')}
          >
            Eksport CSV
          </button>
          <button
            className="px-3 py-2 text-sm bg-brand-primary text-white rounded-lg hover:bg-blue-700"
            onClick={() => onExport('excel')}
          >
            Eksport Excel
          </button>
        </div>
      </div>
      <div className="ag-theme-quartz" style={{ width: '100%', minHeight: 400 }}>
        <AgGridReact<PricingResultRow>
          rowData={results}
          columnDefs={columnDefs}
          pagination
          paginationPageSize={20}
          animateRows
          suppressCellFocus
        />
      </div>
    </div>
  );
};

export default ResultsTable;
