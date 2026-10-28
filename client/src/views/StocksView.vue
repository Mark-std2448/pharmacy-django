<script setup>
import { ref, onBeforeMount } from 'vue'
import axios from 'axios'

const stocks = ref([])
onBeforeMount(async () => {
  const res = await axios.get('/api/stocks/')
  stocks.value = res.data
})
</script>

<template>
  <div>
    <h2>Остатки</h2>
    <ul class="list-group">
      <li v-for="s in stocks" :key="s.id" class="list-group-item">{{ s.medicine }} - {{ s.quantity }}</li>
    </ul>
  </div>
</template>
