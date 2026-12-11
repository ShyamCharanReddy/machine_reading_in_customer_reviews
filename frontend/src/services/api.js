import axios from 'axios';

const rawBaseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: rawBaseUrl.replace(/\/+$/, ''),
  timeout: 120000, // 2 minutes for large 5,000 review stress tests
});

export const analyzeUrl = async (url, benchmark_size = null, signal = undefined) => {
  const payload = {};
  if (url) payload.url = url.trim();
  if (benchmark_size) payload.benchmark_size = benchmark_size;

  const response = await api.post('/analyze-url', payload, { signal });
  return response.data;
};
