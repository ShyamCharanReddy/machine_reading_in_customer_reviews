import axios from 'axios';

const rawBaseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: rawBaseUrl.replace(/\/+$/, ''),
  timeout: 120000, // 2 minutes for large 5,000 review stress tests
});

export const analyzeReviews = async (optionsOrUrl, benchmarkSize = null, signal = undefined) => {
  let payload = {};
  let reqSignal = signal;

  if (optionsOrUrl && typeof optionsOrUrl === 'object') {
    const {
      url,
      benchmark_size,
      csv_content,
      reviews,
      source_label,
      signal: optSignal,
    } = optionsOrUrl;
    if (url) payload.url = url.trim();
    if (benchmark_size) payload.benchmark_size = benchmark_size;
    if (csv_content) payload.csv_content = csv_content;
    if (reviews) payload.reviews = reviews;
    if (source_label) payload.source_label = source_label.trim();
    reqSignal = optSignal ?? signal;
  } else {
    if (optionsOrUrl) payload.url = String(optionsOrUrl).trim();
    if (benchmarkSize) payload.benchmark_size = benchmarkSize;
  }

  const response = await api.post('/analyze-url', payload, { signal: reqSignal });
  return response.data;
};

// Backward-compatible alias
export const analyzeUrl = analyzeReviews;
