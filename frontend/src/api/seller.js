import apiClient from './client.js'

export const getShop = async () => {
  const response = await apiClient.get('/seller/shop')
  return response.data
}

export const saveShop = async (name) => {
  const response = await apiClient.put('/seller/shop', { name })
  return response.data
}

export const getSellerProducts = async () => {
  const response = await apiClient.get('/seller/products')
  return response.data
}

export const createSellerProduct = async (data) => {
  const response = await apiClient.post('/seller/products', data)
  return response.data
}

export const updateSellerProduct = async (productId, data) => {
  const response = await apiClient.patch(`/seller/products/${productId}`, data)
  return response.data
}

export const getPromoCodes = async (productId) => {
  const response = await apiClient.get(`/seller/products/${productId}/promo-codes`)
  return response.data
}

export const createPromoCode = async (productId, data) => {
  const response = await apiClient.post(`/seller/products/${productId}/promo-codes`, data)
  return response.data
}

export const getPublicShop = async (slug) => {
  const response = await apiClient.get(`/seller/shop/public/${slug}`)
  return response.data
}
