<script setup>
import axios from 'axios'
import { onBeforeMount, ref } from 'vue'
import useProfileStore from '@/stores/profileStore'

const profile = useProfileStore()
const saleStats = ref(null)
const stockStats = ref(null)
const lastSale = ref(null)
const loading = ref(false)

onBeforeMount(async () => {
  if (!profile.isAuthenticated) return
  loading.value = true
  try {
    if (profile.isSuperuser) {
      const [sRes, stRes] = await Promise.all([
        axios.get('/api/sales/stats/'),
        axios.get('/api/stocks/stats/'),
      ])
      saleStats.value = sRes.data
      stockStats.value = stRes.data
    } else if (profile.role === 'pharmacist') {
      const [sRes, stRes] = await Promise.all([
        axios.get('/api/sales/', { params: { page: 1 } }),
        axios.get('/api/stocks/stats/'),
      ])
      lastSale.value = sRes.data.results[0] || null
      stockStats.value = stRes.data
    } else {
      const sRes = await axios.get('/api/sales/', { params: { page: 1 } })
      lastSale.value = sRes.data.results[0] || null
    }
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div>
    <h1 class="page-title">Аптечная сеть</h1>

    <template v-if="profile.isAuthenticated">
      <div class="card shadow-sm mb-3">
        <div class="card-body">
          <p v-if="loading" class="mb-0">Загрузка...</p>

          <template v-else-if="profile.isSuperuser">
            <h2 class="h5">Сводка администратора</h2>
            <p v-if="saleStats" class="mb-1">
              Чеков: <strong>{{ saleStats.total }}</strong> · Выручка:
              <strong>{{ Number(saleStats.total_revenue).toFixed(2) }} ₽</strong>
            </p>
            <p v-if="stockStats" class="mb-0">
              Позиций на складе: <strong>{{ stockStats.total }}</strong> · Нет в наличии:
              <strong>{{ stockStats.out_of_stock }}</strong>
            </p>
          </template>

          <template v-else-if="profile.role === 'pharmacist'">
            <h2 class="h5">Рабочее место фармацевта</h2>
            <p v-if="stockStats" class="mb-1">
              Позиций на складах: <strong>{{ stockStats.total }}</strong> · Закончились:
              <strong>{{ stockStats.out_of_stock }}</strong>
            </p>
            <p v-if="lastSale" class="mb-0">
              Последний оформленный чек: №{{ lastSale.id }} на сумму
              <strong>{{ Number(lastSale.total_price).toFixed(2) }} ₽</strong>
            </p>
            <p v-else class="mb-0 text-muted">Вы ещё не оформляли чеков.</p>
          </template>

          <template v-else>
            <h2 class="h5">Личный кабинет клиента</h2>
            <p v-if="lastSale" class="mb-0">
              Последняя покупка: чек №{{ lastSale.id }} на сумму
              <strong>{{ Number(lastSale.total_price).toFixed(2) }} ₽</strong>
            </p>
            <p v-else class="mb-0 text-muted">У вас пока нет покупок.</p>
          </template>
        </div>
      </div>

      <div class="d-flex flex-wrap gap-2">
        <router-link class="btn btn-primary" :to="profile.homePage">
          {{ profile.role === 'client' ? 'Посмотреть наличие и цены' : 'Перейти к чекам' }}
        </router-link>
        <router-link v-if="profile.role !== 'client'" class="btn btn-outline-primary" to="/stocks">
          Управление складом
        </router-link>
      </div>
    </template>

    <div v-else class="card p-4 shadow-sm">
      <p class="mb-3">Войдите или зарегистрируйтесь для работы с информационной системой аптеки.</p>
      <div class="d-flex gap-2">
        <router-link class="btn btn-primary" to="/login">Войти</router-link>
        <router-link class="btn btn-outline-primary" to="/register">Регистрация</router-link>
      </div>
    </div>
  </div>
</template>