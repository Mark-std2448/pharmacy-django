<script setup>
import { ref, onBeforeMount } from 'vue'
import axios from 'axios'

const items = ref([])
onBeforeMount(async () => {
  const res = await axios.get('/api/sale-items/')
  items.value = res.data
})
</script>

<template>
  <div>
    <h2>Позиции в чеках</h2>
    <ul class="list-group">
      <li v-for="i in items" :key="i.id" class="list-group-item">#{{ i.id }} - {{ i.quantity }}</li>
    </ul>
  </div>
</template>
