<script setup>
import { useAuthStore } from '@/stores/auth'
import { ref } from 'vue'
import Button from '@/components/ui/Button.vue'

const authStore = useAuthStore()

const handleLogout = () => {
  authStore.logout()
}
</script>

<template>
  <div class="profile-page">
    <div class="profile-card">
      <h1>Профиль</h1>

      <div v-if="authStore.user" class="user-info">
        <div class="user-avatar">{{ authStore.user.full_name.charAt(0) }}</div>
        <div>
          <h2>{{ authStore.user.full_name }}</h2>
          <p class="user-email">{{ authStore.user.email }}</p>
        </div>
      </div>

      <Button variant="outline" @click="handleLogout" fullWidth>
        Выйти
      </Button>
    </div>
  </div>
</template>

<style scoped>
.profile-page {
  min-height: calc(100vh - 60px);
  padding: 24px;
}

.profile-card {
  max-width: 500px;
}

.profile-card h1 {
  margin: 0 0 24px 0;
  font-size: 28px;
  font-weight: 700;
  color: #1d1d1f;
}

.user-info {
  display: flex;
  gap: 16px;
  margin-bottom: 32px;
}

.user-avatar {
  width: 64px;
  height: 64px;
  border-radius: 50%;
  background: #0071e3;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  font-weight: 700;
}

.user-info h2 {
  margin: 0 0 4px 0;
  font-size: 20px;
  font-weight: 600;
  color: #1d1d1f;
}

.user-email {
  margin: 0;
  color: #6e6e73;
}
</style>