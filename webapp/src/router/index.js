import { createRouter, createWebHashHistory } from "vue-router";

/**
 * This file defines the components routes by using vue-router.
 * Each route is associated with a component that will be rendered when the route is accessed.
 * The routes are defined in an array of objects, where each object represents a route and contains properties such as path, name, meta information, and the component to be rendered.
 * The router is used to navigate between the different tabs of the application.
 */

const routes = [
  {
    path: "/",
    redirect: "/view",
  },
  {
    path: "/view",
    name: "View",
    meta: { title: "View", icon: "view" },
    component: () => import("@/components/tabContentComponents/viewContent.vue"),
  },
  {
    path: "/control",
    name: "Control",
    meta: { title: "Control", icon: "control" },
    component: () => import("@/components/tabContentComponents/controlContent.vue"),
  },
  {
    path: "/slide-scan",
    name: "Slide Scan",
    meta: { title: "Slide Scan", icon: "slide-scan" },
    component: () => import("@/components/tabContentComponents/slideScanContent.vue"),
  },
  {
    path: "/gallery",
    name: "Gallery",
    meta: { title: "Gallery", icon: "gallery" },
    component: () => import("@/components/tabContentComponents/galleryContent.vue"),
  },
  {
    path: "/settings",
    name: "Settings",
    meta: { title: "Settings", icon: "settings" },
    component: () => import("@/components/tabContentComponents/settingsContent.vue"),
    // Redirect to the first tab by default when they click the main Settings icon
    redirect: "/settings/display",
    children: [
      {
        path: "display",
        component: () =>
          import("@/components/tabContentComponents/settingsComponents/displaySettings.vue"),
      },
      {
        path: "stage-control",
        component: () =>
          import("@/components/tabContentComponents/settingsComponents/stageControlSettings.vue"),
      },
      {
        path: "camera",
        component: () =>
          import("@/components/tabContentComponents/settingsComponents/cameraSettings.vue"),
      },
      {
        path: "stage",
        component: () =>
          import("@/components/tabContentComponents/settingsComponents/stageSettings.vue"),
      },
      {
        path: "mapping",
        component: () =>
          import("@/components/tabContentComponents/settingsComponents/CSMSettings.vue"),
      },
      {
        path: "tour",
        component: () => import("@/components/tabContentComponents/tourComponents/tourControl.vue"),
      },
    ],
  },
  {
    path: "/logging",
    name: "Logging",
    meta: { title: "Logging", icon: "logging" },
    component: () => import("@/components/tabContentComponents/loggingContent.vue"),
  },
  {
    path: "/about",
    name: "About",
    meta: { title: "About", icon: "about" },
    component: () => import("@/components/tabContentComponents/aboutContent.vue"),
  },
  {
    path: "/power",
    name: "Power",
    meta: { title: "Power", icon: "power" },
    component: () => import("@/components/tabContentComponents/powerContent.vue"),
  },
  {
    // Tabs described by a Thing, e.g. /my_tab. A plain ":serverTab" param; static routes
    // appContent.vue looks for this name
    path: "/:serverTab",
    name: "ServerTab",
    component: () => import("@/components/labThingsComponents/serverSpecifiedTab.vue"),
  },
  {
    // Anything else (e.g. /a/b/c)
    path: "/:pathMatch(.*)*",
    redirect: "/view",
  },
];

const router = createRouter({
  // Hash history keeps the route in the URL fragment (#/view), so a page refresh never
  // needs special handling on the server.
  history: createWebHashHistory(),
  routes,
});

export default router;
