<script setup>
import { ref, onBeforeMount, watch } from 'vue'
import axios from 'axios'
import { storeToRefs } from 'pinia'
import useProfileStore from '@/stores/profileStore'
import ColumnFilters from '@/components/ColumnFilters.vue'
import Pagination from '@/components/Pagination.vue'

const { isSuperuser } = storeToRefs(useProfileStore())

const filterFields = [{ name: 'name__icontains', label: 'Название' }]
const filters = ref({})
const page = ref(1)
const total = ref(0)
const stats = ref(null)

const categories = ref([])
const itemToAdd = ref({ name: '' })
const itemToEdit = ref({})

const addPictureRef = ref(null)
const addImageUrl = ref(null)
const editPictureRef = ref(null)
const editImageUrl = ref(null)
const activeImageUrl = ref(null)

function onAddPictureChange() {
  const file = addPictureRef.value?.files?.[0]
  addImageUrl.value = file ? URL.createObjectURL(file) : null
}

function onEditPictureChange() {
  const file = editPictureRef.value?.files?.[0]
  editImageUrl.value = file ? URL.createObjectURL(file) : null
}

async function fetchItems(newPage = page.value) {
  page.value = newPage
  const params = { ...filters.value, page: newPage }
  const [list, summary] = await Promise.all([
    axios.get('/api/categories/', { params }),
    axios.get('/api/categories/stats/', { params }),
  ])
  categories.value = list.data.results
  total.value = list.data.count
  stats.value = summary.data
}

async function onAdd() {
  const formData = new FormData()
  formData.set('name', itemToAdd.value.name)
  if (addPictureRef.value?.files?.[0]) {
    formData.append('picture', addPictureRef.value.files[0])
  }
  await axios.post('/api/categories/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  itemToAdd.value = { name: '' }
  if (addPictureRef.value) addPictureRef.value.value = ''
  addImageUrl.value = null
  await fetchItems(1)
}

function onEdit(item) {
  itemToEdit.value = { ...item }
  if (editPictureRef.value) editPictureRef.value.value = ''
  editImageUrl.value = null
}

async function onUpdate() {
  const formData = new FormData()
  formData.set('name', itemToEdit.value.name)
  if (editPictureRef.value?.files?.[0]) {
    formData.append('picture', editPictureRef.value.files[0])
  }
  await axios.put(`/api/categories/${itemToEdit.value.id}/`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  if (editPictureRef.value) editPictureRef.value.value = ''
  editImageUrl.value = null
  await fetchItems()
}

async function onRemove(item) {
  await axios.delete(`/api/categories/${item.id}/`)
  if (categories.value.length === 1 && page.value > 1) page.value--
  await fetchItems()
}

onBeforeMount(fetchItems)
watch(filters, () => fetchItems(1))
</script>

<template>
  <div>
    <h1 class="page-title">Категории препаратов</h1>

    <div v-if="isSuperuser" class="card p-3 mb-4 shadow-sm">
      <h5 class="mb-3">Добавить категорию</h5>
      <form @submit.prevent="onAdd" class="row g-2 align-items-end">
        <div class="col-md-5">
          <label class="form-label small text-muted mb-1">Название</label>
          <input v-model="itemToAdd.name" class="form-control" placeholder="Название категории" required />
        </div>
        <div class="col-md-5">
          <label class="form-label small text-muted mb-1">Изображение</label>
          <input
            ref="addPictureRef"
            type="file"
            accept="image/*"
            class="form-control"
            @change="onAddPictureChange"
          />
        </div>
        <div class="col-md-2">
          <button class="btn btn-primary w-100">Добавить</button>
        </div>
        <div v-if="addImageUrl" class="col-12 mt-2">
          <img
            :src="addImageUrl"
            class="img-thumbnail"
            style="max-height: 90px; cursor: pointer"
            alt="Превью"
            @click="activeImageUrl = addImageUrl"
            data-bs-toggle="modal"
            data-bs-target="#categoryImageModal"
          />
        </div>
      </form>
    </div>

    <ColumnFilters :fields="filterFields" :apply-filters="v => (filters = v)" />

    <div class="card shadow-sm">
      <div v-if="stats" class="card-header">
        Всего категорий: <strong>{{ stats.total }}</strong> · С изображением:
        <strong>{{ stats.with_picture }}</strong>
      </div>
      <div class="card-body">
        <div v-if="!categories.length" class="text-center text-muted py-3">Категории не найдены.</div>
        <div
          v-for="c in categories"
          :key="c.id"
          class="d-flex justify-content-between align-items-center border-bottom py-2 gap-3"
        >
          <div class="d-flex align-items-center gap-3">
            <img
              v-if="c.picture"
              :src="c.picture"
              class="img-thumbnail"
              style="width: 64px; height: 64px; object-fit: cover; cursor: pointer"
              :alt="c.name"
              @click="activeImageUrl = c.picture"
              data-bs-toggle="modal"
              data-bs-target="#categoryImageModal"
            />
            <strong>{{ c.name }}</strong>
          </div>
          <div v-if="isSuperuser" class="btn-group">
            <button
              class="btn btn-outline-success btn-sm"
              @click="onEdit(c)"
              data-bs-toggle="modal"
              data-bs-target="#editCatModal"
            >
              Изменить
            </button>
            <button class="btn btn-outline-danger btn-sm" @click="onRemove(c)">Удалить</button>
          </div>
        </div>
      </div>
    </div>

    <Pagination :page="page" :total="total" @change="fetchItems" />

    <div v-if="isSuperuser" class="modal fade" id="editCatModal" tabindex="-1">
      <div class="modal-dialog">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">Редактировать категорию</h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
          </div>
          <div class="modal-body">
            <div class="mb-3">
              <label class="form-label">Название</label>
              <input v-model="itemToEdit.name" class="form-control" required />
            </div>
            <div class="mb-3">
              <label class="form-label">Новое изображение</label>
              <input
                ref="editPictureRef"
                type="file"
                accept="image/*"
                class="form-control"
                @change="onEditPictureChange"
              />
            </div>
            <div v-if="editImageUrl || itemToEdit.picture">
              <img
                :src="editImageUrl || itemToEdit.picture"
                class="img-thumbnail"
                style="max-height: 100px; cursor: pointer"
                alt="Превью"
                @click="activeImageUrl = editImageUrl || itemToEdit.picture"
                data-bs-toggle="modal"
                data-bs-target="#categoryImageModal"
              />
            </div>
          </div>
          <div class="modal-footer">
            <button class="btn btn-secondary" data-bs-dismiss="modal">Отмена</button>
            <button class="btn btn-primary" data-bs-dismiss="modal" @click="onUpdate">Сохранить</button>
          </div>
        </div>
      </div>
    </div>

    <div class="modal fade" id="categoryImageModal" tabindex="-1">
      <div class="modal-dialog modal-dialog-centered modal-lg">
        <div class="modal-content bg-transparent border-0">
          <div class="modal-header border-0 pb-0">
            <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal"></button>
          </div>
          <div class="modal-body text-center p-0">
            <img
              :src="activeImageUrl"
              class="img-fluid rounded shadow"
              style="max-height: 80vh; object-fit: contain"
              alt="Изображение категории"
            />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>