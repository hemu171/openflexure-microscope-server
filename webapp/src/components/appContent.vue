<template>
  <div id="app-content" class="uk-margin-remove uk-padding-remove uk-height-1-1" uk-grid>
    <!-- Initialisation modals -->
    <calibrationWizard
      ref="calibrationWizard"
      @on-close-and-launch-tour="handleCalibrationCloseAndLaunchTour"
    ></calibrationWizard>
    <TourControl :tab-order="tabOrder"></TourControl>
    <keyboardHelp ref="keyboardHelp" />
    <!-- Vertical tab bar -->
    <div id="switcher-left-container">
      <div
        id="switcher-left"
        class="uk-flex uk-flex-column uk-padding-remove uk-width-auto uk-height-1-1 uk-text-center"
      >
        <!-- For each top tab -->
        <template v-for="(item, index) in topTabs" :key="item.id + '-tab-icon'">
          <!-- Render the tab icon -->
          <tabIcon
            :id="item.id + '-tab-icon'"
            :tab-i-d="item.id"
            :title="item.title"
            :require-connection="true"
            :current-tab="currentTab"
            :class="item.class"
            @set-tab="setTab"
          >
            <img
              v-if="item.iconURL"
              style="filter: grayscale(100%); width: 22px; margin-top: 5px; margin-bottom: 8px"
              :src="item.iconURL"
            />
            <span v-if="!item.iconURL" class="material-symbols-outlined">
              {{ item.icon }}
            </span>
          </tabIcon>
          <!-- Add a divider if item.divide is true -->
          <hr v-if="item.divide" :key="'tab-divider-' + index" />
        </template>

        <hr id="extension-tab-divider" />

        <!-- For each bottom tab -->
        <template v-for="(item, index) in bottomTabs" :key="item.id + '-tab-icon'">
          <!-- Render the tab icon -->
          <tabIcon
            :id="item.id + '-tab-icon'"
            :tab-i-d="item.id"
            :title="item.title"
            :require-connection="true"
            :current-tab="currentTab"
            :class="item.class"
            @set-tab="setTab"
          >
            <span class="material-symbols-outlined">{{ item.icon }}</span>
          </tabIcon>
          <!-- Add a divider if item.divide is true -->
          <hr v-if="item.divide" :key="'tab-divider-' + index" />
        </template>
      </div>
    </div>

    <!-- Corresponding vertical tab content -->
    <div
      id="container-left"
      ref="containerLeft"
      class="uk-padding-remove uk-height-1-1 uk-width-expand"
    >
      <tabContent
        :id="currentTab + '-tab-content'"
        :tab-i-d="currentTab"
        :require-connection="true"
        :current-tab="currentTab"
      >
        <router-view v-slot="{ Component }">
          <component
            :is="Component"
            v-if="Component && activeTab"
            :key="currentTab"
            v-bind="activeTab.props || {}"
            v-on="activeTab.events || {}"
            @scroll-top="scrollToTop"
          />
        </router-view>
      </tabContent>
    </div>
  </div>
</template>

<script>
// Import generic components
import tabIcon from "./genericComponents/tabIcon.vue";
import tabContent from "./genericComponents/tabContent.vue";
import { computed } from "vue";
import { eventBus } from "../eventBus.js";
import { useSettingsStore } from "@/stores/settings.js";

// Import modal components for device initialisation
import calibrationWizard from "./modalComponents/calibrationWizard.vue";
import TourControl from "./tourComponents/tourControl.vue";
import keyboardHelp from "@/components/modalComponents/keyboardHelp.vue";

import router from "@/router/index.js";

import { bindAppInputs, unbindAppInputs } from "@/js_utils/keyboardAndMouseControls.js";

// Export main app
export default {
  name: "AppContent",

  components: {
    tabIcon,
    tabContent,
    calibrationWizard,
    TourControl,
    keyboardHelp,
  },
  provide() {
    // A tab can define its own tour, like the View tab in viewContent.vue.
    // Provide those tours to TourControl
    return {
      // Use the live sidebar list so tours follow any changes to tab availability or order.
      // Include the sidebar ID so TourControl can open the right tab for each step.
      componentTours: computed(() => {
        const routesByPath = new Map(this.$router.getRoutes().map((r) => [r.path, r.meta?.tour]));

        return this.allTabs.flatMap(({ id }) => {
          const tour = routesByPath.get(`/${id}`);
          return tour ? [{ ...tour, tab: id }] : [];
        });
      }),
    };
  },
  data: function () {
    return {
      bottomTabs: [
        {
          id: "settings",
          path: "/settings",
          title: "Settings",
          component: () => import("@/components/tabContentComponents/settingsContent.vue"),
          icon: "settings",
          class: "uk-margin-auto-top",
          events: {
            startCalModal: this.forceStartCalModal,
          },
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
              component: () => import("@/components/tourComponents/tourButtons.vue"),
            },
          ],
        },
        {
          id: "logging",
          path: "/logging",
          title: "Logging",
          component: () => import("@/components/tabContentComponents/loggingContent.vue"),
          icon: "assignment_late",
          events: {},
        },
        {
          id: "about",
          path: "/about",
          title: "About",
          component: () => import("@/components/tabContentComponents/aboutContent.vue"),
          icon: "info",
          events: {},
        },
        {
          id: "power",
          path: "/power",
          title: "Power",
          component: () => import("@/components/tabContentComponents/powerContent.vue"),
          icon: "power_settings_new",
          events: {},
        },
      ],
      coreTopTabs: [
        {
          id: "view",
          path: "/view",
          title: "View",
          component: () => import("@/components/tabContentComponents/viewContent.vue"),
          icon: "visibility",
          requiredThings: [],
          events: {},
        },
        {
          id: "control",
          path: "/control",
          title: "Control",
          component: () => import("@/components/tabContentComponents/controlContent.vue"),
          icon: "gamepad",
          requiredThings: [],
          events: {},
        },
        {
          id: "slide-scan",
          path: "/slide-scan",
          title: "Slide Scan",
          component: () => import("@/components/tabContentComponents/slideScanContent.vue"),
          icon: "settings_overscan",
          requiredThings: ["smart_scan"],
          events: {},
        },
        {
          id: "gallery",
          path: "/gallery",
          title: "Gallery",
          component: () => import("@/components/tabContentComponents/galleryContent.vue"),
          icon: "photo_library",
          requiredThings: ["gallery"],
          events: {},
        },
      ],
      serverTabs: {},
      serverTabsLoaded: false,
      tourRequired: false,
    };
  },

  computed: {
    /**
     * The path for the currently selected tab.
     */
    currentTab: function () {
      const topLevelPath = this.$route.matched[0]?.path;
      return topLevelPath ? topLevelPath.replace(/^\//, "") : "view";
    },

    /**
     * An array of all tabs IDs in order that the tabs should show.
     */
    tabOrder: function () {
      return this.allTabs.map((tab) => tab.id);
    },

    topTabs: function () {
      // Filter core top tabs based on available Things, then append server-defined tabs
      const availableCoreTopTabs = this.coreTopTabs.filter((tab) => {
        if (!tab.requiredThings || tab.requiredThings.length === 0) return true;
        return tab.requiredThings.every((thing) => this.thingAvailable(thing));
      });
      for (const [thing, tab] of Object.entries(this.serverTabs)) {
        availableCoreTopTabs.push({
          id: tab.title.toLowerCase().replace(/[^a-z0-9]/g, "_"),
          title: tab.title,
          path: tab.path,
          component: tab.component,
          icon: tab.icon,
          props: { thing: thing },
          events: {},
        });
      }
      return availableCoreTopTabs;
    },

    allTabs() {
      return [...this.topTabs, ...this.bottomTabs];
    },

    activeTab() {
      return this.allTabs.find((tab) => tab.id === this.currentTab) || null;
    },

    currentTabIndex: function () {
      return this.tabOrder.indexOf(this.currentTab);
    },
  },

  watch: {
    $route: {
      handler() {
        this.validateRoute();
      },
      immediate: true,
    },
    serverTabsLoaded() {
      this.validateRoute();
    },
    tabOrder() {
      this.validateRoute();
    },
  },

  async mounted() {
    const store = useSettingsStore();
    try {
      bindAppInputs(this);
      // await server tabs so they are added to gallery
      await this.setServerTabs();
      // A global signal listener to switch tab
      eventBus.on("globalSwitchTab", this.handleGlobalSwitchTab);
      // A global signal listener to increment tab
      eventBus.on("globalIncrementTab", this.handleGlobalIncrementTab);
      // A global signal listener to decrement tab
      eventBus.on("globalDecrementTab", this.handleGlobalDecrementTab);
      if (store.ready) {
        this.tourRequired = await this.readThingProperty("system", "tour_required");

        this.startCalModalIfNeeded();
      }

      this.allTabs.forEach((tab) => {
        this.addTabRoute(tab);
      });
      router.addRoute({
        // Anything else (e.g. /a/b/c)
        path: "/:pathMatch(.*)*",
        redirect: "/view",
      });
    } finally {
      this.serverTabsLoaded = true;
    }
  },

  beforeUnmount() {
    // closing signals
    eventBus.off("globalSwitchTab", this.handleGlobalSwitchTab);
    eventBus.off("globalIncrementTab", this.handleGlobalIncrementTab);
    eventBus.off("globalDecrementTab", this.handleGlobalDecrementTab);
    unbindAppInputs();
  },

  methods: {
    /**
     * Add the router route for each tab including children
     */
    addTabRoute(tab, parentName = null) {
      const route = {
        path: tab.path,
        name: tab.title,
        component: tab.component,
        ...(tab.redirect && { redirect: tab.redirect }),
      };

      if (parentName) {
        router.addRoute(parentName, route);
      } else {
        router.addRoute(route);
      }

      // Recursively register children
      if (tab.children?.length) {
        tab.children.forEach((child) => {
          this.addTabRoute(child, tab.title);
        });
      }
    },
    async setServerTabs() {
      const thingsWithTabs = this.thingList().filter((thing) => {
        return this.thingPropertyAvailable(thing, "tab_description");
      });

      const entries = await Promise.all(
        thingsWithTabs.map((thing) =>
          this.readThingProperty(thing, "tab_description")
            // pair description with the thing name
            .then((description) => [
              thing,
              {
                ...description,
                component: () => import("@/components/labThingsComponents/serverSpecifiedTab.vue"),
              },
            ]),
        ),
      );
      // Create an object of {thing: tabDescription}
      this.serverTabs = Object.fromEntries(entries);
    },

    async validateRoute() {
      // If the tabs are not yet loaded, try again 100ms later
      if (!this.serverTabsLoaded) {
        setTimeout(() => {
          this.$router.replace(this.$route.fullPath);
        }, 100);
        return;
      }
      if (this.currentTab !== "view" && !this.tabOrder.includes(this.currentTab)) {
        this.$router.replace("/view");
      }
    },

    navigateToTab(tabID) {
      if (!tabID) return;
      // Avoid resetting nested routes (e.g. /settings/camera -> /settings/display)
      // when navigating to the already-active top-level tab
      if (!tabID.includes("/") && this.currentTab === tabID) {
        return;
      }
      const path = tabID.startsWith("/") ? tabID : `/${tabID}`;
      if (this.$route.path !== path) {
        this.$router.push(path);
      }
    },

    // These methods are used for opening and closing signals.
    // They are used instead of anonymous arrow functions so we can
    // call close on the same function called with open.
    handleGlobalSwitchTab: function (tabID) {
      this.navigateToTab(tabID);
    },
    handleGlobalIncrementTab: function () {
      this.incrementTabBy(1);
    },
    handleGlobalDecrementTab: function () {
      this.incrementTabBy(-1);
    },
    setTab: function (event, tab) {
      event?.preventDefault();
      this.navigateToTab(tab);
    },
    incrementTabBy: function (n) {
      if (this.tabOrder.length === 0) return;
      const currentIndex = this.currentTabIndex === -1 ? 0 : this.currentTabIndex;
      const newIndex =
        (((currentIndex + n) % this.tabOrder.length) + this.tabOrder.length) % this.tabOrder.length;
      this.navigateToTab(this.tabOrder[newIndex]);
    },
    forceStartCalModal() {
      this.$refs.calibrationWizard.force_show();
    },
    startCalModalIfNeeded: function () {
      this.$refs.calibrationWizard.show_if_needed();
    },
    handleCalibrationCloseAndLaunchTour() {
      if (this.tourRequired) {
        eventBus.emit("startTour");
      }
    },
    scrollToTop() {
      this.$refs.containerLeft?.scrollTo({ top: 0 });
    },
  },
};
</script>

<style scoped lang="less">
.window-container {
  width: 100%;
  height: 100%;
}

#component-left {
  width: 100%;
  height: 100%;
}

#container-left {
  overflow: auto;
  background-color: rgba(180, 180, 180, 0.025);
  width: 100%;
  height: 100%;
}

#switcher-left {
  width: 85px;
  padding-top: 2px !important;
}

#switcher-left-container {
  margin: 0;
  padding: 0;
  overflow: hidden auto;
  scrollbar-gutter: stable both-edges;
  height: 100%;
  background-color: rgba(180, 180, 180, 0.1);
  border-width: 0 1px 0 0;
  border-style: solid;
  border-color: rgba(180, 180, 180, 0.25);

  &::-webkit-scrollbar {
    width: 4px; // much thinner than a native scrollbar
  }
  // add some contrast to the background
  &::-webkit-scrollbar-thumb {
    background: rgba(180, 180, 180, 0.4);
    border-radius: 2px;
  }

  &::-webkit-scrollbar-track {
    background: transparent;
  }
}

#switcher-left a {
  padding: 10px 8px;
}
</style>
