import apiClient from './client.js'

export const getOrders = async () => {
  const response = await apiClient.get('/orders')
  return response.data
}

export const getOrder = async (orderId) => {
  const response = await apiClient.get(`/orders/${orderId}`)
  return response.data
}

/**
 * Creates a payment session in PayTest API.
 * The order itself appears only after PayTest confirms the payment.
 */
export const startCheckout = async () => {
  const response = await apiClient.post('/orders/checkout')
  return response.data
}

export const getPaymentStatus = async (paymentId) => {
  const response = await apiClient.get(`/payments/${paymentId}`)
  return response.data
}
