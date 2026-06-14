import axios from 'axios'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  withCredentials: true,
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message = error.response?.data?.detail || error.message || '请求失败'
    return Promise.reject(new Error(Array.isArray(message) ? message[0]?.msg : message))
  },
)

export function getMe() {
  return api.get('/api/auth/me')
}

export function mockLogin() {
  return api.post('/api/auth/mock-login')
}

export function logout() {
  return api.post('/api/auth/logout')
}

