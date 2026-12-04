<script setup>
import { useOrdersStore } from '@/stores/orders'
import { computed, onMounted } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import Card from '@/components/ui/Card.vue'
import Button from '@/components/ui/Button.vue'

const ordersStore = useOrdersStore()
const route = useRoute()
const router = useRouter()

const paymentReturned = computed(() => route.query.paid === '1')
const goCatalog = () => router.push({ name: 'catalog' })

onMounted(() => {
  ordersStore.fetchOrders().catch(() => {})
})
</script>

<template>
  <div class="orders-page">
    <div class="orders-header">
      <h1>Мои заказы</h1>
      <Button variant="outline" @click="ordersStore.fetchOrders">Обновить</Button>
    </div>

    <div v-if="paymentReturned" class="payment-banner">
      <strong>Оплата прошла успешно.</strong>
      Заказ создан после подтверждения PayTest API. Если его нет в списке ниже,
      нажмите «Обновить».
    </div>

    <div v-if="ordersStore.loading" class="loading">Загрузка...</div>

    <div v-else-if="ordersStore.orders.length === 0" class="empty">
      <p>Заказов пока нет</p>
      <p v-if="ordersStore.error" class="error">{{ ordersStore.error }}</p>
      <Button variant="outline" @click="goCatalog">Перейти в каталог</Button>
    </div>

    <div v-else class="orders-list">
      <Card
        v-for="order in ordersStore.orders"
        :key="order.id"
        :title="`Заказ #${order.id}`"
        :subtitle="`${order.created_at} • ${order.status}`"
      >
        <div class="order-total" slot="actions">
          {{ order.total }} ₽
        </div>
        <RouterLink :to="{ name: 'order', params: { id: order.id } }" class="view-link">
          Посмотреть детали →
        </RouterLink>
      </Card>
    </div>
  </div>
</template>

<style scoped>
.orders-page {
  padding: 24px;
}

.payment-banner {
  margin-bottom: 20px;
  padding: 14px 16px;
  border-radius: 10px;
  background: #ecfdf5;
  border: 1px solid #a7f3d0;
  color: #047857;
  font-size: 14px;
  line-height: 1.5;
}

.orders-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.orders-header h1 {
  margin: 0;
  font-size: 28px;
  font-weight: 700;
  color: #1d1d1f;
}

.loading {
  padding: 40px;
  text-align: center;
  color: #6e6e73;
}

.empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  text-align: center;
  color: #6e6e73;
}

.orders-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.order-total {
  font-weight: 700;
  color: #0071e3;
}

.view-link {
  display: inline-block;
  margin-top: 12px;
  color: #0071e3;
  text-decoration: none;
  font-weight: 500;
}

.view-link:hover {
  text-decoration: underline;
}
</style>