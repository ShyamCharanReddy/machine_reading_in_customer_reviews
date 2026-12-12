import React, { useState } from 'react';
import { Search, Loader2, Gauge, Database, Upload, FileText, Link2 } from 'lucide-react';

export default function InputSection({ onAnalyze, isLoading, hasBaseline }) {
  const [activeTab, setActiveTab] = useState('benchmark');
  const [url, setUrl] = useState('');
  const [rawText, setRawText] = useState('');
  const [sourceLabel, setSourceLabel] = useState('');
  const [fileName, setFileName] = useState('');

  const handleUrlSubmit = (e) => {
    e.preventDefault();
    if (url.trim()) {
      onAnalyze({ url: url.trim() });
    }
  };

  const handleBenchmarkClick = (size) => {
    onAnalyze({ benchmark_size: size });
  };

  const handleFileChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setFileName(file.name);
    if (!sourceLabel) {
      setSourceLabel(file.name.replace(/\.(csv|json|txt)$/i, ''));
    }
    const content = await file.text();
    setRawText(content);
  };

  const handleCustomSubmit = (e) => {
    e.preventDefault();
    if (rawText.trim()) {
      onAnalyze({
        csv_content: rawText,
        source_label: sourceLabel.trim() || fileName || 'Custom Dataset',
      });
    }
  };

  const tabClass = (tab) =>
    `px-3.5 py-2 text-xs font-semibold rounded-md transition-colors flex items-center gap-1.5 ${
      activeTab === tab
        ? 'bg-indigo-600 text-white shadow-sm'
        : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
    }`;

  return (
    <div className="bg-white shadow-sm rounded-lg p-6 mb-8 border border-gray-100">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-5">
        <div>
          <h2 className="text-lg font-semibold text-gray-800">
            Analyze Customer Reviews {hasBaseline && <span className="text-xs font-medium text-indigo-600 ml-1">(Comparing against Baseline A)</span>}
          </h2>
          <p className="text-xs text-gray-500">
            Run Stanford SNAP scale benchmarks, upload CSV/JSON datasets, or scrape a live product URL
          </p>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <button type="button" onClick={() => setActiveTab('benchmark')} className={tabClass('benchmark')}>
            <Gauge className="h-3.5 w-3.5" /> Benchmark Suite
          </button>
          <button type="button" onClick={() => setActiveTab('custom')} className={tabClass('custom')}>
            <Upload className="h-3.5 w-3.5" /> CSV / Paste Reviews
          </button>
          <button type="button" onClick={() => setActiveTab('url')} className={tabClass('url')}>
            <Link2 className="h-3.5 w-3.5" /> Live Product URL
          </button>
        </div>
      </div>

      {activeTab === 'benchmark' && (
        <div className="bg-gray-50 border border-gray-200/80 rounded-lg p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="text-xs text-gray-600">
            <span className="font-semibold text-gray-800 block mb-0.5">Stanford SNAP Amazon Benchmark Pool</span>
            Evaluates real product reviews with ground-truth star-rating accuracy, Macro-F1, and routing telemetry.
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <button
              type="button"
              disabled={isLoading}
              onClick={() => handleBenchmarkClick(100)}
              className="px-3.5 py-2 text-xs font-medium bg-white hover:bg-gray-100 text-gray-700 border border-gray-300 rounded-md transition-colors disabled:opacity-50"
            >
              100 Reviews
            </button>
            <button
              type="button"
              disabled={isLoading}
              onClick={() => handleBenchmarkClick(1000)}
              className="px-3.5 py-2 text-xs font-medium bg-indigo-50 hover:bg-indigo-100 text-indigo-700 border border-indigo-200 rounded-md transition-colors disabled:opacity-50"
            >
              1,000 Reviews
            </button>
            <button
              type="button"
              disabled={isLoading}
              onClick={() => handleBenchmarkClick(5000)}
              className="px-4 py-2 text-xs font-semibold bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white rounded-md shadow-sm transition-all disabled:opacity-50 flex items-center gap-1.5"
            >
              {isLoading ? <Loader2 className="animate-spin h-3.5 w-3.5" /> : <Database className="h-3.5 w-3.5" />}
              5,000 Scale Stress Test
            </button>
          </div>
        </div>
      )}

      {activeTab === 'custom' && (
        <form onSubmit={handleCustomSubmit} className="space-y-3">
          <div className="flex flex-col sm:flex-row gap-3">
            <label className="flex items-center justify-center gap-2 px-4 py-2.5 border border-dashed border-indigo-300 bg-indigo-50/50 hover:bg-indigo-50 rounded-md cursor-pointer text-xs font-medium text-indigo-700 transition-colors">
              <FileText className="h-4 w-4" />
              <span>{fileName ? `Loaded: ${fileName}` : 'Upload .CSV, .JSON, or .TXT'}</span>
              <input
                type="file"
                accept=".csv,.json,.txt"
                onChange={handleFileChange}
                disabled={isLoading}
                className="hidden"
              />
            </label>
            <input
              type="text"
              value={sourceLabel}
              onChange={(e) => setSourceLabel(e.target.value)}
              disabled={isLoading}
              placeholder="Product / Dataset Label (e.g. Sony WH-1000XM5)"
              className="flex-1 px-3 py-2 border border-gray-300 rounded-md text-sm bg-gray-50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <textarea
            rows={4}
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            disabled={isLoading}
            placeholder={"Paste one review per line, or CSV with 'text' (and optional 'rating') column...\nExample:\ntext,rating\nGreat audio quality and solid build!,5\nCable stopped working after 2 days,1"}
            className="w-full p-3 border border-gray-300 rounded-md text-xs font-mono bg-gray-50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
          <div className="flex justify-end">
            <button
              type="submit"
              disabled={isLoading || !rawText.trim()}
              className="inline-flex items-center px-5 py-2.5 text-sm font-medium rounded-md shadow-sm text-white bg-indigo-600 hover:bg-indigo-700 disabled:bg-indigo-300 disabled:cursor-not-allowed transition-colors"
            >
              {isLoading ? (
                <>
                  <Loader2 className="animate-spin -ml-1 mr-2 h-4 w-4" /> Evaluating...
                </>
              ) : (
                'Analyze Dataset'
              )}
            </button>
          </div>
        </form>
      )}

      {activeTab === 'url' && (
        <form onSubmit={handleUrlSubmit} className="flex gap-4">
          <div className="relative flex-1">
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <Search className="h-5 w-5 text-gray-400" />
            </div>
            <input
              type="url"
              className="block w-full pl-10 pr-3 py-3 border border-gray-300 rounded-md leading-5 bg-gray-50 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:bg-white sm:text-sm transition-colors duration-200"
              placeholder="Paste Amazon/e-commerce product URL here... (e.g. https://amazon.com/dp/...)"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              disabled={isLoading}
            />
          </div>
          <button
            type="submit"
            disabled={isLoading || !url.trim()}
            className="inline-flex items-center px-6 py-3 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:bg-blue-400 disabled:cursor-not-allowed transition-colors duration-200"
          >
            {isLoading ? (
              <>
                <Loader2 className="animate-spin -ml-1 mr-2 h-5 w-5" />
                Evaluating...
              </>
            ) : (
              'Analyze URL'
            )}
          </button>
        </form>
      )}
    </div>
  );
}
