<script setup>
import { useCartStore } from '@/stores/cart'
import { useOrdersStore } from '@/stores/orders'
import { useAuthStore } from '@/stores/auth'
import { useRouter } from 'vue-router'
import { onMounted, ref } from 'vue'
import { extractErrorMessage } from '@/utils/errors'
import Button from '@/components/ui/Button.vue'
import Card from '@/components/ui/Card.vue'
import Input from '@/components/ui/Input.vue'

const cartStore = useCartStore()
const ordersStore = useOrdersStore()
const authStore = useAuthStore()
const router = useRouter()
const checkoutError = ref(null)

onMounted(() => {
  cartStore.fetchCart().catch(() => {})
})

const changeQuantity = (item, quantity) => {
  const next = Number(quantity)
  if (!Number.isFinite(next) || next < 0) return
  cartStore.setQuantity(item.product_id, next).catch(() => {})
}

const goCatalog = () => router.push({ name: 'catalog' })

const checkout = async () => {
  if (!authStore.isAuthenticated) {
    router.push({ name: 'login', query: { redirect: '/cart' } })
    return
  }

  checkoutError.value = null
  try {
    const session = await ordersStore.startCheckout()
    if (!session?.checkout_url) {
      throw new Error('Сервис оплаты не вернул ссылку на оплату')
    }
    window.location.assign(session.checkout_url)
  } catch (err) {
    checkoutError.value = extractErrorMessage(err, 'Не удалось перейти к оплате')
  }
}
</script>

<template>
  <div class="cart-page">
    <div class="cart-header">
      <h1>Корзина</h1>
      <p class="subtitle">Ваши товары</p>
    </div>

    <div v-if="cartStore.loading && cartStore.items.length === 0" class="loading">Загрузка корзины...</div>

    <div v-else-if="cartStore.items.length === 0" class="empty-cart">
      <p>Корзина пуста</p>
      <p v-if="cartStore.error" class="error">{{ cartStore.error }}</p>
      <Button variant="outline" @click="goCatalog">Перейти в каталог</Button>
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
            <Button variant="outline" size="sm" @click="changeQuantity(item, item.quantity - 1)">
              −
            </Button>
            <Input
              :model-value="item.quantity"
              type="number"
              min="1"
              max="999"
              size="sm"
              class="quantity-input"
              @update:model-value="changeQuantity(item, $event)"
            />
            <Button variant="outline" size="sm" @click="changeQuantity(item, item.quantity + 1)">
              +
            </Button>
            <Button variant="text" size="sm" class="remove-btn" @click="cartStore.removeItem(item.product_id)">
              Удалить
            </Button>
          </div>
          <div class="item-price">
            {{ item.price }} ₽ × {{ item.quantity }} = {{ item.line_total }} ₽
          </div>
        </Card>
      </div>

      <div class="cart-summary">
        <h3>Итого: {{ cartStore.total }} ₽</h3>
        <p v-if="checkoutError" class="error">{{ checkoutError }}</p>
        <Button
          variant="primary"
          :disabled="cartStore.itemCount === 0"
          :loading="ordersStore.loading"
          fullWidth
          @click="checkout"
        >
          Оформить заказ
        </Button>
        <p v-if="!authStore.isAuthenticated" class="hint">
          Для оформления заказа нужно войти в аккаунт — корзина сохранится.
        </p>
        <p v-else class="hint">
          После нажатия откроется защищённая страница PayTest API. Заказ появится
          в «Моих заказах» только после подтверждения оплаты.
        </p>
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

.loading {
  padding: 40px;
  text-align: center;
  color: #6e6e73;
}

.empty-cart {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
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

.error {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #ff3b30;
}

.hint {
  margin: 12px 0 0 0;
  font-size: 13px;
  line-height: 1.5;
  color: #6e6e73;
}

@media (max-width: 768px) {
  .cart-content {
    grid-template-columns: 1fr;
  }
}
</style>
