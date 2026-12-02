import apiClient from './client'

export const getProducts = async (params) => {
  const response = await apiClient.get('/catalog/products', { params })
  return response.data
}

export const getProductBySlug = async (slug) => {
  const response = await apiClient.get(`/catalog/products/${slug}`)
  return response.data
}