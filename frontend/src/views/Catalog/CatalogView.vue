<script setup>
import { ref, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import { getProducts } from '@/api/catalog'

const products = ref([])
const loading = ref(true)

onMounted(async () => {
  try {
    const data = await getProducts()
    products.value = data.items
  } catch (error) {
    console.error('Ошибка загрузки товаров:', error)
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div v-if="loading">Загрузка каталога...</div>
  <div v-else class="grid">
    <RouterLink v-for="product in products" :key="product.id" :to="`/product/${product.slug}`" class="card">
      <h3>{{ product.name }}</h3>
      <p class="price">{{ product.price }} ₽</p>
    </RouterLink>
  </div>
</template>

<style scoped>
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 16px; }
.card { background: #fff; padding: 16px; border-radius: 12px; text-decoration: none; color: inherit; box-shadow: 0 1px 3px rgba(0,0,0,.05); }
.price { color: #0071e3; font-weight: bold; }
</style>