<script setup>
import { onBeforeMount } from 'vue'
import axios from 'axios'
import Cookies from 'js-cookie'

onBeforeMount(() => {
  axios.defaults.headers.common['X-CSRFToken'] = Cookies.get('csrftoken')
})
</script>

<template>
  <nav class="navbar navbar-expand-lg navbar-light bg-light mb-4">
    <div class="container">
      <router-link class="navbar-brand" to="/">Аптека</router-link>
      <ul class="navbar-nav">
        <li class="nav-item"><router-link class="nav-link" to="/">Категории</router-link></li>
      </ul>
    </div>
  </nav>
  <main class="container"><router-view /></main>
</template>
