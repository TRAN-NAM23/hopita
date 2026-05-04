import axios from 'axios';

const api = axios.create({
  baseURL: 'http://localhost:8000',
  timeout: 10000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('ai_auth_token');
  if (token) {
    config.headers = config.headers || {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export async function sendChatMessage(question, history, department = 'general', openaiApiKey = null) {
  const headers = {};
  if (openaiApiKey) headers['X-OPENAI-API-KEY'] = openaiApiKey;

  const response = await api.post(
    '/chat',
    { question, history, department },
    { headers }
  );
  return response.data;
}

export async function uploadFile(file) {
  const formData = new FormData();
  formData.append('file', file);
  
  // by default do not add uploaded file into knowledge base from UI
  // caller can override by passing addToKB flag as second arg
  formData.append('add_to_kb', 'false');
  const response = await api.post('/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
}

export async function fetchConversations() {
  const response = await api.get('/conversations');
  return response.data;
}

export async function fetchConversation(id) {
  const response = await api.get(`/conversations/${id}`);
  return response.data;
}
