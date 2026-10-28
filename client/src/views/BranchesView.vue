<script setup>
import { ref, onBeforeMount } from 'vue'
import axios from 'axios'

const branches = ref([])
onBeforeMount(async () => {
  const res = await axios.get('/api/branches/')
  branches.value = res.data
})
</script>

<template>
  <div>
    <h2>Филиалы</h2>
    <ul class="list-group">
      <li v-for="b in branches" :key="b.id" class="list-group-item">{{ b.address }}</li>
    </ul>
  </div>
</template>
