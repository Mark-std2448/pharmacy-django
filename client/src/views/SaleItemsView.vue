<script setup>
import { ref, onBeforeMount, watch } from 'vue'
import axios from 'axios'
import ColumnFilters from '@/components/ColumnFilters.vue'
import Pagination from '@/components/Pagination.vue'
import UserFilter from '@/components/UserFilter.vue'

const filterFields = [
  { name: 'sale__id', label: 'Номер чека', type: 'number' },
  { name: 'medicine__name__icontains', label: 'Препарат' },
  { name: 'quantity', label: 'Количество', type: 'number' },
  { name: 'price', label: 'Цена, ₽', type: 'number', step: '0.01' },
]
const filters = ref({})
const selectedUser = ref('')
const page = ref(1)
const total = ref(0)
const stats = ref(null)

const items = ref([])
const sales = ref([])
const medicines = ref([])
const itemToAdd = ref({ sale: null, medicine: null, quantity: 1, price: '0.00' })
const itemToEdit = ref({})

async function fetchItems(newPage = page.value) {
  page.value = newPage
  const params = { ...filters.value, user: selectedUser.value, page: newPage }
  const [list, summary] = await Promise.all([
    axios.get('/api/sale-items/', { params }),
    axios.get('/api/sale-items/stats/', { params }),
  ])
  items.value = list.data.results
  total.value = list.data.count
  stats.value = summary.data
}

async function fetchDictionaries() {
  const [sRes, mRes] = await Promise.all([
    axios.get('/api/sales/'),
    axios.get('/api/medicines/'),
  ])
  sales.value = sRes.data
  medicines.value = mRes.data
}

async function onAdd() {
  await axios.post('/api/sale-items/', { ...itemToAdd.value })
  itemToAdd.value = { sale: null, medicine: null, quantity: 1, price: '0.00' }
  await fetchItems(1)
}

function onEdit(item) {
  itemToEdit.value = { ...item }
}

async function onUpdate() {
  await axios.put(`/api/sale-items/${itemToEdit.value.id}/`, {
    sale: itemToEdit.value.sale,
    medicine: itemToEdit.value.medicine,
    quantity: itemToEdit.value.quantity,
    price: itemToEdit.value.price,
  })
  await fetchItems()
}

async function onRemove(item) {
  await axios.delete(`/api/sale-items/${item.id}/`)
  if (items.value.length === 1 && page.value > 1) page.value--
  await fetchItems()
}

onBeforeMount(async () => {
  await Promise.all([fetchDictionaries(), fetchItems()])
})
watch([selectedUser, filters], () => fetchItems(1))
</script>

<template>
  <div>
    <h1 class="page-title">Позиции в чеках</h1>
    <UserFilter v-model="selectedUser" />

    <div class="card p-3 mb-4 shadow-sm">
      <h5 class="mb-3">Добавить позицию</h5>
      <form @submit.prevent="onAdd" class="row g-2">
        <div class="col-md-3">
          <select v-model="itemToAdd.sale" class="form-select" required>
            <option :value="null" disabled>Чек</option>
            <option v-for="s in sales" :key="s.id" :value="s.id">Чек #{{ s.id }}</option>
          </select>
        </div>
        <div class="col-md-4">
          <select v-model="itemToAdd.medicine" class="form-select" required>
            <option :value="null" disabled>Препарат</option>
            <option v-for="m in medicines" :key="m.id" :value="m.id">{{ m.name }}</option>
          </select>
        </div>
        <div class="col-md-2">
          <input type="number" min="1" v-model="itemToAdd.quantity" class="form-control" placeholder="Шт" required />
        </div>
        <div class="col-md-2">
          <input type="number" step="0.01" v-model="itemToAdd.price" class="form-control" placeholder="Цена" required />
        </div>
        <div class="col-md-1">
          <button class="btn btn-primary w-100">+</button>
        </div>
      </form>
    </div>

    <ColumnFilters :fields="filterFields" :apply-filters="v => (filters = v)" />

    <div class="card shadow-sm">
      <div v-if="stats" class="card-header">
        Позиций: <strong>{{ stats.total }}</strong> · Всего единиц:
        <strong>{{ stats.total_quantity }}</strong> · Сумма:
        <strong>{{ Number(stats.total_revenue).toFixed(2) }} ₽</strong>
      </div>
      <div class="card-body">
        <div v-if="!items.length" class="text-center text-muted py-3">Позиции не найдены.</div>
        <div
          v-for="item in items"
          :key="item.id"
          class="d-flex justify-content-between align-items-center border-bottom py-2"
        >
          <div>
            <strong>{{ item.medicine_name || `Препарат #${item.medicine}` }}</strong> —
            {{ item.quantity }} шт. по <strong>{{ item.price }} ₽</strong>
            <div class="text-muted small">Чек #{{ item.sale }}</div>
          </div>
          <div class="btn-group">
            <button
              class="btn btn-outline-success btn-sm"
              @click="onEdit(item)"
              data-bs-toggle="modal"
              data-bs-target="#editSaleItemModal"
            >
              Изменить
            </button>
            <button class="btn btn-outline-danger btn-sm" @click="onRemove(item)">Удалить</button>
          </div>
        </div>
      </div>
    </div>

    <Pagination :page="page" :total="total" @change="fetchItems" />

    <div class="modal fade" id="editSaleItemModal" tabindex="-1">
      <div class="modal-dialog">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">Редактировать позицию</h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
          </div>
          <div class="modal-body">
            <div class="mb-3">
              <label class="form-label">Количество</label>
              <input type="number" min="1" v-model="itemToEdit.quantity" class="form-control" />
            </div>
            <div>
              <label class="form-label">Цена, ₽</label>
              <input type="number" step="0.01" v-model="itemToEdit.price" class="form-control" />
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