<script setup>
import { useAuthStore } from '@/stores/auth'
import { useRouter } from 'vue-router'
import { ref, computed } from 'vue'
import Button from '@/components/ui/Button.vue'
import Input from '@/components/ui/Input.vue'

const authStore = useAuthStore()
const router = useRouter()

const email = ref('')
const password = ref('')
const loading = ref(false)
const error = ref(null)

const redirect = computed(() => router.currentRoute.value.query.redirect || '/')

const handleLogin = async () => {
  error.value = null
  loading.value = true
  try {
    await authStore.login(email.value, password.value)
    router.push(redirect.value)
  } catch (err) {
    error.value = err.response?.data?.detail || 'Ошибка входа'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-card">
      <h1>Вход</h1>
      <p class="subtitle">Войдите в свой аккаунт</p>

      <Input v-model="email" label="Email" type="email" placeholder="email@example.com" />
      <Input v-model="password" label="Пароль" type="password" placeholder="••••••••" />

      <Button variant="primary" :loading="authStore.loading" fullWidth @click="handleLogin">
        Войти
      </Button>

      <p v-if="error" class="error">{{ error }}</p>

      <p class="switch">
        Нет аккаунта?
        <RouterLink :to="{ name: 'register' }" class="link">Зарегистрироваться</RouterLink>
      </p>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  min-height: calc(100vh - 60px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
}

.auth-card {
  max-width: 400px;
  width: 100%;
}

.auth-card h1 {
  margin: 0 0 8px 0;
  font-size: 28px;
  font-weight: 700;
  color: #1d1d1f;
}

.subtitle {
  margin: 0 0 24px 0;
  color: #6e6e73;
  font-size: 16px;
}

.error {
  margin: 12px 0 0 0;
  font-size: 14px;
  color: #ff3b30;
}

.switch {
  margin-top: 20px;
  font-size: 14px;
  text-align: center;
  color: #6e6e73;
}

.link {
  color: #0071e3;
  text-decoration: none;
  font-weight: 500;
}

.link:hover {
  text-decoration: underline;
}
</style>