<script setup>
import { ref, onBeforeMount } from 'vue'
import axios from 'axios'

const manufacturers = ref([])
const itemToAdd = ref({ name: '' })

async function fetchItems() {
  const res = await axios.get('/api/manufacturers/')
  manufacturers.value = res.data
}

async function onAdd() {
  await axios.post('/api/manufacturers/', { ...itemToAdd.value })
  itemToAdd.value = { name: '' }
  await fetchItems()
}

onBeforeMount(fetchItems)
</script>

<template>
  <div>
    <h2>Производители</h2>
    <form @submit.prevent="onAdd" class="d-flex gap-2 mb-3">
      <input v-model="itemToAdd.name" class="form-control" required />
      <button class="btn btn-primary">Добавить</button>
    </form>
    <ul class="list-group">
      <li v-for="m in manufacturers" :key="m.id" class="list-group-item">{{ m.name }}</li>
    </ul>
  </div>
</template>
