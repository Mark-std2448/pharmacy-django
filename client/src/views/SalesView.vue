<script setup>
import { ref, computed, onBeforeMount, watch } from 'vue'
import axios from 'axios'
import { storeToRefs } from 'pinia'
import useProfileStore from '@/stores/profileStore'
import ColumnFilters from '@/components/ColumnFilters.vue'
import Pagination from '@/components/Pagination.vue'
import UserFilter from '@/components/UserFilter.vue'

const { isSuperuser, pharmacyBranch } = storeToRefs(useProfileStore())

const sales = ref([])
const branches = ref([])
const branchStocks = ref([])
const filters = ref({})
const selectedUser = ref('')
const page = ref(1)
const total = ref(0)
const stats = ref(null)

const selectedBranch = ref(null)
const selectedStockId = ref(null)
const currentQuantity = ref(1)
const cartItems = ref([])
const checkoutError = ref('')

const filterFields = computed(() => {
  const fields = [
    { name: 'id', label: 'Номер чека', type: 'number' },
    {
      name: 'pharmacy_branch',
      label: 'Филиал',
      options: Object.fromEntries(
        branches.value.map(b => [b.id, b.name ? `${b.name} (${b.address})` : b.address])
      ),
    },
    { name: 'sale_date', label: 'Дата', type: 'date' },
  ]
  if (isSuperuser.value) {
    fields.splice(1, 0, { name: 'user__username__icontains', label: 'Логин' })
  }
  return fields
})

const exportUrl = computed(() =>
  axios.getUri({
    url: '/api/sales/export/',
    params: { ...filters.value, user: selectedUser.value },
  })
)

const cartTotal = computed(() =>
  cartItems.value.reduce((sum, item) => sum + Number(item.price) * item.quantity, 0)
)

function applyFilters(values) {
  if (values.sale_date) {
    const start = new Date(values.sale_date + 'T00:00:00')
    const end = new Date(start)
    end.setDate(end.getDate() + 1)
    values.date__gte = start.toISOString()
    values.date__lt = end.toISOString()
    delete values.sale_date
  }
  filters.value = values
}

async function fetchBranches() {
  const r = await axios.get('/api/branches/')
  branches.value = r.data
  if (!selectedBranch.value) {
    selectedBranch.value = pharmacyBranch.value || branches.value[0]?.id || null
  }
}

async function fetchBranchStocks() {
  if (!selectedBranch.value) {
    branchStocks.value = []
    return
  }
  const r = await axios.get('/api/stocks/', {
    params: { pharmacy_branch: selectedBranch.value },
  })
  branchStocks.value = r.data.filter(s => s.quantity > 0)
  selectedStockId.value = null
}

async function fetchSales(newPage = page.value) {
  page.value = newPage
  const params = { ...filters.value, user: selectedUser.value, page: newPage }
  const [list, summary] = await Promise.all([
    axios.get('/api/sales/', { params }),
    axios.get('/api/sales/stats/', { params }),
  ])
  sales.value = list.data.results
  total.value = list.data.count
  stats.value = summary.data
}

function onAddToCart() {
  const stock = branchStocks.value.find(s => s.id === selectedStockId.value)
  if (!stock) return
  const existing = cartItems.value.find(i => i.medicine === stock.medicine)
  if (existing) {
    existing.quantity += Number(currentQuantity.value)
  } else {
    cartItems.value.push({
      medicine: stock.medicine,
      medicine_name: stock.medicine_name,
      price: stock.price,
      quantity: Number(currentQuantity.value),
    })
  }
  selectedStockId.value = null
  currentQuantity.value = 1
}

function onRemoveFromCart(index) {
  cartItems.value.splice(index, 1)
}

async function onFinishSale() {
  checkoutError.value = ''
  if (!selectedBranch.value || !cartItems.value.length) return
  try {
    await axios.post('/api/sales/checkout/', {
      pharmacy_branch: selectedBranch.value,
      items: cartItems.value.map(i => ({ medicine: i.medicine, quantity: i.quantity })),
    })
    cartItems.value = []
    await Promise.all([fetchSales(1), fetchBranchStocks()])
  } catch (err) {
    const data = err.response?.data
    checkoutError.value =
      data?.items || data?.pharmacy_branch || data?.detail || 'Не удалось оформить чек.'
  }
}

async function onRemoveSale(saleId) {
  await axios.delete(`/api/sales/${saleId}/`)
  if (sales.value.length === 1 && page.value > 1) page.value--
  await fetchSales()
}

watch(selectedBranch, () => {
  cartItems.value = []
  fetchBranchStocks()
})
watch([selectedUser, filters], () => fetchSales(1))

onBeforeMount(async () => {
  await fetchBranches()
  await Promise.all([fetchSales(), fetchBranchStocks()])
})
</script>

<template>
  <div>
    <h1 class="page-title">{{ isSuperuser ? 'Управление чеками' : 'Касса и мои чеки' }}</h1>

    <div class="card p-3 mb-4 shadow-sm">
      <h5 class="mb-3">Оформить чек</h5>
      <div class="row g-2 align-items-end mb-3">
        <div class="col-md-4">
          <label class="form-label small text-muted mb-1">Филиал аптеки</label>
          <select v-model="selectedBranch" class="form-select">
            <option v-for="b in branches" :key="b.id" :value="b.id">
              {{ b.name ? `${b.name} (${b.address})` : b.address }}
            </option>
          </select>
        </div>
        <div class="col-md-4">
          <label class="form-label small text-muted mb-1">Препарат в наличии</label>
          <select v-model="selectedStockId" class="form-select">
            <option :value="null" disabled>Выберите препарат...</option>
            <option v-for="s in branchStocks" :key="s.id" :value="s.id">
              {{ s.medicine_name }} — {{ s.price }} ₽ (остаток: {{ s.quantity }})
            </option>
          </select>
        </div>
        <div class="col-md-2">
          <label class="form-label small text-muted mb-1">Кол-во</label>
          <input type="number" min="1" v-model="currentQuantity" class="form-control" />
        </div>
        <div class="col-md-2">
          <button
            type="button"
            class="btn btn-outline-primary w-100"
            :disabled="!selectedStockId"
            @click="onAddToCart"
          >
            + В чек
          </button>
        </div>
      </div>

      <div v-if="cartItems.length">
        <ul class="list-group mb-2">
          <li
            v-for="(item, index) in cartItems"
            :key="item.medicine"
            class="list-group-item d-flex justify-content-between align-items-center"
          >
            <span>
              <strong>{{ item.medicine_name }}</strong> — {{ item.quantity }} шт. × {{ item.price }} ₽
            </span>
            <button class="btn btn-sm btn-outline-danger" @click="onRemoveFromCart(index)">
              Удалить
            </button>
          </li>
        </ul>
        <p v-if="checkoutError" class="text-danger mb-2">{{ checkoutError }}</p>
        <button class="btn btn-success w-100" @click="onFinishSale">
          Пробить чек на {{ cartTotal.toFixed(2) }} ₽
        </button>
      </div>
    </div>

    <UserFilter v-if="isSuperuser" v-model="selectedUser" />
    <ColumnFilters :fields="filterFields" :apply-filters="applyFilters" />
    <a v-if="isSuperuser" :href="exportUrl" class="btn btn-success mb-3">Скачать Excel</a>

    <div class="card shadow-sm">
      <div v-if="stats" class="card-header">
        Чеков: <strong>{{ stats.total }}</strong> · Продано упаковок:
        <strong>{{ stats.total_items }}</strong> · Выручка:
        <strong>{{ Number(stats.total_revenue).toFixed(2) }} ₽</strong> · Средний чек:
        <strong>
          {{ stats.average_total === null ? '—' : Number(stats.average_total).toFixed(2) + ' ₽' }}
        </strong>
      </div>
      <div class="card-body">
        <div v-if="!sales.length" class="text-center text-muted py-3">Чеков пока нет.</div>
        <div
          v-for="s in sales"
          :key="s.id"
          class="d-flex flex-wrap justify-content-between align-items-start border-bottom py-3 gap-2"
        >
          <div>
            <strong>Чек #{{ s.id }}</strong> —
            <strong>{{ Number(s.total_price).toFixed(2) }} ₽</strong>
            <span class="text-muted small ms-2">{{ new Date(s.date).toLocaleString('ru-RU') }}</span>
            <div class="text-muted small">
              Сотрудник/клиент: {{ s.username || `#${s.user}` }}
              <span v-if="s.branch_address">
                · {{ s.branch_name ? `${s.branch_name} (${s.branch_address})` : s.branch_address }}
              </span>
            </div>
            <ul v-if="s.sale_items?.length" class="mb-0 mt-1 small">
              <li v-for="item in s.sale_items" :key="item.id">
                {{ item.medicine_name }} × {{ item.quantity }} ({{ item.price }} ₽)
              </li>
            </ul>
          </div>
          <button
            v-if="isSuperuser"
            class="btn btn-outline-danger btn-sm"
            @click="onRemoveSale(s.id)"
          >
            Аннулировать
          </button>
        </div>
      </div>
    </div>

    <Pagination :page="page" :total="total" @change="fetchSales" />
  </div>
</template>