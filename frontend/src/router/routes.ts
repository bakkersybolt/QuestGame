import type { RouteRecordRaw } from 'vue-router'

declare module 'vue-router' {
  interface RouteMeta {
    /** Help article of the screen, `<category>/<slug>` in `src/content/help/`; the **?** button opens it. */
    help?: string
    /** Development-only screen (design sandbox); not registered in a production build. */
    devOnly?: boolean
    /** Label of the link in the navigation (`App.vue`); without it the screen is not in the navigation. */
    nav?: string
    /** Where the link goes: `player` in the header bar, `admin` in the gear menu "Beheer". */
    navGroup?: 'player' | 'admin'
    /** Reachable without logging in (only the login screen); every other screen needs the session. */
    public?: boolean
  }
}

/**
 * Development-only screens: the design sandbox (`src/design/`, skill `design-system`). Registered only in
 * `npm run dev` (and tests); the documentation checks skip them.
 */
const devRoutes: RouteRecordRaw[] = import.meta.env.DEV
  ? [
      {
        path: '/_ontwerp',
        name: 'design',
        component: () => import('@/design/DesignIndex.vue'),
        meta: { devOnly: true },
      },
      {
        path: '/_ontwerp/:scherm',
        name: 'design-screen',
        component: () => import('@/design/DesignScreen.vue'),
        meta: { devOnly: true },
      },
    ]
  : []

/**
 * All routes. Separate from `index.ts` so tests (`mountView` in `src/test/helpers.ts`) can reuse them.
 * Each route except the 404 and the development-only screens has `meta.help` pointing to a help article;
 * `src/content/help/__tests__/docs.spec.ts` enforces this.
 */
export const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'home',
    component: () => import('@/views/AdventureView.vue'),
    meta: { help: 'aan-de-slag/welkom', nav: 'Avontuur', navGroup: 'player' },
  },
  {
    path: '/inloggen',
    name: 'login',
    component: () => import('@/views/LoginView.vue'),
    meta: { help: 'aan-de-slag/inloggen', public: true },
  },
  {
    path: '/speelveld',
    name: 'play-area',
    component: () => import('@/views/play-area/PlayAreaView.vue'),
    meta: { help: 'speelveld/speelveld', nav: 'Speelveld', navGroup: 'admin' },
  },
  {
    path: '/help',
    name: 'help',
    component: () => import('@/views/help/HelpView.vue'),
    meta: { help: 'aan-de-slag/welkom', nav: 'Help', navGroup: 'admin' },
  },
  {
    path: '/help/:category/:slug',
    name: 'help-article',
    component: () => import('@/views/help/HelpArticleView.vue'),
    meta: { help: 'aan-de-slag/welkom' },
  },
  {
    path: '/apparaten',
    name: 'devices',
    component: () => import('@/views/devices/DevicesView.vue'),
    meta: { help: 'apparaten/overzicht', nav: 'Apparaten', navGroup: 'admin' },
  },
  {
    path: '/apparaten/:deviceId',
    name: 'device',
    component: () => import('@/views/devices/DeviceDetailView.vue'),
    meta: { help: 'apparaten/apparaat' },
  },
  ...devRoutes,
]
