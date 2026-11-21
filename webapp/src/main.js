import { createApp } from "vue";
import { createPinia } from "pinia";
import piniaPluginPersistedstate from "pinia-plugin-persistedstate";
import App from "./App.vue";
import router from "./router/index.js";
import UIkit from "uikit";

// Import MD icons
import "material-symbols/outlined.css";

import modalMixin from "@/mixins/modalMixins.js";
import labThingsMixins from "./mixins/labThingsMixins";

// UIKit overrides
UIkit.mixin(
  {
    data: {
      animation: false,
    },
  },
  "accordion",
);

// Create Vue app
const app = createApp(App);
const pinia = createPinia();
pinia.use(piniaPluginPersistedstate);

// Use Pinia
app.use(pinia);

// Use global mixins
app.mixin(modalMixin);
app.mixin(labThingsMixins);

app.use(router);

if (window.location.pathname.endsWith("/index.html")) {
  const cleanUrl = window.location.href.replace("/index.html", "/");
  window.history.replaceState(null, "", cleanUrl);
}
app.mount("#app");
