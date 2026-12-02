<script setup>
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <header class="header">
    <div class="header-content">
      <RouterLink to="/" class="logo">🛍️ Marketplace</RouterLink>
    </div>
  </header>

  <main class="main-content">
    <RouterView />
  </main>
</template>

<style>
body { margin: 0; font-family: system-ui, sans-serif; background: #f5f5f7; color: #1d1d1f; }
.header { background: #fff; border-bottom: 1px solid #e5e5e7; padding: 16px 0; }
.header-content { max-width: 1100px; margin: 0 auto; padding: 0 24px; display: flex; justify-content: space-between; align-items: center; }
.logo { text-decoration: none; font-weight: 700; font-size: 20px; color: #1d1d1f; }
.main-content { max-width: 1100px; margin: 0 auto; padding: 24px; }
</style>