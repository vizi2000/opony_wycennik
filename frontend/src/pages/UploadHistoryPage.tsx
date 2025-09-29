import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getUploadStatus } from '../services/api';
import { UploadStatusResponse } from '../types/pricing';

interface StoredUpload {
  id: string;
  timestamp: string;
}

const UploadHistoryPage = () => {
  const [history, setHistory] = useState<StoredUpload[]>(() => {
    const item = localStorage.getItem('upload_history');
    if (!item) {
      return [];
    }
    try {
      return JSON.parse(item) as StoredUpload[];
    } catch (err) {
      console.error('Failed to parse upload history', err);
      return [];
    }
  });
  const [statuses, setStatuses] = useState<Record<string, UploadStatusResponse>>({});

  useEffect(() => {
    const fetchStatuses = async () => {
      const responses: Record<string, UploadStatusResponse> = {};
      for (const entry of history) {
        try {
          responses[entry.id] = await getUploadStatus(entry.id);
        } catch (err) {
          console.error('Failed to fetch status', err);
        }
      }
      setStatuses(responses);
    };

    if (history.length > 0) {
      fetchStatuses();
    }
  }, [history]);

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="mx-auto max-w-5xl px-6 py-10">
        <Link to="/" className="text-sm text-gray-500 hover:text-gray-700">
          ← Powrót do wyceny
        </Link>
        <h1 className="mt-4 text-2xl font-semibold text-gray-900">Historia przesłanych plików</h1>
        <p className="mt-1 text-sm text-gray-500">Lista ostatnich przesłań zapisywana lokalnie w przeglądarce.</p>

        <div className="mt-8 space-y-4">
          {history.length === 0 && <p className="text-sm text-gray-500">Brak zapisanych przesłań.</p>}

          {history.map(entry => {
            const status = statuses[entry.id];
            return (
              <div key={entry.id} className="rounded-xl border border-gray-200 bg-white p-5">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="text-sm font-medium text-gray-500">ID:</p>
                    <p className="text-lg font-semibold text-gray-900">{entry.id}</p>
                    <p className="mt-1 text-xs text-gray-400">{new Date(entry.timestamp).toLocaleString()}</p>
                  </div>
                  {status ? (
                    <div className="text-right">
                      <p className="text-xs text-gray-500">Status</p>
                      <p className="text-sm font-medium text-gray-900">{status.status}</p>
                      <p className="text-xs text-gray-500">
                        {status.processed_rows}/{status.total_rows || status.row_count || 0} wierszy
                      </p>
                    </div>
                  ) : (
                    <p className="text-xs text-gray-400">Ładowanie statusu...</p>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};

export default UploadHistoryPage;
