import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { register, login, me } from '@/api/auth'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('token') || null)
  const user = ref(null)
  const loading = ref(false)
  const error = ref(null)

  const isAuthenticated = computed(() => !!token.value)

  const setToken = (newToken) => {
    token.value = newToken
    if (newToken) {
      localStorage.setItem('token', newToken)
    } else {
      localStorage.removeItem('token')
    }
  }

  const loginUser = async (email, password) => {
    loading.value = true
    error.value = null
    try {
      const data = await login({ email, password })
      setToken(data.access_token)
      await fetchUser()
      return data
    } catch (err) {
      error.value = err.response?.data?.detail || 'Ошибка входа'
      throw err
    } finally {
      loading.value = false
    }
  }

  const registerUser = async (email, password, fullName) => {
    loading.value = true
    error.value = null
    try {
      const data = await register({ email, password, full_name: fullName })
      setToken(data.access_token)
      await fetchUser()
      return data
    } catch (err) {
      error.value = err.response?.data?.detail || 'Ошибка регистрации'
      throw err
    } finally {
      loading.value = false
    }
  }

  const fetchUser = async () => {
    if (!token.value) return
    try {
      const data = await me()
      user.value = data
    } catch (err) {
      user.value = null
      setToken(null)
    }
  }

  const logout = () => {
    user.value = null
    setToken(null)
  }

  return {
    token,
    user,
    loading,
    error,
    isAuthenticated,
    setToken,
    login: loginUser,
    register: registerUser,
    fetchUser,
    logout,
  }
})