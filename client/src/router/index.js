import { createRouter, createWebHistory } from 'vue-router'
import CategoriesView from '@/views/CategoriesView.vue'
import ManufacturersView from '@/views/ManufacturersView.vue'
import MedicinesView from '@/views/MedicinesView.vue'
import BranchesView from '@/views/BranchesView.vue'
import StocksView from '@/views/StocksView.vue'
import SalesView from '@/views/SalesView.vue'
import SaleItemsView from '@/views/SaleItemsView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', name: 'categories', component: CategoriesView },
    { path: '/manufacturers', name: 'manufacturers', component: ManufacturersView },
    { path: '/medicines', name: 'medicines', component: MedicinesView },
    { path: '/branches', name: 'branches', component: BranchesView },
    { path: '/stocks', name: 'stocks', component: StocksView },
    { path: '/sales', name: 'sales', component: SalesView },
    { path: '/sale-items', name: 'sale-items', component: SaleItemsView },
  ],
})

export default router
