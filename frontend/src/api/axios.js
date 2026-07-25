/**
 * Shared axios instance. Attaches the JWT (if present) to every request
 * and centralizes the base URL so components never hardcode it.
 */
import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

export default api
