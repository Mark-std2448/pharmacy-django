import { createRouter, createWebHistory } from 'vue-router'
import MainView from '@/views/MainView.vue'
import LoginView from '@/views/LoginView.vue'
import RegisterView from '@/views/RegisterView.vue'
import TOTPView from '@/views/TOTPView.vue'
import CategoriesView from '@/views/CategoriesView.vue'
import ManufacturersView from '@/views/ManufacturersView.vue'
import MedicinesView from '@/views/MedicinesView.vue'
import BranchesView from '@/views/BranchesView.vue'
import StocksView from '@/views/StocksView.vue'
import SalesView from '@/views/SalesView.vue'
import SaleItemsView from '@/views/SaleItemsView.vue'
import ProfilesView from '@/views/ProfilesView.vue'
import useProfileStore from '@/stores/profileStore'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  linkActiveClass: 'active',
  routes: [
    { path: '/', name: 'main', component: MainView },
    { path: '/login', name: 'login', component: LoginView },
    { path: '/register', name: 'register', component: RegisterView },
    { path: '/totp', name: 'totp', component: TOTPView, meta: { roles: ['admin', 'pharmacist'] } },
    { path: '/categories', name: 'categories', component: CategoriesView, meta: { roles: ['admin', 'pharmacist', 'client'] } },
    { path: '/manufacturers', name: 'manufacturers', component: ManufacturersView, meta: { roles: ['admin', 'pharmacist', 'client'] } },
    { path: '/medicines', name: 'medicines', component: MedicinesView, meta: { roles: ['admin', 'pharmacist', 'client'] } },
    { path: '/branches', name: 'branches', component: BranchesView, meta: { roles: ['admin', 'pharmacist', 'client'] } },
    { path: '/stocks', name: 'stocks', component: StocksView, meta: { roles: ['admin', 'pharmacist', 'client'] } },
    { path: '/sales', name: 'sales', component: SalesView, meta: { roles: ['admin', 'pharmacist', 'client'] } },
    { path: '/sale-items', name: 'sale-items', component: SaleItemsView, meta: { roles: ['admin'] } },
    { path: '/profiles', name: 'profiles', component: ProfilesView, meta: { roles: ['admin', 'pharmacist', 'client'] } },
  ],
})

router.beforeEach(async to => {
  const profile = useProfileStore()
  const allowedRoles = to.meta.roles
  if (!profile.loaded) {
    try {
      await profile.fetchMe()
    } catch {
      if (allowedRoles) return '/login'
    }
  }
  if (!allowedRoles) return
  if (!profile.isAuthenticated) return '/login'
  if (!allowedRoles.includes(profile.role)) return profile.homePage
})

export default router