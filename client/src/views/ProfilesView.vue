<script setup>
import { ref, onBeforeMount, watch } from 'vue'
import axios from 'axios'
import { storeToRefs } from 'pinia'
import useProfileStore from '@/stores/profileStore'
import ColumnFilters from '@/components/ColumnFilters.vue'
import Pagination from '@/components/Pagination.vue'
import UserFilter from '@/components/UserFilter.vue'

const { isSuperuser, userName } = storeToRefs(useProfileStore())

const roleLabels = {
  0: 'Не определено',
  1: 'Клиент',
  2: 'Фармацевт',
  3: 'Администратор',
}

const filterFields = [
  { name: 'user__username__icontains', label: 'Логин' },
  { name: 'role', label: 'Роль', options: roleLabels },
  { name: 'phone__icontains', label: 'Телефон' },
]

const profiles = ref([])
const branches = ref([])
const filters = ref({})
const selectedUser = ref('')
const page = ref(1)
const total = ref(0)
const stats = ref(null)
const itemToEdit = ref({})

async function fetchItems(newPage = page.value) {
  page.value = newPage
  const params = { ...filters.value, user: selectedUser.value, page: newPage }
  const [list, summary] = await Promise.all([
    axios.get('/api/profiles/', { params }),
    isSuperuser.value ? axios.get('/api/profiles/stats/', { params }) : Promise.resolve(null),
  ])
  profiles.value = list.data.results
  total.value = list.data.count
  stats.value = summary?.data || null
}

function onEdit(p) {
  itemToEdit.value = {
    id: p.id,
    user: p.user,
    role: p.role,
    phone: p.phone || '',
    pharmacy_branch: p.pharmacy_branch,
  }
}

async function onUpdate() {
  await axios.put(`/api/profiles/${itemToEdit.value.id}/`, { ...itemToEdit.value })
  await fetchItems()
}

onBeforeMount(async () => {
  await Promise.all([
    fetchItems(),
    isSuperuser.value
      ? axios.get('/api/branches/').then(r => (branches.value = r.data))
      : Promise.resolve(),
  ])
})
watch([selectedUser, filters], () => fetchItems(1))
</script>

<template>
  <div>
    <h1 class="page-title">{{ isSuperuser ? 'Профили пользователей' : 'Мой профиль' }}</h1>

    <UserFilter v-if="isSuperuser" v-model="selectedUser" />
    <ColumnFilters v-if="isSuperuser" :fields="filterFields" :apply-filters="v => (filters = v)" />

    <p v-if="stats" class="text-muted">
      Всего: <strong>{{ stats.total }}</strong> · Клиентов:
      <strong>{{ stats.clients }}</strong> · Фармацевтов:
      <strong>{{ stats.pharmacists }}</strong> · Администраторов:
      <strong>{{ stats.admins }}</strong>
    </p>

    <div v-for="p in profiles" :key="p.id" class="card p-3 mb-3 shadow-sm">
      <div v-if="isSuperuser" class="d-flex justify-content-between align-items-center">
        <div>
          <strong>{{ p.user_details?.username || `Пользователь #${p.user}` }}</strong>
          <span class="badge bg-secondary ms-2">{{ roleLabels[p.role] || p.role }}</span>
          <div class="text-muted small">
            Телефон: {{ p.phone || 'Не указан' }}
            <span v-if="p.branch_address">
              · Филиал: {{ p.branch_name ? `${p.branch_name} (${p.branch_address})` : p.branch_address }}
            </span>
          </div>
        </div>
        <button
          class="btn btn-outline-success btn-sm"
          @click="onEdit(p)"
          data-bs-toggle="modal"
          data-bs-target="#editProfileModal"
        >
          Изменить
        </button>
      </div>

      <dl v-else class="row mb-0">
        <dt class="col-sm-4">Логин</dt>
        <dd class="col-sm-8">{{ userName }}</dd>
        <dt class="col-sm-4">Роль</dt>
        <dd class="col-sm-8">{{ roleLabels[p.role] || p.role }}</dd>
        <dt class="col-sm-4">Телефон</dt>
        <dd class="col-sm-8">{{ p.phone || 'Не указан' }}</dd>
        <dt class="col-sm-4">Email</dt>
        <dd class="col-sm-8">{{ p.email || 'Не указан' }}</dd>
        <dt class="col-sm-4">Филиал</dt>
        <dd class="col-sm-8">{{ p.branch_address || 'Не привязан' }}</dd>
        <dt class="col-sm-4">Дата регистрации</dt>
        <dd class="col-sm-8 mb-0">
          {{ p.date_joined ? new Date(p.date_joined).toLocaleDateString('ru-RU') : '—' }}
        </dd>
      </dl>
    </div>

    <Pagination v-if="isSuperuser" :page="page" :total="total" @change="fetchItems" />

    <div v-if="isSuperuser" class="modal fade" id="editProfileModal" tabindex="-1">
      <div class="modal-dialog">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">Редактировать профиль</h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
          </div>
          <div class="modal-body">
            <div class="mb-3">
              <label class="form-label">Роль</label>
              <select v-model="itemToEdit.role" class="form-select">
                <option v-for="(label, val) in roleLabels" :key="val" :value="Number(val)">
                  {{ label }}
                </option>
              </select>
            </div>
            <div class="mb-3">
              <label class="form-label">Телефон</label>
              <input v-model="itemToEdit.phone" class="form-control" />
            </div>
            <div>
              <label class="form-label">Филиал</label>
              <select v-model="itemToEdit.pharmacy_branch" class="form-select">
                <option :value="null">Не привязан</option>
                <option v-for="b in branches" :key="b.id" :value="b.id">
                  {{ b.name ? `${b.name} (${b.address})` : b.address }}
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