<script setup>
import { ref, computed, onBeforeMount, watch } from 'vue'
import axios from 'axios'
import { storeToRefs } from 'pinia'
import useProfileStore from '@/stores/profileStore'
import ColumnFilters from '@/components/ColumnFilters.vue'
import Pagination from '@/components/Pagination.vue'

const { isSuperuser } = storeToRefs(useProfileStore())

const medicines = ref([])
const categories = ref([])
const manufacturers = ref([])
const filters = ref({})
const page = ref(1)
const total = ref(0)
const stats = ref(null)

const itemToAdd = ref({ name: '', category: null, manufacturer: null })
const itemToEdit = ref({})

const filterFields = computed(() => [
  { name: 'name__icontains', label: 'Название' },
  {
    name: 'category',
    label: 'Категория',
    options: Object.fromEntries(categories.value.map(c => [c.id, c.name])),
  },
  {
    name: 'manufacturer',
    label: 'Производитель',
    options: Object.fromEntries(manufacturers.value.map(m => [m.id, m.name])),
  },
])

async function fetchDictionaries() {
  const [catRes, manRes] = await Promise.all([
    axios.get('/api/categories/'),
    axios.get('/api/manufacturers/'),
  ])
  categories.value = catRes.data
  manufacturers.value = manRes.data
}

async function fetchItems(newPage = page.value) {
  page.value = newPage
  const params = { ...filters.value, page: newPage }
  const [list, summary] = await Promise.all([
    axios.get('/api/medicines/', { params }),
    axios.get('/api/medicines/stats/', { params }),
  ])
  medicines.value = list.data.results
  total.value = list.data.count
  stats.value = summary.data
}

async function onAdd() {
  await axios.post('/api/medicines/', { ...itemToAdd.value })
  itemToAdd.value = { name: '', category: null, manufacturer: null }
  await fetchItems(1)
}

function onEdit(item) {
  itemToEdit.value = {
    id: item.id,
    name: item.name,
    category: item.category,
    manufacturer: item.manufacturer,
  }
}

async function onUpdate() {
  await axios.put(`/api/medicines/${itemToEdit.value.id}/`, { ...itemToEdit.value })
  await fetchItems()
}

async function onRemove(item) {
  await axios.delete(`/api/medicines/${item.id}/`)
  if (medicines.value.length === 1 && page.value > 1) page.value--
  await fetchItems()
}

onBeforeMount(async () => {
  await Promise.all([fetchDictionaries(), fetchItems()])
})
watch(filters, () => fetchItems(1))
</script>

<template>
  <div>
    <h1 class="page-title">Препараты</h1>

    <div v-if="isSuperuser" class="card p-3 mb-4 shadow-sm">
      <h5 class="mb-3">Добавить препарат</h5>
      <form @submit.prevent="onAdd" class="row g-2">
        <div class="col-md-4">
          <input v-model="itemToAdd.name" class="form-control" placeholder="Название лекарства" required />
        </div>
        <div class="col-md-3">
          <select v-model="itemToAdd.category" class="form-select" required>
            <option :value="null" disabled>Категория</option>
            <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
          </select>
        </div>
        <div class="col-md-3">
          <select v-model="itemToAdd.manufacturer" class="form-select">
            <option :value="null">Без производителя</option>
            <option v-for="m in manufacturers" :key="m.id" :value="m.id">{{ m.name }}</option>
          </select>
        </div>
        <div class="col-md-2">
          <button class="btn btn-primary w-100">Добавить</button>
        </div>
      </form>
    </div>

    <ColumnFilters :fields="filterFields" :apply-filters="v => (filters = v)" />

    <div class="card shadow-sm">
      <div v-if="stats" class="card-header">
        Всего препаратов: <strong>{{ stats.total }}</strong> · Категорий:
        <strong>{{ stats.categories }}</strong> · Производителей:
        <strong>{{ stats.manufacturers }}</strong>
      </div>
      <div class="card-body">
        <div v-if="!medicines.length" class="text-center text-muted py-3">Препараты не найдены.</div>
        <div
          v-for="m in medicines"
          :key="m.id"
          class="d-flex justify-content-between align-items-center border-bottom py-2"
        >
          <div>
            <strong>{{ m.name }}</strong>
            <span v-if="m.category_name" class="badge bg-secondary ms-2">{{ m.category_name }}</span>
            <span v-if="m.manufacturer_name" class="badge bg-info text-dark ms-2">
              {{ m.manufacturer_name }}
            </span>
          </div>
          <div v-if="isSuperuser" class="btn-group">
            <button
              class="btn btn-outline-success btn-sm"
              @click="onEdit(m)"
              data-bs-toggle="modal"
              data-bs-target="#editMedModal"
            >
              Изменить
            </button>
            <button class="btn btn-outline-danger btn-sm" @click="onRemove(m)">Удалить</button>
          </div>
        </div>
      </div>
    </div>

    <Pagination :page="page" :total="total" @change="fetchItems" />

    <div v-if="isSuperuser" class="modal fade" id="editMedModal" tabindex="-1">
      <div class="modal-dialog">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">Редактировать препарат</h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
          </div>
          <div class="modal-body">
            <div class="mb-3">
              <label class="form-label">Название</label>
              <input v-model="itemToEdit.name" class="form-control" required />
            </div>
            <div class="mb-3">
              <label class="form-label">Категория</label>
              <select v-model="itemToEdit.category" class="form-select">
                <option :value="null">Без категории</option>
                <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
              </select>
            </div>
            <div>
              <label class="form-label">Производитель</label>
              <select v-model="itemToEdit.manufacturer" class="form-select">
                <option :value="null">Без производителя</option>
                <option v-for="man in manufacturers" :key="man.id" :value="man.id">
                  {{ man.name }}
                </option>
              </select>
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