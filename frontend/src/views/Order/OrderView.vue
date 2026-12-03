<script setup>
import { useOrdersStore } from '@/stores/orders'
import { useRoute, useRouter } from 'vue-router'
import { onMounted, ref, computed } from 'vue'
import { RouterLink } from 'vue-router'
import Card from '@/components/ui/Card.vue'
import Button from '@/components/ui/Button.vue'

const route = useRoute()
const router = useRouter()
const ordersStore = useOrdersStore()
const order = ref(null)

onMounted(() => {
  ordersStore.fetchOrder(route.params.id).then((data) => {
    order.value = data
  })
})

const goBack = () => router.back()
</script>

<template>
  <div class="order-page">
    <div class="order-header">
      <Button variant="text" @click="goBack">← Назад</Button>
      <h1>Заказ #{{ order?.id }}</h1>
    </div>

    <div v-if="!order" class="loading">Загрузка заказа...</div>

    <div v-else class="order-content">
      <div class="order-info">
        <div class="info-row">
          <span class="label">Статус:</span>
          <span class="status">{{ order.status }}</span>
        </div>
        <div class="info-row">
          <span class="label">Создан:</span>
          <span>{{ order.created_at }}</span>
        </div>
        <div class="info-row">
          <span class="label">1С статус:</span>
          <span>{{ order.onec_status }}</span>
        </div>
        <div class="info-row">
          <span class="label">Итого:</span>
          <span class="total">{{ order.total }} ₽</span>
        </div>
      </div>

      <Card title="Товары в заказе">
        <div class="order-items">
          <div v-for="item in order.items" :key="item.id" class="order-item">
            <span class="item-name">{{ item.product_name }}</span>
            <span class="item-qty">× {{ item.quantity }}</span>
            <span class="item-price">{{ item.price }} ₽</span>
          </div>
        </div>
      </Card>
    </div>
  </div>
</template>

<style scoped>
.order-page {
  padding: 24px;
}

.order-header {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 24px;
}

.order-header h1 {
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

.order-content {
  display: grid;
  grid-template-columns: 1fr 320px;
  gap: 24px;
}

.order-info {
  background: #fff;
  border-radius: 12px;
  border: 1px solid #e5e5e7;
  padding: 24px;
}

.info-row {
  display: flex;
  justify-content: space-between;
  padding: 12px 0;
  border-bottom: 1px solid #f5f5f7;
}

.info-row:last-child {
  border-bottom: none;
}

.label {
  color: #6e6e73;
}

.total {
  font-weight: 700;
  color: #0071e3;
}

.order-items {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.order-item {
  display: flex;
  justify-content: space-between;
  padding: 12px 0;
  border-bottom: 1px solid #f5f5f7;
}

.order-item:last-child {
  border-bottom: none;
}

.item-name {
  color: #1d1d1f;
}

.item-qty {
  color: #6e6e73;
}

.item-price {
  font-weight: 600;
  color: #0071e3;
}
</style>