import { createRouter, createWebHistory } from "vue-router"
import { useAuthStore } from "@/stores/auth"

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/",
      redirect: "/home",
    },
    {
      path: "/home",
      name: "home",
      component: () => import("../views/view-home.vue"),
    },
    {
      path: "/profile",
      name: "profile",
      component: () => import("../views/view-profile.vue"),
    },
    {
      path: "/login",
      name: "login",
      component: () => import("../views/login.vue"),
      meta: { guestOnly: true },
    },
    {
      path: "/lexique",
      name: "lexique",
      component: () => import("../views/view-lexique.vue"),
    },
    {
      path: "/lesson/:lessonId",
      name: "lesson",
      component: () => import("../views/view-lesson.vue"),
      // The lesson has its own close button: hiding the bottom menu leaves room for the video and buttons
      meta: { hideMenu: true },
    },
  ],
})

router.beforeEach(async (to) => {
  const authStore = useAuthStore()

  // On first navigation, ask the backend who is logged in (session cookie)
  if (!authStore.initialized) {
    await authStore.initializeAuth()
  }

  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    return { name: "login", query: { redirect: to.fullPath } }
  }

  if (to.meta.guestOnly && authStore.isAuthenticated) {
    return { name: "profile" }
  }
})

export default router
