import { createRouter, createWebHistory } from 'vue-router'

import { setUnauthorizedHandler } from '@/services/api'

import { authGuard, goToLogin } from './guard'
import { routes } from './routes'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
})

router.beforeEach(authGuard)
setUnauthorizedHandler(() => goToLogin(router))

export default router
