import apiClient from './client.js'

export const getReviews = async (slug) => {
  const response = await apiClient.get(`/catalog/products/${slug}/reviews`)
  return response.data
}

export const createReview = async (slug, data) => {
  const response = await apiClient.post(`/catalog/products/${slug}/reviews`, data)
  return response.data
}
