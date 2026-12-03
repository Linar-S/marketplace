<script setup>
import { RouterLink, RouterView, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useCartStore } from '@/stores/cart'
import { UNAUTHORIZED_EVENT } from '@/api/client'
import Button from '@/components/ui/Button.vue'
import { onMounted, onUnmounted } from 'vue'

const authStore = useAuthStore()
const cartStore = useCartStore()
const router = useRouter()

const handleUnauthorized = () => {
  authStore.logout()
  const current = router.currentRoute.value
  if (current.meta.requiresAuth) {
    router.replace({ name: 'login', query: { redirect: current.fullPath } })
  }
}

onMounted(async () => {
  window.addEventListener(UNAUTHORIZED_EVENT, handleUnauthorized)
  await authStore.ensureSession()
  if (authStore.isAuthenticated) {
    cartStore.fetchCart().catch(() => {})
  }
})

onUnmounted(() => {
  window.removeEventListener(UNAUTHORIZED_EVENT, handleUnauthorized)
})
</script>

<template>
  <header class="header">
    <div class="header-content">
      <RouterLink to="/" class="logo">🛍️ Marketplace</RouterLink>

      <nav class="nav">
        <RouterLink to="/" :class="{ active: $route.name === 'catalog' }">Каталог</RouterLink>
        <RouterLink to="/cart" :class="{ active: $route.name === 'cart' }">
          Корзина <span class="cart-badge">{{ cartStore.itemCount }}</span>
        </RouterLink>
        <RouterLink v-if="authStore.isAuthenticated" to="/profile" :class="{ active: $route.name === 'profile' }">Профиль</RouterLink>
        <RouterLink v-if="authStore.isAuthenticated" to="/orders" :class="{ active: $route.name === 'orders' }">Заказы</RouterLink>
        <RouterLink v-if="!authStore.isAuthenticated" to="/login">Войти</RouterLink>
        <RouterLink v-if="!authStore.isAuthenticated" to="/register">Регистрация</RouterLink>
        <Button v-if="authStore.isAuthenticated" variant="text" @click="authStore.logout" size="sm">Выйти</Button>
      </nav>
    </div>
  </header>

  <main class="main-content">
    <RouterView />
  </main>
</template>

<style>
body { margin: 0; font-family: system-ui, sans-serif; background: #f5f5f7; color: #1d1d1f; }
.header { background: #fff; border-bottom: 1px solid #e5e5e7; height: 60px; }
.header-content { max-width: 1100px; margin: 0 auto; padding: 0 24px; display: flex; justify-content: space-between; align-items: center; height: 100%; }
.logo { text-decoration: none; font-weight: 700; font-size: 20px; color: #1d1d1f; }
.nav { display: flex; gap: 16px; align-items: center; }
.nav a { text-decoration: none; color: #6e6e73; font-size: 14px; font-weight: 500; }
.nav a:hover { color: #1d1d1f; }
.nav a.active { color: #0071e3; }
.cart-badge { background: #e5e5e7; color: #1d1d1f; font-size: 11px; padding: 2px 8px; border-radius: 10px; margin-left: 6px; font-weight: 600; }
.main-content { max-width: 1100px; margin: 0 auto; padding: 24px; }
</style>
