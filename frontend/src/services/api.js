import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  timeout: 120000, // 2 minutes for large 5,000 review stress tests
});

export const analyzeUrl = async (url, benchmark_size = null) => {
  try {
    const payload = {};
    if (url) payload.url = url;
    if (benchmark_size) payload.benchmark_size = benchmark_size;
    
    const response = await api.post('/analyze-url', payload);
    return response.data;
  } catch (error) {
    console.error('Error analyzing reviews:', error);
    throw error;
  }
};
