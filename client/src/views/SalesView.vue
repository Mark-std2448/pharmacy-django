<script setup>
import { ref, onBeforeMount } from 'vue'
import axios from 'axios'

const sales = ref([])
onBeforeMount(async () => {
  const res = await axios.get('/api/sales/')
  sales.value = res.data
})
</script>

<template>
  <div>
    <h2>Чеки</h2>
    <ul class="list-group">
      <li v-for="s in sales" :key="s.id" class="list-group-item">Чек #{{ s.id }}</li>
    </ul>
  </div>
</template>
