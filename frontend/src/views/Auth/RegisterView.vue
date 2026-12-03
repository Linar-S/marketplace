<script setup>
import { useAuthStore } from '@/stores/auth'
import { useRoute, useRouter } from 'vue-router'
import { computed, ref } from 'vue'
import { extractErrorMessage } from '@/utils/errors'
import Button from '@/components/ui/Button.vue'
import Input from '@/components/ui/Input.vue'

const authStore = useAuthStore()
const route = useRoute()
const router = useRouter()

const email = ref('')
const password = ref('')
const fullName = ref('')
const error = ref(null)

const redirect = computed(() => route.query.redirect)

const handleRegister = async () => {
  error.value = null
  try {
    await authStore.register(email.value.trim(), password.value, fullName.value.trim())
    const target = redirect.value
    if (typeof target === 'string' && target.startsWith('/')) {
      router.replace(target)
    } else {
      router.replace({ name: 'catalog' })
    }
  } catch (err) {
    error.value = extractErrorMessage(err, 'Ошибка регистрации')
  }
}
</script>

<template>
  <div class="auth-page">
    <form class="auth-card" @submit.prevent="handleRegister">
      <h1>Регистрация</h1>
      <p class="subtitle">Создайте новый аккаунт</p>

      <Input
        v-model="fullName"
        label="Имя и фамилия"
        placeholder="Иван Иванов"
        autocomplete="name"
        required
      />
      <Input
        v-model="email"
        label="Email"
        type="email"
        placeholder="email@example.com"
        autocomplete="email"
        required
      />
      <Input
        v-model="password"
        label="Пароль"
        type="password"
        placeholder="Минимум 8 символов"
        autocomplete="new-password"
        required
      />

      <Button type="submit" variant="primary" :loading="authStore.loading" fullWidth>
        Зарегистрироваться
      </Button>

      <p v-if="error" class="error">{{ error }}</p>

      <p class="switch">
        Есть аккаунт?
        <RouterLink :to="{ name: 'login' }" class="link">Войти</RouterLink>
      </p>
    </form>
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
  display: flex;
  flex-direction: column;
  gap: 16px;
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
