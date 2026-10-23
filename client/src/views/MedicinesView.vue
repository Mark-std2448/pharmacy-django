<script setup>
import { ref, onBeforeMount } from 'vue'
import axios from 'axios'

const medicines = ref([])
onBeforeMount(async () => {
  const res = await axios.get('/api/medicines/')
  medicines.value = res.data
})
</script>

<template>
  <div>
    <h2>Препараты</h2>
    <ul class="list-group">
      <li v-for="m in medicines" :key="m.id" class="list-group-item">{{ m.name }}</li>
    </ul>
  </div>
</template>
