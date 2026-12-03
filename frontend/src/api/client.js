import axios from 'axios'
import { getToken, setToken, getCartToken } from '../utils/storage.js'

export const UNAUTHORIZED_EVENT = 'auth:unauthorized'

const apiClient = axios.create({
  baseURL: '/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
})

apiClient.interceptors.request.use((config) => {
  const token = getToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }

  const cartToken = getCartToken()
  if (cartToken && config.url?.startsWith('/cart')) {
    config.headers['X-Cart-Token'] = cartToken
  }

  return config
})

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status
    const url = error.config?.url || ''
    const isAuthRequest = url.includes('/auth/login') || url.includes('/auth/register')

    if (status === 401 && !isAuthRequest) {
      setToken(null)
      if (typeof window !== 'undefined') {
        window.dispatchEvent(new CustomEvent(UNAUTHORIZED_EVENT))
      }
    }

    return Promise.reject(error)
  },
)

export default apiClient
