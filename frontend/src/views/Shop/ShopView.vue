<script setup>
import { onMounted, ref, computed } from 'vue'
import { useRoute } from 'vue-router'
import { RouterLink } from 'vue-router'
import { getPublicShop } from '@/api/seller'
import { extractErrorMessage } from '@/utils/errors'

const route = useRoute()
const shop = ref(null)
const products = ref([])
const loading = ref(true)
const error = ref(null)

const stars = (rating) => {
  const rounded = Math.round(Number(rating) || 0)
  return '★'.repeat(rounded) + '☆'.repeat(Math.max(0, 5 - rounded))
}

const loadShop = async () => {
  loading.value = true
  error.value = null
  try {
    const data = await getPublicShop(route.params.slug)
    shop.value = data
    products.value = data.products || []
  } catch (err) {
    error.value = extractErrorMessage(err, 'Не удалось загрузить магазин')
  } finally {
    loading.value = false
  }
}

onMounted(loadShop)
</script>

<template>
  <div class="shop-page">
    <div v-if="loading" class="loading">Загрузка магазина...</div>

    <div v-else-if="error" class="error">{{ error }}</div>

    <div v-else-if="shop" class="shop-content">
      <div class="shop-header">
        <div class="shop-info">
          <h1>{{ shop.name }}</h1>
          <p class="shop-slug">{{ window.location.origin }}/shop/{{ shop.slug }}</p>
        </div>
        <RouterLink to="/" class="back-link">← Вернуться в каталог</RouterLink>
      </div>

      <p v-if="!products.length" class="empty">В этом магазине пока нет товаров.</p>

      <div v-else class="grid">
        <RouterLink
          v-for="product in products"
          :key="product.id"
          :to="`/product/${product.slug}`"
          class="card"
        >
          <div class="image-wrap">
            <img v-if="product.images?.length" :src="product.images[0]" :alt="product.name" />
            <span v-else class="placeholder">📦</span>
          </div>
          <div class="card-body">
            <p class="shop">{{ shop.name }}</p>
            <h3>{{ product.name }}</h3>
            <div class="rating">
              <span class="stars">{{ stars(product.rating_average) }}</span>
              <span class="rating-value">{{ Number(product.rating_average).toFixed(1) }}</span>
              <span class="reviews">({{ product.rating_count }})</span>
            </div>
            <p class="price">{{ product.price }} ₽</p>
          </div>
        </RouterLink>
      </div>
    </div>
  </div>
</template>

<style scoped>
.shop-page {
  padding: 24px;
  max-width: 1000px;
  margin: 0 auto;
}

.shop-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 24px;
  flex-wrap: wrap;
  gap: 16px;
}

.shop-info h1 {
  margin: 0 0 8px;
  font-size: 30px;
  font-weight: 700;
  color: #1d1d1f;
}

.shop-slug {
  margin: 0;
  color: #6e6e73;
  font-size: 14px;
  word-break: break-all;
}

.back-link {
  color: #0071e3;
  text-decoration: none;
  font-weight: 500;
}

.empty {
  text-align: center;
  padding: 40px 20px;
  color: #6e6e73;
}

.loading {
  text-align: center;
  padding: 40px;
  color: #6e6e73;
}

.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
  gap: 18px;
}

.card {
  background: #fff;
  border-radius: 14px;
  text-decoration: none;
  color: inherit;
  overflow: hidden;
  border: 1px solid #ececf0;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
  transition: transform 0.15s, box-shadow 0.15s;
}

.card:hover {
  transform: translateY(-2px);
  box-shadow: 0 10px 24px rgba(0, 0, 0, 0.08);
}

.image-wrap {
  height: 160px;
  background: #f5f5f7;
  display: grid;
  place-items: center;
  overflow: hidden;
}

.image-wrap img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.placeholder {
  font-size: 44px;
}

.card-body {
  padding: 14px;
}

.shop {
  margin: 0 0 4px;
  font-size: 12px;
  color: #6e6e73;
}

.card h3 {
  margin: 0 0 8px;
  font-size: 16px;
  color: #1d1d1f;
}

.rating {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: #6e6e73;
}

.stars {
  color: #f5a623;
  letter-spacing: 1px;
}

.rating-value {
  color: #1d1d1f;
  font-weight: 600;
}

.price {
  margin: 10px 0 0;
  color: #0071e3;
  font-size: 18px;
  font-weight: 700;
}

.error {
  color: #ff3b30;
  text-align: center;
  padding: 40px;
}
</style>