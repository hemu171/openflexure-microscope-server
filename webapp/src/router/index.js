import { createRouter, createWebHashHistory } from "vue-router";

const router = createRouter({
  // Hash history keeps the route in the URL fragment (#/view), so a page refresh never
  // needs special handling on the server.
  history: createWebHashHistory(),
  routes: [
    {
      path: "/",
      redirect: "/view",
    },
  ],
});

export default router;
