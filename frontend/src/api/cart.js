import apiClient from './client.js'
import { ensureCartToken } from '../utils/storage.js'

const cartHeaders = () => ({ 'X-Cart-Token': ensureCartToken() })

export const getCart = async () => {
  const response = await apiClient.get('/cart', { headers: cartHeaders() })
  return response.data
}

export const addCartItem = async (productId, quantity) => {
  const response = await apiClient.post(
    '/cart/items',
    { product_id: productId, quantity },
    { headers: cartHeaders() },
  )
  return response.data
}

export const updateCartItem = async (productId, quantity) => {
  const response = await apiClient.patch(
    `/cart/items/${productId}`,
    { quantity },
    { headers: cartHeaders() },
  )
  return response.data
}

export const removeCartItem = async (productId) => {
  const response = await apiClient.delete(`/cart/items/${productId}`, { headers: cartHeaders() })
  return response.data
}

export const mergeCart = async (cartToken) => {
  const response = await apiClient.post('/cart/merge', null, {
    headers: { 'X-Cart-Token': cartToken },
  })
  return response.data
}
