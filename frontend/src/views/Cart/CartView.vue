<script setup>
import { useCartStore } from '@/stores/cart'
import { ref, onMounted } from 'vue'
import Button from '@/components/ui/Button.vue'
import Card from '@/components/ui/Card.vue'
import Input from '@/components/ui/Input.vue'

const cartStore = useCartStore()
const cartToken = ref(localStorage.getItem('cart_token') || '')

const mergeCart = async () => {
  if (!cartToken.value) return
  try {
    await cartStore.fetchCart()
    localStorage.setItem('cart_token', cartToken.value)
  } catch (e) {
    console.error('Merge failed', e)
  }
}

onMounted(async () => {
  await cartStore.fetchCart()
})
</script>

<template>
  <div class="cart-page">
    <div class="cart-header">
      <h1>Корзина</h1>
      <p class="subtitle">Ваши товары</p>
    </div>

    <div v-if="cartStore.items.length === 0" class="empty-cart">
      <p>Корзина пуста</p>
      <Button variant="outline" :to="{ name: 'catalog' }">Перейти в каталог</Button>
    </div>

    <div v-else class="cart-content">
      <div class="cart-items">
        <Card
          v-for="item in cartStore.items"
          :key="item.product_id"
          :title="item.name"
          :subtitle="`Артикул: ${item.slug}`"
        >
          <div class="item-controls" slot="actions">
            <Button variant="outline" size="sm" @click="cartStore.setQuantity(item.product_id, item.quantity - 1)">
              −
            </Button>
            <Input
              v-model.number="item.quantity"
              type="number"
              min="1"
              max="999"
              size="sm"
              class="quantity-input"
            />
            <Button variant="outline" size="sm" @click="cartStore.setQuantity(item.product_id, item.quantity + 1)">
              +
            </Button>
            <Button variant="text" size="sm" class="remove-btn" @click="cartStore.removeItem(item.product_id)">
              Удалить
            </Button>
          </div>
          <div class="item-price">
            {{ item.price }} ₽ × {{ item.quantity }} = {{ (item.price * item.quantity) }} ₽
          </div>
        </Card>
      </div>

      <div class="cart-summary">
        <h3>Итого: {{ cartStore.total }} ₽</h3>
        <Button variant="primary" :disabled="cartStore.itemCount === 0" @click="checkout">
          Оформить заказ
        </Button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.cart-page {
  padding: 24px;
}

.cart-header h1 {
  margin: 0 0 8px 0;
  font-size: 28px;
  font-weight: 700;
  color: #1d1d1f;
}

.subtitle {
  margin: 0;
  color: #6e6e73;
}

.empty-cart {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  text-align: center;
  color: #6e6e73;
}

.cart-content {
  display: grid;
  grid-template-columns: 1fr 320px;
  gap: 24px;
}

.cart-items {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.item-controls {
  display: flex;
  align-items: center;
  gap: 8px;
}

.quantity-input {
  width: 60px;
  text-align: center;
}

.item-price {
  font-weight: 600;
  color: #1d1d1f;
}

.remove-btn {
  color: #ff3b30;
  margin-left: auto;
}

.cart-summary {
  background: #fff;
  border-radius: 12px;
  border: 1px solid #e5e5e7;
  padding: 24px;
  height: fit-content;
}

.cart-summary h3 {
  margin: 0 0 16px 0;
  font-size: 18px;
  font-weight: 700;
  color: #1d1d1f;
}

.checkout-btn {
  width: 100%;
}
</style>