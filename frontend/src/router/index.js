import { createRouter, createWebHistory } from 'vue-router'
import CatalogView from '../views/Catalog/CatalogView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'catalog',
      component: CatalogView
    },
    {
      path: '/product/:slug',
      name: 'product',
      component: () => import('../views/Product/ProductView.vue')
    }
  ]
})

export default router