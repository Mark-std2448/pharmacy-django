<script setup>
import { ref, onBeforeMount, watch } from 'vue'
import axios from 'axios'
import { storeToRefs } from 'pinia'
import useProfileStore from '@/stores/profileStore'
import ColumnFilters from '@/components/ColumnFilters.vue'
import Pagination from '@/components/Pagination.vue'

const { isSuperuser } = storeToRefs(useProfileStore())

const filterFields = [
  { name: 'name__icontains', label: 'Название' },
  { name: 'country__icontains', label: 'Страна' },
]
const filters = ref({})
const page = ref(1)
const total = ref(0)
const stats = ref(null)

const manufacturers = ref([])
const itemToAdd = ref({ name: '', country: '' })
const itemToEdit = ref({})

async function fetchItems(newPage = page.value) {
  page.value = newPage
  const params = { ...filters.value, page: newPage }
  const [list, summary] = await Promise.all([
    axios.get('/api/manufacturers/', { params }),
    axios.get('/api/manufacturers/stats/', { params }),
  ])
  manufacturers.value = list.data.results
  total.value = list.data.count
  stats.value = summary.data
}

async function onAdd() {
  await axios.post('/api/manufacturers/', { ...itemToAdd.value })
  itemToAdd.value = { name: '', country: '' }
  await fetchItems(1)
}

function onEdit(item) {
  itemToEdit.value = { ...item }
}

async function onUpdate() {
  await axios.put(`/api/manufacturers/${itemToEdit.value.id}/`, { ...itemToEdit.value })
  await fetchItems()
}

async function onRemove(item) {
  await axios.delete(`/api/manufacturers/${item.id}/`)
  if (manufacturers.value.length === 1 && page.value > 1) page.value--
  await fetchItems()
}

onBeforeMount(fetchItems)
watch(filters, () => fetchItems(1))
</script>

<template>
  <div>
    <h1 class="page-title">Производители</h1>

    <div v-if="isSuperuser" class="card p-3 mb-4 shadow-sm">
      <h5 class="mb-3">Добавить производителя</h5>
      <form @submit.prevent="onAdd" class="row g-2">
        <div class="col-md-5">
          <input v-model="itemToAdd.name" class="form-control" placeholder="Название компании" required />
        </div>
        <div class="col-md-5">
          <input v-model="itemToAdd.country" class="form-control" placeholder="Страна" />
        </div>
        <div class="col-md-2">
          <button class="btn btn-primary w-100">Добавить</button>
        </div>
      </form>
    </div>

    <ColumnFilters :fields="filterFields" :apply-filters="v => (filters = v)" />

    <div class="card shadow-sm">
      <div v-if="stats" class="card-header">
        Всего производителей: <strong>{{ stats.total }}</strong> · Стран:
        <strong>{{ stats.countries }}</strong>
      </div>
      <div class="card-body">
        <div v-if="!manufacturers.length" class="text-center text-muted py-3">
          Производители не найдены.
        </div>
        <div
          v-for="m in manufacturers"
          :key="m.id"
          class="d-flex justify-content-between align-items-center border-bottom py-2"
        >
          <div>
            <strong>{{ m.name }}</strong>
            <span v-if="m.country" class="badge bg-light text-dark border ms-2">{{ m.country }}</span>
          </div>
          <div v-if="isSuperuser" class="btn-group">
            <button
              class="btn btn-outline-success btn-sm"
              @click="onEdit(m)"
              data-bs-toggle="modal"
              data-bs-target="#editManModal"
            >
              Изменить
            </button>
            <button class="btn btn-outline-danger btn-sm" @click="onRemove(m)">Удалить</button>
          </div>
        </div>
      </div>
    </div>

    <Pagination :page="page" :total="total" @change="fetchItems" />

    <div v-if="isSuperuser" class="modal fade" id="editManModal" tabindex="-1">
      <div class="modal-dialog">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">Редактировать производителя</h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
          </div>
          <div class="modal-body">
            <div class="mb-3">
              <label class="form-label">Название</label>
              <input v-model="itemToEdit.name" class="form-control" required />
            </div>
            <div>
              <label class="form-label">Страна</label>
              <input v-model="itemToEdit.country" class="form-control" />
            </div>
          </div>
          <div class="modal-footer">
            <button class="btn btn-secondary" data-bs-dismiss="modal">Отмена</button>
            <button class="btn btn-primary" data-bs-dismiss="modal" @click="onUpdate">Сохранить</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>