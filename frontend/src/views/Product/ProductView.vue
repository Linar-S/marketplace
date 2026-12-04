<script setup>
import { useRoute, useRouter } from 'vue-router'
import { useCartStore } from '@/stores/cart'
import { onMounted, ref } from 'vue'
import { getProductBySlug } from '@/api/catalog'
import { extractErrorMessage } from '@/utils/errors'
import Button from '@/components/ui/Button.vue'
import Input from '@/components/ui/Input.vue'

const route = useRoute()
const router = useRouter()
const cartStore = useCartStore()
const product = ref(null)
const quantity = ref(1)
const loading = ref(true)
const addError = ref(null)

onMounted(async () => {
  try {
    const data = await getProductBySlug(route.params.slug)
    product.value = data
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
})

const addToCart = async () => {
  if (!product.value) return
  addError.value = null
  const stock = Number(product.value.stock) || 0
  // Default and minimum is exactly one item; never send 0 or more than stock.
  const amount = Math.max(1, Math.min(Math.trunc(Number(quantity.value) || 1), stock || 1))
  try {
    await cartStore.addItem(product.value.id, amount)
    router.push({ name: 'cart' })
  } catch (err) {
    addError.value = extractErrorMessage(err, 'Не удалось добавить товар в корзину')
  }
}
</script>

<template>
  <div class="product-page">
    <div v-if="loading" class="loading">Загрузка товара...</div>

    <div v-else-if="product" class="product-content">
      <RouterLink to="/" class="back-link">← Назад в каталог</RouterLink>

      <div class="product-grid">
        <div class="product-image">
          <div class="placeholder-img">📦</div>
        </div>

        <div class="product-details">
          <h1>{{ product.name }}</h1>
          <p class="product-description">{{ product.description || 'Описание отсутствует' }}</p>

          <div class="product-price">{{ product.price }} ₽</div>

          <div class="product-stock" :class="{ 'in-stock': product.stock > 0 }">
            {{ product.stock > 0 ? 'В наличии: ' + product.stock + ' шт.' : 'Нет в наличии' }}
          </div>

          <div class="quantity-selector">
            <Input
              v-model="quantity"
              type="number"
              min="1"
              :max="product.stock"
              size="md"
            />
          </div>

          <Button
            variant="primary"
            :disabled="product.stock === 0 || quantity < 1 || quantity > product.stock"
            :loading="cartStore.loading"
            fullWidth
            @click="addToCart"
          >
            В корзину
          </Button>

          <p v-if="product.stock === 0" class="out-of-stock">Товар закончился</p>
          <p v-if="addError" class="out-of-stock">{{ addError }}</p>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.product-page {
  padding: 24px;
}

.back-link {
  display: inline-block;
  margin-bottom: 16px;
  color: #0071e3;
  text-decoration: none;
  font-weight: 500;
}

.back-link:hover {
  text-decoration: underline;
}

.product-content {
  max-width: 800px;
}

.product-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 32px;
}

.product-image {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 300px;
  background: #f5f5f7;
  border-radius: 12px;
  border: 1px solid #e5e5e7;
}

.placeholder-img {
  font-size: 80px;
}

.product-details h1 {
  margin: 0 0 16px 0;
  font-size: 32px;
  font-weight: 700;
  color: #1d1d1f;
}

.product-description {
  margin: 0 0 20px 0;
  color: #6e6e73;
  line-height: 1.6;
}

.product-price {
  font-size: 28px;
  font-weight: 700;
  color: #0071e3;
  margin-bottom: 16px;
}

.product-stock {
  font-size: 16px;
  font-weight: 500;
  margin-bottom: 20px;
}

.product-stock.in-stock {
  color: #34c759;
}

.product-stock:not(.in-stock) {
  color: #ff3b30;
}

.quantity-selector {
  margin-bottom: 16px;
}

.out-of-stock {
  margin-top: 12px;
  color: #ff3b30;
  font-size: 14px;
}

.loading {
  padding: 40px;
  text-align: center;
  color: #6e6e73;
}

@media (max-width: 768px) {
  .product-grid {
    grid-template-columns: 1fr;
  }
}
</style>