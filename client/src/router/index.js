import { createRouter, createWebHistory } from 'vue-router'
import CategoriesView from '@/views/CategoriesView.vue'
import ManufacturersView from '@/views/ManufacturersView.vue'
import MedicinesView from '@/views/MedicinesView.vue'
import BranchesView from '@/views/BranchesView.vue'
import StocksView from '@/views/StocksView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', name: 'categories', component: CategoriesView },
    { path: '/manufacturers', name: 'manufacturers', component: ManufacturersView },
    { path: '/medicines', name: 'medicines', component: MedicinesView },
    { path: '/branches', name: 'branches', component: BranchesView },
    { path: '/stocks', name: 'stocks', component: StocksView },
  ],
})

export default router
