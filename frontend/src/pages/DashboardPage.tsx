import { useCallback, useState } from 'react';
import FileUpload from '../components/FileUpload';
import UploadStatusCard from '../components/UploadStatusCard';
import ResultsTable from '../components/ResultsTable';
import SimilarMatchesDialog from '../components/SimilarMatchesDialog';
import { exportResults, getUploadResults } from '../services/api';
import { PricingResultRow, UploadStatusResponse } from '../types/pricing';

const DashboardPage = () => {
  const [activeUpload, setActiveUpload] = useState<string | null>(null);
  const [results, setResults] = useState<PricingResultRow[]>([]);
  const [similarDialogOpen, setSimilarDialogOpen] = useState(false);
  const [similarItems, setSimilarItems] = useState<{
    ean: string;
    brand: string;
    model: string;
    size: string;
    similarityScore: number;
    differences: string[];
  }[]>([]);

  const handleUploadComplete = useCallback((uploadId: string) => {
    setActiveUpload(uploadId);
    setResults([]);

    const entry = { id: uploadId, timestamp: new Date().toISOString() };
    const historyRaw = localStorage.getItem('upload_history');
    const history = historyRaw ? (JSON.parse(historyRaw) as typeof entry[]) : [];
    localStorage.setItem('upload_history', JSON.stringify([entry, ...history].slice(0, 20)));
  }, []);

  const handleStatusComplete = useCallback(async (status: UploadStatusResponse) => {
    if (status.status === 'completed') {
      const data = await getUploadResults(status.upload_id);
      setResults(data);
    }
  }, []);

  const handleExport = useCallback(
    (format: 'csv' | 'excel') => {
      if (!activeUpload) {
        return;
      }
      exportResults(activeUpload, format);
    },
    [activeUpload]
  );

  const showSimilar = useCallback(() => {
    const similarResults = results
      .filter(row => row.status === 'similar')
      .slice(0, 5)
      .map(row => ({
        ean: row.ean,
        brand: row.brand,
        model: row.model,
        size: row.size,
        similarityScore: row.competitiveScore ?? 0,
        differences: ['Inny DOT', 'Różnica w ilości zestawów']
      }));
    setSimilarItems(similarResults);
    setSimilarDialogOpen(true);
  }, [results]);

  return (
    <div className="min-h-screen bg-gray-50 pb-16">
      <header className="border-b border-gray-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-col gap-2 px-6 py-6 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-2xl font-semibold text-gray-900">Wycennik opon</h1>
            <p className="text-sm text-gray-500">Prześlij plik, otrzymaj rekomendacje i porównaj się z konkurencją.</p>
          </div>
          {results.length > 0 && (
            <button
              onClick={showSimilar}
              className="inline-flex items-center justify-center rounded-lg border border-gray-200 bg-white px-4 py-2 text-sm font-medium text-gray-600 hover:border-gray-300"
            >
              Zobacz podobne oferty
            </button>
          )}
        </div>
      </header>

      <main className="mx-auto mt-10 max-w-6xl px-6">
        <section>
          <FileUpload onUploadComplete={handleUploadComplete} />
        </section>

        {activeUpload && (
          <section className="mt-8">
            <UploadStatusCard uploadId={activeUpload} onComplete={handleStatusComplete} />
          </section>
        )}

        {results.length > 0 && (
          <section className="mt-10">
            <ResultsTable results={results} onExport={handleExport} />
          </section>
        )}
      </main>

      <SimilarMatchesDialog open={similarDialogOpen} onClose={() => setSimilarDialogOpen(false)} items={similarItems} />
    </div>
  );
};

export default DashboardPage;
