import axios from 'axios';

const authApi = axios.create({
  baseURL: 'http://localhost:8000',
  timeout: 10000,
});

export async function loginUser(username, password) {
  const response = await authApi.post('/auth/login', { username, password });
  return response.data;
}

export async function registerUser(username, password, email, fullname, phone, role = 'Nhân sự') {
  const response = await authApi.post('/auth/register', {
    username,
    password,
    email,
    fullname,
    phone,
    role,
  });
  return response.data;
}

export async function fetchCurrentUser(token) {
  const response = await authApi.get('/auth/me', {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });
  return response.data;
}
