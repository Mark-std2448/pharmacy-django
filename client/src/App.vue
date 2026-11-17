<script setup>
import NavBar from '@/components/NavBar.vue'
import useProfileStore from '@/stores/profileStore'
import { storeToRefs } from 'pinia'

const profileStore = useProfileStore()
const { isAuthenticated, userName } = storeToRefs(profileStore)
const publicPages = ['/', '/login', '/register']
</script>

<template>
  <NavBar />
  <main class="container pb-5">
    <router-view
      v-if="isAuthenticated || publicPages.includes($route.matched[0]?.path)"
      :key="userName"
    />
    <div v-else class="alert alert-light border">
      Для просмотра данных <router-link to="/login">войдите в приложение</router-link>.
    </div>
  </main>
</template>

<style>
body {
  --accent: #216747;
  --accent-hover: #194f36;
  --bs-link-color-rgb: 33, 103, 71;
  --bs-link-hover-color-rgb: 25, 79, 54;
  background-color: #f5f8f6;
}

.site-nav {
  background-color: #fff;
  border-bottom: 1px solid #dce8df;
}

.site-nav .navbar-brand {
  color: var(--accent);
  font-weight: 700;
}

.site-nav .nav-link.active,
.site-nav .dropdown-item.active {
  background-color: #e2f1e7;
  color: var(--accent);
  border-radius: 0.4rem;
}

.btn-primary,
.btn-outline-primary {
  --bs-btn-border-color: var(--accent);
  --bs-btn-hover-bg: var(--accent-hover);
  --bs-btn-hover-border-color: var(--accent-hover);
  --bs-btn-active-bg: var(--accent-hover);
  --bs-btn-active-border-color: var(--accent-hover);
}

.btn-primary {
  --bs-btn-bg: var(--accent);
}

.btn-outline-primary {
  --bs-btn-color: var(--accent);
}

.card {
  --bs-card-border-color: #dce8df;
  --bs-card-border-radius: 0.75rem;
  --bs-card-cap-bg: #f2f7f3;
}

.page-title {
  color: var(--accent-hover);
  font-size: 1.85rem;
  font-weight: 700;
  margin-bottom: 1rem;
}
</style>