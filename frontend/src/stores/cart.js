import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { getCart, addCartItem, updateCartItem, removeCartItem, mergeCart } from '../api/cart.js'
import { extractErrorMessage } from '../utils/errors.js'
import { getCartToken, setCartToken } from '../utils/storage.js'

export const useCartStore = defineStore('cart', () => {
  const items = ref([])
  const total = ref(0)
  const loading = ref(false)
  const error = ref(null)

  const itemCount = computed(() => items.value.reduce((sum, item) => sum + item.quantity, 0))

  const applyCart = (data) => {
    items.value = data.items || []
    total.value = data.total || 0
  }

  const fetchCart = async () => {
    loading.value = true
    error.value = null
    try {
      const data = await getCart()
      applyCart(data)
      return data
    } catch (err) {
      error.value = extractErrorMessage(err, 'Ошибка загрузки корзины')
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
      applyCart(data)
      return data
    } catch (err) {
      error.value = extractErrorMessage(err, 'Ошибка добавления в корзину')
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
      applyCart(data)
      return data
    } catch (err) {
      error.value = extractErrorMessage(err, 'Ошибка обновления корзины')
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
      applyCart(data)
      return data
    } catch (err) {
      error.value = extractErrorMessage(err, 'Ошибка удаления из корзины')
      throw err
    } finally {
      loading.value = false
    }
  }

  /**
   * Moves the guest cart (Redis, X-Cart-Token) into the authorised cart.
   * Called right after login/registration.
   */
  const mergeGuest = async () => {
    const guestToken = getCartToken()
    if (!guestToken) {
      return fetchCart()
    }
    loading.value = true
    error.value = null
    try {
      const data = await mergeCart(guestToken)
      applyCart(data)
      setCartToken(null)
      return data
    } catch (err) {
      error.value = extractErrorMessage(err, 'Не удалось перенести корзину')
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
    mergeGuest,
    clearError,
  }
})
