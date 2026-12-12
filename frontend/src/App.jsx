import React, { useState, useRef, useEffect } from 'react';
import InputSection from './components/InputSection';
import ResultsDashboard from './components/ResultsDashboard';
import ComparisonView from './components/ComparisonView';
import { analyzeReviews } from './services/api';
import { Activity } from 'lucide-react';

function App() {
  const [isLoading, setIsLoading] = useState(false);
  const [data, setData] = useState(null);
  const [baseline, setBaseline] = useState(null);
  const [error, setError] = useState(null);
  const abortControllerRef = useRef(null);

  useEffect(() => {
    return () => abortControllerRef.current?.abort();
  }, []);

  const handleAnalyze = async (options) => {
    abortControllerRef.current?.abort();
    const controller = new AbortController();
    abortControllerRef.current = controller;

    setIsLoading(true);
    setError(null);
    setData(null);
    try {
      const result = await analyzeReviews({ ...options, signal: controller.signal });
      if (!controller.signal.aborted) {
        setData(result);
      }
    } catch (err) {
      if (err.name === 'CanceledError' || err.code === 'ERR_CANCELED') {
        return;
      }
      setError(err.response?.data?.detail || err.message || 'An error occurred while evaluating reviews.');
    } finally {
      if (abortControllerRef.current === controller) {
        setIsLoading(false);
      }
    }
  };

  const handlePinBaseline = () => {
    if (data) {
      setBaseline(data);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 text-gray-900 font-sans pb-12">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <div className="flex items-center gap-2">
              <div className="p-2 bg-blue-600 rounded-lg">
                <Activity className="h-6 w-6 text-white" />
              </div>
              <h1 className="text-2xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-blue-600 to-indigo-600">
                SentiInsight AI
              </h1>
            </div>
            <div className="flex items-center gap-3">
              <span className="text-xs font-semibold px-2.5 py-1 bg-indigo-50 text-indigo-700 border border-indigo-200 rounded-full">
                Enterprise 2026 Edition
              </span>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 mt-10">
        <div className="max-w-3xl mx-auto text-center mb-10">
          <h2 className="text-3xl font-extrabold text-gray-900 sm:text-4xl">
            Production-Scale Sentiment & Intelligence
          </h2>
          <p className="mt-4 text-lg text-gray-500">
            Cascaded VADER + hardware-aware RoBERTa inference, aspect-level citation mining, ground-truth evaluation, and verifiable latency telemetry.
          </p>
        </div>

        <InputSection onAnalyze={handleAnalyze} isLoading={isLoading} hasBaseline={Boolean(baseline)} />

        {error && (
          <div className="bg-red-50 border-l-4 border-red-400 p-4 mb-8 rounded shadow-sm">
            <p className="text-red-700 text-sm font-medium">{error}</p>
          </div>
        )}

        {baseline && data && baseline !== data && (
          <ComparisonView
            baseline={baseline}
            challenger={data}
            onClear={() => setBaseline(null)}
          />
        )}

        {data && (
          <ResultsDashboard
            data={data}
            onPinBaseline={handlePinBaseline}
            isPinnedBaseline={baseline === data}
          />
        )}
      </main>
    </div>
  );
}

export default App;
