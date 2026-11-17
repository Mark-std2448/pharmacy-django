<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import useProfileStore from '@/stores/profileStore'

const profileStore = useProfileStore()
const router = useRouter()

const username = ref('')
const password = ref('')
const error = ref('')

async function onLoginClick() {
  error.value = ''
  try {
    await profileStore.login(username.value, password.value)
    await router.replace(profileStore.homePage)
  } catch {
    error.value = 'Не удалось войти. Проверьте логин и пароль.'
  }
}
</script>

<template>
  <div class="d-flex justify-content-center p-4">
    <form class="card p-4 shadow-sm" style="width: 360px" @submit.prevent="onLoginClick">
      <h1 class="page-title">Вход</h1>
      <div class="mb-3">
        <label class="form-label">Логин</label>
        <input v-model="username" required type="text" class="form-control" />
      </div>
      <div class="mb-3">
        <label class="form-label">Пароль</label>
        <input v-model="password" required type="password" class="form-control" />
      </div>
      <button class="btn btn-primary w-100">Войти</button>
      <p v-if="error" class="text-danger mt-2 mb-0">{{ error }}</p>
      <p class="mt-3 mb-0 text-center">
        <router-link to="/register">Зарегистрироваться</router-link>
      </p>
    </form>
  </div>
</template>