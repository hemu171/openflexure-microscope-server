<template>
  <div id="app" class="uk-height-1-1 uk-margin-remove uk-padding-remove" :class="handleTheme">
    <portraitWarning />

    <!-- this stops the app loading until setConnected is committed in the store,
         this means other components will not load until we have Thing Descriptions. -->
    <loadingContent v-if="!ready" />
    <appContent v-else />
    <keyboardHelp ref="keyboardHelp" />
  </div>
</template>

<script>
// Import components
import axios from "axios";
import appContent from "./components/appContent.vue";
import keyboardHelp from "./components/modalComponents/keyboardHelp.vue";
import loadingContent from "./components/loadingContent.vue";
import portraitWarning from "./components/genericComponents/portraitWarning.vue";
import { mapWritableState, mapState, mapActions } from "pinia";
import { useSettingsStore } from "@/stores/settings.js";
import { useWotStore } from "@/stores/wot.js";
import { bindHardwareInputs, unbindHardwareInputs } from "@/js_utils/keyboardAndMouseControls.js";

// Export main app
export default {
  name: "App",

  components: {
    appContent,
    keyboardHelp,
    loadingContent,
    portraitWarning,
  },

  data: function () {
    return {
      appAvailable: false,
      systemDark: undefined,
      themeObserver: undefined,
      connectTimer: null,
    };
  },

  computed: {
    ...mapWritableState(useSettingsStore, ["appTheme", "microscopeHostname", "error", "waiting"]),
    ...mapState(useSettingsStore, ["ready", "baseUri"]),

    isSystemDark: function () {
      if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
        return true;
      } else {
        return false;
      }
    },
    handleTheme: function () {
      var isDark = false;
      if (this.appTheme == "dark") {
        isDark = true;
      } else if (this.appTheme == "system") {
        if (this.systemDark) {
          isDark = true;
        }
      }
      return {
        "uk-light": isDark,
        "uk-background-secondary": isDark,
      };
    },
  },

  // watch origin function refactored
  watch: {
    baseUri() {
      this.checkConnection();
    },
  },

  mounted() {
    // Query CSS dark theme preference
    this.mql = window.matchMedia("(prefers-color-scheme: dark)");
    this.systemDark = this.mql.matches;
    // Check for system dark theme when mounted
    if (this.mql.matches) {
      this.systemDark = true;
    }
    // Create a theme observer to watch for changes
    this.themeWatchdog = (e) => {
      this.systemDark = e.matches;
    };
    this.mql.addEventListener("change", this.themeWatchdog);
    // Check connection to API
    this.checkConnection();
  },

  created: function () {
    bindHardwareInputs(this); // Turn keys ON when connected
  },

  beforeUnmount: function () {
    // Disconnect the theme observer
    this.mql.removeEventListener("change", this.themeWatchdog);
    // Remove scrollwheel listener
    unbindHardwareInputs(this);
    clearTimeout(this.connectTimer);
  },

  methods: {
    ...mapActions(useSettingsStore, ["setConnected", "resetState"]),
    ...mapActions(useWotStore, ["removeAllThingDescriptions", "fetchThingDescriptions"]),
    /**
     * Check for a connection to the microscope.
     */
    async checkConnection() {
      try {
        await axios.get(`${this.baseUri}/things/`, { timeout: 1000 });
        if (!this.ready) {
          // If the microscope is not in a loaded state, loads the thing descriptions.
          this.loadThingDescriptions();
        }
      } catch (error) {
        if (
          axios.isAxiosError(error) && // Axios error and not runtime error
          !error.response && // There is no response attached
          Boolean(error.request) // A request was actually sent so is defined
        ) {
          // Microscope is disconnected. Reset the state, setting ready to false and
          // remove all thing descriptions.
          this.resetState();
          this.removeAllThingDescriptions();
        }
      }
      // Re-check the connection every 3s, unless we are waiting for it to connect the
      // first time in which case wait for only 0.1s
      this.connectTimer = setTimeout(this.checkConnection, this.waiting ? 100 : 3000);
    },
    /**
     * Load all Thing Descriptions to allow the app to start.
     *
     * This runs setConnected() when they have loaded, which sets the `ready` in the
     * store starting the microscope.
     */
    async loadThingDescriptions() {
      try {
        await this.fetchThingDescriptions(`${this.baseUri}/thing_descriptions/`);
        for (let requiredThing of ["camera", "system"]) {
          if (!this.thingAvailable(requiredThing)) {
            throw new Error(`No ${requiredThing} found, the GUI won't work without one.`);
          }
        }
        try {
          let hostname = await this.readThingProperty("system", "hostname");
          this.microscopeHostname = hostname;
          document.title = `OpenFlexure Microscope: ${hostname}`;
        } catch {
          this.microscopeHostname = null;
        }
        this.setConnected();
        this.error = null;
      } catch (error) {
        this.error = error;
      }
    },
  },
};
</script>

<style lang="less">
@import url("./assets/less/theme.less");
// We override the custom-electron-titlebar z-index
// UIKit lightbox must be able to draw over the titlebar
// as it currently always spawns at the root of the DOM
.titlebar,
.titlebar > * {
  z-index: 1000 !important;
}

#app {
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  text-align: left;
  height: 100%;
}

body,
html {
  height: 100%;
  overflow: hidden;
}

.uk-disabled {
  pointer-events: none;
  opacity: 0.4;
}

.control-component {
  overflow: hidden auto;
  scrollbar-gutter: stable;
  width: 300px;
  height: 100%;
  padding-left: 6px;
  background-color: rgba(180, 180, 180, 0.03);
  border-width: 0 1px 0 0;
  border-style: solid;
  border-color: rgba(180, 180, 180, 0.25);
}

.view-component {
  overflow: hidden auto;
  height: 100%;
  padding: 0;
}

.view-component.uk-padding-small {
  padding: 15px;
}

.image-fit-wrapper {
  width: 100%;
  height: 100%;
  min-height: 0;
  display: flex;
  align-items: flex-start;
  justify-content: center;
  padding: 12px;
  box-sizing: border-box;
  overflow: hidden;
}

.image-fit {
  height: 100%;
  width: 100%;
  object-fit: contain;
  overflow-y: clip;
}

.section-content {
  padding: 0;
  height: 100%;
}

.ui-element-error-icon {
  vertical-align: middle;
  padding-right: 10px;
  color: #a00;
}

.ui-element-broken {
  border-color: #a00 !important;
  color: #a00 !important;
  cursor: not-allowed;
}
</style>
