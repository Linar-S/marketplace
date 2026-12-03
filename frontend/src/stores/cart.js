import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { getCart, addCartItem, updateCartItem, removeCartItem } from '@/api/cart'

export const useCartStore = defineStore('cart', () => {
  const items = ref([])
  const total = ref(0)
  const loading = ref(false)
  const error = ref(null)

  const itemCount = computed(() => items.value.reduce((sum, item) => sum + item.quantity, 0))

  const fetchCart = async () => {
    loading.value = true
    error.value = null
    try {
      const data = await getCart()
      items.value = data.items || []
      total.value = data.total || 0
      return data
    } catch (err) {
      error.value = err.response?.data?.detail || 'Ошибка загрузки корзины'
      throw err
    } finally {
      loading.value = false
    }
  }

  const addItem = async (productId, quantity = 1) => {
    loading.value = true
    error.value = null
    try {
      const data = await addCartItem(productId, quantity)
      items.value = data.items || []
      total.value = data.total || 0
      return data
    } catch (err) {
      error.value = err.response?.data?.detail || 'Ошибка добавления в корзину'
      throw err
    } finally {
      loading.value = false
    }
  }

  const setQuantity = async (productId, quantity) => {
    if (quantity === 0) {
      return removeItem(productId)
    }
    loading.value = true
    error.value = null
    try {
      const data = await updateCartItem(productId, quantity)
      items.value = data.items || []
      total.value = data.total || 0
      return data
    } catch (err) {
      error.value = err.response?.data?.detail || 'Ошибка обновления корзины'
      throw err
    } finally {
      loading.value = false
    }
  }

  const removeItem = async (productId) => {
    loading.value = true
    error.value = null
    try {
      const data = await removeCartItem(productId)
      items.value = data.items || []
      total.value = data.total || 0
      return data
    } catch (err) {
      error.value = err.response?.data?.detail || 'Ошибка удаления из корзины'
      throw err
    } finally {
      loading.value = false
    }
  }

  const clearError = () => {
    error.value = null
  }

  return {
    items,
    total,
    loading,
    error,
    itemCount,
    fetchCart,
    addItem,
    setQuantity,
    removeItem,
    clearError,
  }
})