import axios from 'axios';

const API_URL = 'http://localhost:8000/api';

export const api = {
  ingest: async (text) => {
    const response = await axios.post(`${API_URL}/ingest`, { text });
    return response.data;
  },
  
  vectorSearch: async (queryText, topK = 10) => {
    const response = await axios.post(`${API_URL}/search/vector`, { 
      query_text: queryText, 
      top_k: topK 
    });
    return response.data;
  },
  
  graphSearch: async (startId, depth = 2) => {
    const response = await axios.get(`${API_URL}/search/graph`, { 
      params: { start_id: startId, depth } 
    });
    return response.data;
  },
  
  hybridSearch: async (query_text, alpha = 0.5, beta = 0.5, top_k = 10) => {
    const response = await axios.post(`${API_URL}/search/hybrid`, { query_text, alpha, beta, top_k });
    return response.data;
  },
  reset: async () => {
    const response = await axios.post(`${API_URL}/reset`);
    return response.data;
  },
  deleteDocument: async (id) => {
    const response = await axios.delete(`${API_URL}/documents/${id}`);
    return response.data;
  }
};
