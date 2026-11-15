import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import axios from 'axios'
import Cookies from 'js-cookie'

const useProfileStore = defineStore('profileStore', () => {
  const isAuthenticated = ref(false)
  const userName = ref(null)
  const userId = ref(null)
  const isSuperuser = ref(false)
  const role = ref(null)
  const pharmacyBranch = ref(null)
  const loaded = ref(false)

  const homePage = computed(() => {
    if (isSuperuser.value) return '/sales'
    if (role.value === 'pharmacist') return '/sales'
    return '/stocks'
  })

  async function fetchMe() {
    const r = await axios.get('/api/profile/me/')
    axios.defaults.headers.common['X-CSRFToken'] = Cookies.get('csrftoken')
    isAuthenticated.value = r.data.is_authenticated
    userName.value = r.data.is_authenticated ? r.data.username : null
    userId.value = r.data.is_authenticated ? r.data.id : null
    isSuperuser.value = r.data.is_authenticated ? r.data.is_superuser : false
    pharmacyBranch.value = r.data.is_authenticated ? r.data.pharmacy_branch : null

    if (!isAuthenticated.value) role.value = null
    else if (isSuperuser.value) role.value = 'admin'
    else if (r.data.role === 2) role.value = 'pharmacist'
    else role.value = 'client'

    loaded.value = true
  }

  async function login(username, password) {
    await axios.post('/api/profile/login/', { username, password })
    await fetchMe()
  }

  async function logout() {
    await axios.post('/api/profile/logout/')
    await fetchMe()
  }

  async function register(username, password) {
    await axios.post('/api/profile/register/', { username, password })
    await fetchMe()
  }

  return {
    isAuthenticated,
    userName,
    userId,
    isSuperuser,
    role,
    pharmacyBranch,
    loaded,
    homePage,
    fetchMe,
    login,
    register,
    logout,
  }
})

export default useProfileStore