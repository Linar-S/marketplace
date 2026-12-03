import apiClient from './client.js'

export const getOrders = async () => {
  const response = await apiClient.get('/orders')
  return response.data
}

export const getOrder = async (orderId) => {
  const response = await apiClient.get(`/orders/${orderId}`)
  return response.data
}

export const checkout = async () => {
  const response = await apiClient.post('/orders/checkout')
  return response.data
}
