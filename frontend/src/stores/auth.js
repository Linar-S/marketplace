import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { login as loginRequest, me, register as registerRequest } from '../api/auth.js'
import { extractErrorMessage } from '../utils/errors.js'
import { getToken, setToken } from '../utils/storage.js'
import { useCartStore } from './cart.js'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(getToken())
  const user = ref(null)
  const loading = ref(false)
  const error = ref(null)
  const initialized = ref(false)

  let sessionPromise = null

  const isAuthenticated = computed(() => Boolean(token.value))

  const applyToken = (newToken) => {
    token.value = newToken
    setToken(newToken)
  }

  const fetchUser = async () => {
    if (!token.value) return null
    try {
      const data = await me()
      user.value = data
      return data
    } catch (err) {
      if (err.response?.status === 401) {
        user.value = null
        applyToken(null)
      }
      throw err
    }
  }

  /**
   * Restores the session from the persisted token exactly once.
   * Safe to call from the router guard and the app shell concurrently.
   */
  const ensureSession = async () => {
    if (sessionPromise) return sessionPromise
    sessionPromise = (async () => {
      try {
        if (token.value && !user.value) {
          await fetchUser()
        }
      } catch {
        // An invalid/expired token is dropped by fetchUser itself.
      } finally {
        initialized.value = true
      }
    })()
    return sessionPromise
  }

  const loginUser = async (email, password) => {
    loading.value = true
    error.value = null
    try {
      const data = await loginRequest({ email, password })
      applyToken(data.access_token)
      await fetchUser()
      await mergeGuestCart()
      return data
    } catch (err) {
      error.value = extractErrorMessage(err, 'Ошибка входа')
      throw err
    } finally {
      loading.value = false
    }
  }

  const registerUser = async (email, password, fullName) => {
    loading.value = true
    error.value = null
    try {
      const data = await registerRequest({ email, password, full_name: fullName })
      applyToken(data.access_token)
      await fetchUser()
      await mergeGuestCart()
      return data
    } catch (err) {
      error.value = extractErrorMessage(err, 'Ошибка регистрации')
      throw err
    } finally {
      loading.value = false
    }
  }

  const mergeGuestCart = async () => {
    const cartStore = useCartStore()
    try {
      await cartStore.mergeGuest()
    } catch {
      // A failed merge (e.g. Redis is down) must not break the login flow.
    }
  }

  const logout = () => {
    user.value = null
    error.value = null
    initialized.value = true
    sessionPromise = Promise.resolve()
    applyToken(null)
  }

  const clearError = () => {
    error.value = null
  }

  return {
    token,
    user,
    loading,
    error,
    initialized,
    isAuthenticated,
    ensureSession,
    fetchUser,
    login: loginUser,
    register: registerUser,
    logout,
    clearError,
  }
})
