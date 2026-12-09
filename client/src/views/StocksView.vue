<script setup>
import { ref, computed, onBeforeMount, watch } from 'vue'
import axios from 'axios'
import { storeToRefs } from 'pinia'
import useProfileStore from '@/stores/profileStore'
import ColumnFilters from '@/components/ColumnFilters.vue'
import Pagination from '@/components/Pagination.vue'

const { isSuperuser, role } = storeToRefs(useProfileStore())
const canEdit = computed(() => isSuperuser.value || role.value === 'pharmacist')

const stocks = ref([])
const medicines = ref([])
const branches = ref([])
const filters = ref({})
const page = ref(1)
const total = ref(0)
const stats = ref(null)

const itemToAdd = ref({ medicine: null, pharmacy_branch: null, quantity: 0, price: '0.00' })
const itemToEdit = ref({})

const filterFields = computed(() => [
  { name: 'medicine__name__icontains', label: 'Препарат' },
  {
    name: 'pharmacy_branch',
    label: 'Филиал',
    options: Object.fromEntries(
      branches.value.map(b => [b.id, b.name ? `${b.name} (${b.address})` : b.address])
    ),
  },
  { name: 'quantity', label: 'Количество', type: 'number' },
  { name: 'price', label: 'Цена, ₽', type: 'number', step: '0.01' },
])

async function fetchDictionaries() {
  const [mRes, bRes] = await Promise.all([
    isSuperuser.value ? axios.get('/api/medicines/') : Promise.resolve({ data: [] }),
    axios.get('/api/branches/'),
  ])
  medicines.value = mRes.data
  branches.value = bRes.data
}

async function fetchItems(newPage = page.value) {
  page.value = newPage
  const params = { ...filters.value, page: newPage }
  const [list, summary] = await Promise.all([
    axios.get('/api/stocks/', { params }),
    axios.get('/api/stocks/stats/', { params }),
  ])
  stocks.value = list.data.results
  total.value = list.data.count
  stats.value = summary.data
}

async function onAdd() {
  await axios.post('/api/stocks/', { ...itemToAdd.value })
  itemToAdd.value = { medicine: null, pharmacy_branch: null, quantity: 0, price: '0.00' }
  await fetchItems(1)
}

function onEdit(item) {
  itemToEdit.value = { ...item }
}

async function onUpdate() {
  const payload = isSuperuser.value
    ? {
        medicine: itemToEdit.value.medicine,
        pharmacy_branch: itemToEdit.value.pharmacy_branch,
        quantity: itemToEdit.value.quantity,
        price: itemToEdit.value.price,
      }
    : {
        quantity: itemToEdit.value.quantity,
        price: itemToEdit.value.price,
      }

  try {
    await axios.patch(`/api/stocks/${itemToEdit.value.id}/`, payload)
  } catch (err) {
    if (err.response?.status === 403) {
      window.alert(err.response.data.detail || 'Требуется подтверждение TOTP')
      return
    }
    throw err
  }
  await fetchItems()
}

async function onRemove(item) {
  await axios.delete(`/api/stocks/${item.id}/`)
  if (stocks.value.length === 1 && page.value > 1) page.value--
  await fetchItems()
}

onBeforeMount(async () => {
  await Promise.all([fetchDictionaries(), fetchItems()])
})
watch(filters, () => fetchItems(1))
</script>

<template>
  <div>
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
      <h1 class="page-title mb-0">{{ canEdit ? 'Остатки на складах' : 'Наличие и цены' }}</h1>
      <router-link v-if="canEdit" class="btn btn-outline-secondary btn-sm" to="/totp">
        Подтвердить TOTP для редактирования
      </router-link>
    </div>

    <div v-if="isSuperuser" class="card p-3 mb-4 shadow-sm">
      <h5 class="mb-3">Добавить позицию на склад</h5>
      <form @submit.prevent="onAdd" class="row g-2">
        <div class="col-md-4">
          <select v-model="itemToAdd.medicine" class="form-select" required>
            <option :value="null" disabled>Выберите препарат</option>
            <option v-for="m in medicines" :key="m.id" :value="m.id">{{ m.name }}</option>
          </select>
        </div>
        <div class="col-md-4">
          <select v-model="itemToAdd.pharmacy_branch" class="form-select" required>
            <option :value="null" disabled>Филиал аптеки</option>
            <option v-for="b in branches" :key="b.id" :value="b.id">
              {{ b.name ? `${b.name} (${b.address})` : b.address }}
            </option>
          </select>
        </div>
        <div class="col-md-1">
          <input type="number" v-model="itemToAdd.quantity" class="form-control" placeholder="Шт" required />
        </div>
        <div class="col-md-2">
          <input
            type="number"
            step="0.01"
            v-model="itemToAdd.price"
            class="form-control"
            placeholder="Цена, ₽"
            required
          />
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
        <strong>{{ stats.total_quantity }}</strong> · Нет в наличии:
        <strong>{{ stats.out_of_stock }}</strong> · Средняя цена:
        <strong>
          {{ stats.average_price === null ? '—' : Number(stats.average_price).toFixed(2) + ' ₽' }}
        </strong>
      </div>
      <div class="card-body">
        <div v-if="!stocks.length" class="text-center text-muted py-3">Остатки не найдены.</div>
        <div
          v-for="s in stocks"
          :key="s.id"
          class="d-flex justify-content-between align-items-center border-bottom py-2"
        >
          <div>
            <strong>{{ s.medicine_name || `Препарат #${s.medicine}` }}</strong> —
            <strong>{{ s.price }} ₽</strong>
            <span class="badge ms-2" :class="s.quantity > 0 ? 'bg-success' : 'bg-danger'">
              {{ s.quantity }} шт.
            </span>
            <div class="text-muted small">
              {{ s.branch_name ? `${s.branch_name} — ` : '' }}{{ s.branch_address }}
            </div>
          </div>
          <div v-if="canEdit" class="btn-group">
            <button
              class="btn btn-outline-success btn-sm"
              @click="onEdit(s)"
              data-bs-toggle="modal"
              data-bs-target="#editStockModal"
            >
              Изменить
            </button>
            <button v-if="isSuperuser" class="btn btn-outline-danger btn-sm" @click="onRemove(s)">
              Удалить
            </button>
          </div>
        </div>
      </div>
    </div>

    <Pagination :page="page" :total="total" @change="fetchItems" />

    <div v-if="canEdit" class="modal fade" id="editStockModal" tabindex="-1">
      <div class="modal-dialog">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">Редактировать остаток</h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
          </div>
          <div class="modal-body">
            <div class="mb-3">
              <label class="form-label">Количество</label>
              <input type="number" v-model="itemToEdit.quantity" class="form-control" required />
            </div>
            <div>
              <label class="form-label">Цена, ₽</label>
              <input type="number" step="0.01" v-model="itemToEdit.price" class="form-control" required />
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