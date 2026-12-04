import { defineStore } from 'pinia'
import { ref } from 'vue'
import { getOrders, getOrder, startCheckout as startCheckoutRequest } from '../api/orders.js'
import { extractErrorMessage } from '../utils/errors.js'

export const useOrdersStore = defineStore('orders', () => {
  const orders = ref([])
  const loading = ref(false)
  const error = ref(null)

  const fetchOrders = async () => {
    loading.value = true
    error.value = null
    try {
      const data = await getOrders()
      orders.value = data.items || []
      return data
    } catch (err) {
      error.value = extractErrorMessage(err, 'Ошибка загрузки заказов')
      throw err
    } finally {
      loading.value = false
    }
  }

  const fetchOrder = async (orderId) => {
    loading.value = true
    error.value = null
    try {
      return await getOrder(orderId)
    } catch (err) {
      error.value = extractErrorMessage(err, 'Ошибка загрузки заказа')
      throw err
    } finally {
      loading.value = false
    }
  }

  const startCheckout = async () => {
    loading.value = true
    error.value = null
    try {
      return await startCheckoutRequest()
    } catch (err) {
      error.value = extractErrorMessage(err, 'Не удалось перейти к оплате')
      throw err
    } finally {
      loading.value = false
    }
  }

  const clearError = () => {
    error.value = null
  }

  return {
    orders,
    loading,
    error,
    fetchOrders,
    fetchOrder,
    startCheckout,
    clearError,
  }
})
