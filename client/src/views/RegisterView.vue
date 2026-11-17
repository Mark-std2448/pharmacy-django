<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import useProfileStore from '@/stores/profileStore'

const profileStore = useProfileStore()
const router = useRouter()

const username = ref('')
const password = ref('')
const error = ref('')
const submitting = ref(false)

async function onRegisterClick() {
  if (submitting.value) return
  submitting.value = true
  error.value = ''
  try {
    await profileStore.register(username.value, password.value)
    await router.replace(profileStore.homePage)
  } catch (e) {
    const data = e.response?.data
    error.value = data?.username?.[0] || data?.password?.[0] || 'Не удалось зарегистрироваться.'
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="d-flex justify-content-center p-4">
    <form class="card p-4 shadow-sm" style="width: 360px" @submit.prevent="onRegisterClick">
      <h1 class="page-title">Регистрация</h1>
      <div class="mb-3">
        <label class="form-label">Логин</label>
        <input v-model="username" required type="text" maxlength="150" class="form-control" />
      </div>
      <div class="mb-3">
        <label class="form-label">Пароль</label>
        <input v-model="password" required type="password" class="form-control" />
      </div>
      <button class="btn btn-primary w-100" :disabled="submitting">Зарегистрироваться</button>
      <p v-if="error" class="text-danger mt-2 mb-0">{{ error }}</p>
      <p class="mt-3 mb-0 text-center">
        <router-link to="/login">Уже есть аккаунт? Войти</router-link>
      </p>
    </form>
  </div>
</template>