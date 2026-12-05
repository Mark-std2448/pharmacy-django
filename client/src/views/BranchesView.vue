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
  { name: 'address__icontains', label: 'Адрес' },
]
const filters = ref({})
const page = ref(1)
const total = ref(0)
const stats = ref(null)

const branches = ref([])
const itemToAdd = ref({ name: '', address: '' })
const itemToEdit = ref({})

async function fetchItems(newPage = page.value) {
  page.value = newPage
  const params = { ...filters.value, page: newPage }
  const [list, summary] = await Promise.all([
    axios.get('/api/branches/', { params }),
    axios.get('/api/branches/stats/', { params }),
  ])
  branches.value = list.data.results
  total.value = list.data.count
  stats.value = summary.data
}

async function onAdd() {
  await axios.post('/api/branches/', { ...itemToAdd.value })
  itemToAdd.value = { name: '', address: '' }
  await fetchItems(1)
}

function onEdit(item) {
  itemToEdit.value = { ...item }
}

async function onUpdate() {
  await axios.put(`/api/branches/${itemToEdit.value.id}/`, { ...itemToEdit.value })
  await fetchItems()
}

async function onRemove(item) {
  await axios.delete(`/api/branches/${item.id}/`)
  if (branches.value.length === 1 && page.value > 1) page.value--
  await fetchItems()
}

onBeforeMount(fetchItems)
watch(filters, () => fetchItems(1))
</script>

<template>
  <div>
    <h1 class="page-title">Филиалы аптечной сети</h1>

    <div v-if="isSuperuser" class="card p-3 mb-4 shadow-sm">
      <h5 class="mb-3">Новый филиал</h5>
      <form @submit.prevent="onAdd" class="row g-2">
        <div class="col-md-4">
          <input v-model="itemToAdd.name" class="form-control" placeholder="Название (Аптека №1)" />
        </div>
        <div class="col-md-6">
          <input v-model="itemToAdd.address" class="form-control" placeholder="Адрес филиала" required />
        </div>
        <div class="col-md-2">
          <button class="btn btn-primary w-100">Добавить</button>
        </div>
      </form>
    </div>

    <ColumnFilters :fields="filterFields" :apply-filters="v => (filters = v)" />

    <div class="card shadow-sm">
      <div v-if="stats" class="card-header">
        Всего филиалов: <strong>{{ stats.total }}</strong>
      </div>
      <div class="card-body">
        <div v-if="!branches.length" class="text-center text-muted py-3">Филиалы не найдены.</div>
        <div
          v-for="b in branches"
          :key="b.id"
          class="d-flex justify-content-between align-items-center border-bottom py-2"
        >
          <div>
            <strong>{{ b.name || `Филиал #${b.id}` }}</strong>
            <div class="text-muted small">{{ b.address }}</div>
          </div>
          <div v-if="isSuperuser" class="btn-group">
            <button
              class="btn btn-outline-success btn-sm"
              @click="onEdit(b)"
              data-bs-toggle="modal"
              data-bs-target="#editBranchModal"
            >
              Изменить
            </button>
            <button class="btn btn-outline-danger btn-sm" @click="onRemove(b)">Удалить</button>
          </div>
        </div>
      </div>
    </div>

    <Pagination :page="page" :total="total" @change="fetchItems" />

    <div v-if="isSuperuser" class="modal fade" id="editBranchModal" tabindex="-1">
      <div class="modal-dialog">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">Редактировать филиал</h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
          </div>
          <div class="modal-body">
            <div class="mb-3">
              <label class="form-label">Название</label>
              <input v-model="itemToEdit.name" class="form-control" />
            </div>
            <div>
              <label class="form-label">Адрес</label>
              <input v-model="itemToEdit.address" class="form-control" required />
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