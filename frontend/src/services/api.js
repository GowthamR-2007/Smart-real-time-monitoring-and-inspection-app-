import axios from 'axios'

const RAW_API_BASE = import.meta.env.VITE_API_BASE_URL || '/api'
const API_BASE_URL = RAW_API_BASE.replace(/\/+$/, '')

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('sm_access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && !error.config?.url?.includes('/auth/login')) {
      localStorage.removeItem('sm_access_token')
      localStorage.removeItem('sm_user')
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  }
)

export function getErrorMessage(err, fallback = 'An unexpected error occurred') {
  return err?.response?.data?.error || err?.message || fallback
}

export function getProtectedFileUrl(relativePath) {
  if (!relativePath) return null
  const token = localStorage.getItem('sm_access_token')
  const base = API_BASE_URL.replace(/\/$/, '')
  return `${base}/uploads/${relativePath}?token=${encodeURIComponent(token || '')}`
}

export default api
