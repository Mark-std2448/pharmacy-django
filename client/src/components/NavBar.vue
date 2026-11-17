<script setup>
import useProfileStore from '@/stores/profileStore'
import { storeToRefs } from 'pinia'
import { useRouter } from 'vue-router'

const profileStore = useProfileStore()
const router = useRouter()
const { isAuthenticated, userName, role } = storeToRefs(profileStore)

const adminLinks = [
  { path: '/categories', label: 'Категории' },
  { path: '/manufacturers', label: 'Производители' },
  { path: '/medicines', label: 'Препараты' },
  { path: '/branches', label: 'Филиалы' },
  { path: '/stocks', label: 'Склад' },
  { path: '/sales', label: 'Чеки' },
  { path: '/sale-items', label: 'Позиции чеков' },
  { path: '/profiles', label: 'Профили' },
]

async function onLogoutButtonClick() {
  await profileStore.logout()
  await router.replace('/login')
}
</script>

<template>
  <nav class="navbar navbar-expand-lg site-nav mb-4">
    <div class="container">
      <router-link class="navbar-brand" to="/">Аптека</router-link>
      <button
        class="navbar-toggler"
        type="button"
        data-bs-toggle="collapse"
        data-bs-target="#navbarNav"
      >
        <span class="navbar-toggler-icon"></span>
      </button>

      <div class="collapse navbar-collapse justify-content-between" id="navbarNav">
        <ul class="navbar-nav">
          <li class="nav-item">
            <router-link class="nav-link" to="/">Главная</router-link>
          </li>

          <template v-if="isAuthenticated">
            <li v-if="role === 'admin'" class="nav-item dropdown">
              <button
                class="nav-link dropdown-toggle"
                type="button"
                data-bs-toggle="dropdown"
              >
                Управление
              </button>
              <ul class="dropdown-menu">
                <li v-for="link in adminLinks" :key="link.path">
                  <router-link class="dropdown-item" :to="link.path">
                    {{ link.label }}
                  </router-link>
                </li>
                <li><hr class="dropdown-divider" /></li>
                <li>
                  <a class="dropdown-item" href="/admin/" target="_blank">Админка Django</a>
                </li>
              </ul>
            </li>

            <template v-if="role === 'pharmacist'">
              <li class="nav-item">
                <router-link class="nav-link" to="/sales">Касса и чеки</router-link>
              </li>
              <li class="nav-item">
                <router-link class="nav-link" to="/stocks">Склад</router-link>
              </li>
              <li class="nav-item">
                <router-link class="nav-link" to="/medicines">Препараты</router-link>
              </li>
            </template>

            <template v-if="role === 'client'">
              <li class="nav-item">
                <router-link class="nav-link" to="/stocks">Наличие и цены</router-link>
              </li>
              <li class="nav-item">
                <router-link class="nav-link" to="/medicines">Препараты</router-link>
              </li>
              <li class="nav-item">
                <router-link class="nav-link" to="/branches">Филиалы</router-link>
              </li>
              <li class="nav-item">
                <router-link class="nav-link" to="/sales">Мои покупки</router-link>
              </li>
            </template>

            <li v-if="role !== 'admin'" class="nav-item">
              <router-link class="nav-link" to="/profiles">Мой профиль</router-link>
            </li>
            <li v-if="role !== 'client'" class="nav-item">
              <router-link class="nav-link" to="/totp">TOTP</router-link>
            </li>
          </template>
        </ul>

        <div class="d-flex align-items-center gap-3">
          <template v-if="isAuthenticated">
            <span class="navbar-text">
              Авторизован: <strong>{{ userName }}</strong>
            </span>
            <button class="btn btn-outline-danger btn-sm" @click="onLogoutButtonClick">
              Выйти
            </button>
          </template>
          <template v-else>
            <router-link class="btn btn-outline-primary btn-sm" to="/login">Войти</router-link>
          </template>
        </div>
      </div>
    </div>
  </nav>
</template>