import { useEffect, useState } from 'react';
import { getUploadStatus } from '../services/api';
import { PricingStatus, UploadStatusResponse } from '../types/pricing';

interface UploadStatusCardProps {
  uploadId: string;
  refreshInterval?: number;
  onComplete?: (status: UploadStatusResponse) => void;
}

const STATUS_LABELS: Record<PricingStatus, string> = {
  pending: 'Oczekuje',
  processing: 'Przetwarzanie',
  completed: 'Zakończone',
  error: 'Błąd'
};

const UploadStatusCard = ({ uploadId, refreshInterval = 5000, onComplete }: UploadStatusCardProps) => {
  const [status, setStatus] = useState<UploadStatusResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let timer: ReturnType<typeof setTimeout> | null = null;

    const fetchStatus = async () => {
      try {
        const response = await getUploadStatus(uploadId);
        setStatus(response);
        if (response.status === 'completed' || response.status === 'error') {
          onComplete?.(response);
        } else {
          timer = setTimeout(fetchStatus, refreshInterval);
        }
      } catch (err) {
        if (err instanceof Error) {
          setError(err.message);
        } else {
          setError('Nie udało się pobrać statusu');
        }
      }
    };

    fetchStatus();
    return () => {
      if (timer) {
        clearTimeout(timer);
      }
    };
  }, [uploadId, refreshInterval, onComplete]);

  if (error) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-4">
        <p className="text-sm text-red-700">{error}</p>
      </div>
    );
  }

  if (!status) {
    return (
      <div className="rounded-lg border border-gray-200 bg-white p-4">
        <p className="text-sm text-gray-500">Ładowanie statusu...</p>
      </div>
    );
  }

  const progress = status.total_rows ? Math.round((status.processed_rows / status.total_rows) * 100) : 0;

  return (
    <div className="rounded-xl border border-gray-200 bg-white p-5">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-gray-500">ID przesyłki</p>
          <p className="text-lg font-semibold text-gray-900">{uploadId}</p>
        </div>
        <span className="rounded-full bg-blue-50 px-3 py-1 text-sm font-medium text-brand-primary">
          {STATUS_LABELS[status.status]}
        </span>
      </div>

      <div className="mt-4">
        <div className="flex justify-between text-xs text-gray-500">
          <span>Przetworzone</span>
          <span>
            {status.processed_rows}/{status.total_rows || status.row_count || 0}
          </span>
        </div>
        <div className="mt-2 h-2 rounded-full bg-gray-100">
          <div
            className="h-2 rounded-full bg-brand-primary transition-all"
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      {status.warnings?.length ? (
        <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 p-3">
          <p className="text-xs font-medium text-amber-700">Ostrzeżenia</p>
          <ul className="mt-1 list-disc list-inside text-xs text-amber-700">
            {status.warnings.map(warning => (
              <li key={warning}>{warning}</li>
            ))}
          </ul>
        </div>
      ) : null}

      {status.errors?.length ? (
        <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3">
          <p className="text-xs font-medium text-red-700">Błędy</p>
          <ul className="mt-1 list-disc list-inside text-xs text-red-700">
            {status.errors.map(errMsg => (
              <li key={errMsg}>{errMsg}</li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  );
};

export default UploadStatusCard;
